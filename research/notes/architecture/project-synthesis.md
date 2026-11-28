# Tổng hợp Đề tài: Phục hồi đích nhảy gián tiếp RV32I trên Ghidra

> Tài liệu phân tích kiến trúc, mắt xích Ghidra, cơ sở lý thuyết VSA/BPA/CompCert và mô hình 3 chặng 8 tổ hợp.
> Kế thừa từ Phần 1–3 của `tóm tắt project.md` (cập nhật đường dẫn sang cấu trúc 5 nhánh mới ngày 2026-11-22).
Đề tài này xử lý bài toán phục hồi tập địa chỉ đích cho lệnh nhảy gián tiếp nội hàm (`BRANCHIND`) trên kiến trúc RV32I/RV32C khi cơ chế nhận diện bảng nhảy sẵn có của Ghidra thất bại. Phần mã nguồn lõi hiện đã chạy ổn định trong `project/src/` với 2 file (~730 dòng), đạt 45/45 test xanh trên 12 ca kiểm thử tự dựng. Tuy vậy, dự án đang vướng hai điểm nghẽn lớn: tài liệu lý thuyết vẫn gắn nhãn "BPA-Lite (không tính numeric offset)" trong khi code thật là bộ tính tập hữu hạn có tính đủ phép toán địa chỉ, và toàn bộ số liệu hiện có mới chỉ đo trên mẫu nhân tạo chứ chưa khảo sát trên mã C biên dịch thực tế.

| Phần | Nội dung chính |
|---|---|
| [Phần 1](#phần-1-bài-toán-branchind-trong-ghidra-và-bộ-mẫu-kiểm-chứng) | Cơ chế xử lý `BRANCHIND` của Ghidra, 4 mắt xích mã nguồn C++, bộ 12 testcase và phản ví dụ `T3_nested` |
| [Phần 2](#phần-2-nền-tảng-lý-thuyết-và-hiện-trạng-mã-nguồn-thực-tế) | Lý thuyết VSA, BPA, CompCert; giải phẫu code thật trong `project/` và `benchmark/`; chẩn đoán chỗ tài liệu lệch code |
| [Phần 3](#phần-3-đề-xuất-mô-hình-ghép-bpa-và-finite-set-cho-branchind) | Giới hạn khi áp dụng nguyên lý BPA cho `BRANCHIND`, mô hình 3 chặng và bảng thích ứng 8 tổ hợp (`0`..`7`) |
| [Phần 4](#phần-4-khoảng-trống-bằng-chứng-và-kế-hoạch-khảo-sát-thực-nghiệm) | Ranh giới Fact vs Hypothesis và kịch bản Empirical Corpus Survey trên GCC/Clang RV32I |
| [Phần 5](#phần-5-ngã-rẽ-chiến-lược-và-danh-mục-việc-cần-làm) | Hai hướng chốt đồ án (Hướng A và Hướng B) cùng danh mục việc cần làm hợp nhất |

## Phần 1: Bài toán `BRANCHIND` trong Ghidra và bộ mẫu kiểm chứng

### 1.1. Cách Ghidra xử lý `BRANCHIND` và lý do bỏ sót mẫu phức tạp

Khi dịch ngược một hàm có lệnh nhảy gián tiếp nội hàm (`BRANCHIND`), Ghidra thử lần lượt các model dựng sẵn theo thứ tự `JumpAssisted`, rồi `JumpBasic`, rồi `JumpBasic2`. Nếu không model nào khớp cấu trúc của biểu thức tính địa chỉ, Ghidra hạ cấp lệnh nhảy này thành lời gọi hàm gián tiếp (`CALLIND`) để tiếp tục dịch ngược phần còn lại của hàm mà không bị treo hay dừng giữa chừng. Cách hạ cấp này giữ cho decompiler chạy tiếp nhưng cắt đứt đồ thị dòng điều khiển (CFG) ngay tại điểm nhảy.

Đội phát triển decompiler chọn kiểu thiết kế khớp mẫu khá hẹp vì bốn lý do thực tế:

1. Mục tiêu của Ghidra cao hơn chuyện liệt kê tập địa chỉ đích. Để tái tạo câu lệnh C `switch (x) { case 0: ... }`, decompiler cần xác định thanh ghi biến điều khiển `x`, lệnh kiểm tra biên `if (x >= N) goto default`, và ánh xạ từng giá trị `x` sang từng nhãn đích. Do đó `JumpBasic` đòi hỏi một đường tính thẳng từ một biến `x` duy nhất để mô phỏng thử từng đầu vào.
2. Phần lớn mã máy sinh từ `switch-case` của GCC và Clang rơi vào hai dạng: bảng nhảy phẳng có guard (`JumpBasic`), hoặc bảng nhảy gom thêm nhánh `default` qua một nút gộp 2 đầu vào (`JumpBasic2`). Hai model chuyên biệt đủ phủ phần lớn phần mềm thông thường mà giữ mã nguồn C++ gọn.
3. Ghidra là công cụ tương tác có thể mở tệp nhị phân hàng nghìn hàm. Chạy VSA toàn chương trình hay SMT solver cho mọi `BRANCHIND` sẽ làm giao diện bị treo, nên tầng decompiler dùng ước lượng khoảng nhanh (`CircleRange`) kèm ngưỡng chặn `maxtablesize = 1024`. Khi miền giá trị mất cận và bung ra toàn bộ `[0, 2^32 - 1]`, bộ giải cắt sớm thay vì mô phỏng 4 tỷ giá trị.
4. Khi trượt cả hai model (`jmodel == nullptr`), giải pháp trong `flow.cc` là gọi `truncateIndirectJump()`, biến `BRANCHIND` thành `CALLIND` kèm cảnh báo `WARNING: Treating indirect jump as call` để vẫn xuất được mã giả cho phần mã phía dưới.

Để chứng minh giới hạn này mà không cần đọc hết toàn bộ mã C++ của Ghidra, chỉ cần ghép 4 mắt xích mã nguồn đã trích trong [input_2.txt](file:///d:/BT/Project_3/research/evidence/source-audits/input_2.txt) (commit Ghidra `918d44eb`, đối chiếu thực nghiệm trên Ghidra 12.0.4 và 12.1.4):

1. Tệp đặc tả SLEIGH `riscv.rv32i.sinc` phân loại lệnh `jalr rd, rs1, imm` ngay lúc nâng lên P-code. Nếu `rd` là `ra` hoặc `t0` thì lệnh thành `CALLIND`; nếu `rd = x0` và `rs1 = ra` thì thành `RETURN`; nếu `rd = x0` và `rs1 != ra` (như `jr t0`) thì thành `BRANCHIND`. Đề tài này chỉ xử lý nhánh `BRANCHIND`.
2. Trong `flow.cc` (`FlowInfo::xrefControlFlow` gọi `recoverJumpTables`), khi gặp `BRANCHIND`, Ghidra đưa vào hàng đợi `tablelist` để phục hồi sau. Nếu thất bại (`jt == NULL`), nó gọi `truncateIndirectJump()` để hạ cấp thành `CALLIND`.
3. Trong `funcdata_block.cc` (`Funcdata::stageJumpTable`), Ghidra dựng một bản hàm bán phần (`partial Funcdata`), chạy `Action "jumptable"` để chuẩn hóa SSA và rút gọn biểu thức trước khi gọi `JumpTable::recoverAddresses()`. Điều này cho thấy Ghidra đã có sẵn backward data-flow và SSA simplification, nên điểm yếu nằm ở chỗ các model phân tích bảng nhảy chưa bao phủ cấu trúc hội tụ phức tạp chứ không phải Ghidra thiếu phân tích ngược.
4. Trong `jumptable.cc` (`JumpTable::recoverModel`), Ghidra thử lần lượt `JumpAssisted`, `JumpBasic` và `JumpBasic2`. `JumpBasic` dùng `CircleRange`; nếu mất cận làm `jrange->getSize() > 1024` thì thất bại. `JumpBasic2::findUnnormalized` xử lý được `MULTIEQUAL` (phi-node), nhưng chỉ nhận đúng mẫu 2 đầu vào phẳng theo ràng buộc `// Already tested that this is a MULTIEQUAL with 2 inputs` (một nhánh hằng default, một nhánh tính từ chỉ số). Lệch mẫu này là ném `LowlevelError("Backward normalization not implemented")`, khiến `jmodel == nullptr` và decompiler báo lỗi `Could not recover jumptable ... Too many branches`. Thông báo "Too many branches" không nhất thiết nghĩa là bảng có hơn 1024 nhánh, mà nghĩa là không model nào khớp được cấu trúc nên miền ước lượng bị bung biên.

### 1.2. Bộ 12 testcase hiện có và phản ví dụ `T3_nested`

Toàn bộ kết quả kiểm chứng trong repo hiện dựa trên 12 ca kiểm thử tự dựng để kiểm soát chính xác cấu trúc đầu vào:

- 6 ca cơ sở tạo bằng mã máy trong [rv32i_edgecases.py](file:///d:/BT/Project_3/benchmark/generators/rv32i_edgecases.py): `T0_table` (bảng phẳng chuẩn), `T1_phi2` (phi-node 2 nhánh), `T2_phi3` (phi-node 3 nhánh), `T3_nested` (hai `MULTIEQUAL` lồng nhau kèm bù trừ), `T4_phi3_affine` (phi-node 3 nhánh kèm phép cộng affine), và `T7_unknown` (địa chỉ lấy từ tham số ngoài, ground truth là `UNKNOWN` để kiểm tra khả năng từ chối).
- 5 ca mở rộng sinh từ [rv32i_extended.py](file:///d:/BT/Project_3/benchmark/generators/rv32i_extended.py): `T5_phi_table` (chỉ số tra bảng `.rodata` chọn qua phi-node), `T6_dual_table` (hợp nhất địa chỉ từ 2 bảng tĩnh qua `MULTIEQUAL`), `T8_unsafe_mem` (nạp con trỏ từ phân đoạn `.data` có quyền ghi, phải từ chối), `T9_set_limit` (9 nhánh vượt ngưỡng $K=8$, phải từ chối), và `C1_nested_switch` (điều phối switch lồng 2 tầng dạng FSM, 5 đầu vào phi-node, 3 đích).
- 1 ca hợp ngữ viết tay biên dịch qua trình biên dịch thật: `S3_nested_assembled` (tái hiện mẫu `T3_nested` qua GCC/Clang).

Trong số đó, `T3_nested` (trích từ [rv32i_edgecases.py](file:///d:/BT/Project_3/benchmark/generators/rv32i_edgecases.py#L66-L67)) là phản ví dụ tiêu biểu chỉ dài khoảng 15 lệnh. Logic C tương đương như sau:

```c
if (a0 == 0) {
    t0 = 0x100a0;
} else {
    if (a1 == 0)
        t0 = 0x1005c;      // 0x10060 - 4
    else
        t0 = 0x1007c;      // 0x10080 - 4
    t0 = t0 + 4;           // ra 0x10060 hoặc 0x10080
}
goto *t0;                  // jalr zero, t0, 0 tại 0x1002c
```

Sau khi rút gọn, chính cây High P-code SSA của Ghidra (lưu trong [T3_nested.elf.target.json](file:///d:/BT/Project_3/benchmark/reference/ghidra-12.1.4/T3_nested.elf.target.json)) biểu diễn được trọn vẹn biểu thức tính `t0`:

```text
t0 = MULTIEQUAL(
        INT_ADD(MULTIEQUAL(0x7c, 0x5c), 0x10004),
        PTRSUB(0, 0x100a0)
     )
```

Tính nhẩm từ cây trên ra ngay 3 đích là `0x5c + 0x10004 = 0x10060`, `0x7c + 0x10004 = 0x10080`, và `0x100a0`. Thông tin có đủ 100% trong High P-code, nhưng `JumpBasic` trượt vì nhiều nhánh không thẳng hàng, còn `JumpBasic2` trượt vì gặp hai `MULTIEQUAL` lồng nhau kèm `INT_ADD`. Kết quả đo trên Ghidra 12.0.4 và 12.1.4 cho thấy Decompiler báo `Too many branches` rồi hạ cấp xuống `CALLIND`, còn tầng Program Database cũng chỉ vớt được 2/3 đích (`{0x10080, 0x100a0}`), bỏ sót `0x10060`.

## Phần 2: Nền tảng lý thuyết và hiện trạng mã nguồn thực tế

### 2.1. VSA (Balakrishnan & Reps, CC 2004)

Trên nhị phân đã xóa symbol, VSA chia bộ nhớ thành các vùng (Global, khung Stack của từng hàm, vùng Heap) và ước lượng các ô biến trừu tượng (`a-loc`). Mỗi thanh ghi hay `a-loc` được gán một Value-Set ánh xạ vùng nhớ sang khoảng có bước nhảy (strided interval) dạng `s[l, u]`.

VSA vướng hai giới hạn khi đưa vào decompiler tương tác:

1. Tập địa chỉ rời rạc hoặc phép cộng con trỏ qua vòng lặp và rẽ nhánh buộc toán tử nới rộng (widening) đẩy cận khoảng ra `[-∞, +∞]` ($\top$) để bảo đảm thuật toán dừng. Kết quả khi đó vẫn giữ tính bao trùm về lý thuyết (sound), nhưng vô dụng vì suy ra con trỏ có thể trỏ tới mọi byte trong vùng nhớ. Lớp `CircleRange` của Ghidra gặp đúng điểm yếu này.
2. Chi phí giải điểm bất động (fixpoint) toàn chương trình rất lớn. Ghidra có sẵn lớp `ValueSetSolver` ở tầng Java, nhưng `jumptable.cc` của decompiler không gọi vì quá chậm cho chế độ dịch ngược tương tác.

### 2.2. BPA (Kim et al., NDSS 2021) và mô hình khối CompCert (Leroy & Blazy, 2008)

BPA (Block-based Points-to Analysis, bài báo *"Refining Indirect Call Targets at the Binary Level"*, NDSS 2021) giải bài toán lời gọi hàm gián tiếp `CALLIND` trên toàn bộ tệp nhị phân x86 đã strip, phục vụ chủ yếu cho CFI.

Nền tảng của BPA là CompCert Block Memory Model: không gian nhớ được phân hoạch thành các khối logic rời nhau (mỗi biến hoặc mảng toàn cục, mỗi biến trên stack, mỗi điểm `malloc` là một khối), và mỗi con trỏ có dạng `(b, offset)`. Tiên đề cốt lõi của mô hình này quy định phép toán con trỏ hợp lệ trong C chỉ di chuyển bên trong cùng một khối `b`, không vượt ranh giới sang khối `b'` khác.

Từ tiên đề đó, BPA chọn cách **loại bỏ hoàn toàn phần `offset` số học bên trong khối**. Mọi địa chỉ `p + 4` hay `p + i*8` trỏ vào khối `b1` đều quy về chung một định danh khối `b1`. Mã máy sau đó được dịch sang tập luật quan hệ và giải bằng động cơ Datalog (Soufflé) theo dạng: "khối `b1` chứa địa chỉ hàm `f`", "con trỏ `r` trỏ tới `b1`", "`load` từ `r` lấy ra toàn bộ địa chỉ hàm trong `b1`". Nhờ bỏ phần offset, BPA tránh được hiện tượng widening ra $\top$ và chạy được trên phần mềm thật cỡ lớn như SPEC hay nginx.

Về câu hỏi liệu BPA có bảo đảm soundness hơn VSA không: không nên khẳng định BPA sound hơn VSA. Cả hai đều là phân tích xấp xỉ trên (over-approximation) với tập giả định khác nhau. BPA chỉ giữ được soundness dưới giả định mô hình khối (chương trình không cộng con trỏ vượt biên khối, và bước tách ranh giới khối trên nhị phân phải đúng). Trong cùng một khối, chẳng hạn một `struct` chứa hai con trỏ hàm, BPA chấp nhận gộp chung cả hai con trỏ đó và sinh ra ít đích giả để đổi lấy tốc độ thay vì phình ra cả vùng nhớ như VSA. Bảng 2.1 trong [2_Khao_sat.tex](file:///d:/BT/Project_3/research/reports/DoAn_Report/Chuong/2_Khao_sat.tex#L52-L71) cũng phân biệt rõ: VSA là "sound xấp xỉ", BPA là "sound", còn giải pháp hiện tại của đồ án là "Không bảo đảm, từ chối minh bạch".

### 2.3. Giải phẫu hệ thống mã nguồn hiện tại trong workspace

Dù toàn workspace có hơn 24.000 file, phần lớn nằm ở các thư mục phụ trợ: `.local/` chứa hơn 14.700 file môi trường và Ghidra, `benchmark/` chứa gần 7.800 file (đa số là log và artifact của các lần chạy trong `runs/`), `archive/` và `runs/` hơn 1.100 file, cộng với luận văn 106 trang ([DoAn.pdf](file:///d:/BT/Project_3/research/reports/DoAn_Report/DoAn.pdf)) và 3 báo cáo phản biện dài hơn 1.300 dòng.

Đóng góp kỹ thuật lõi nằm trong `project/src/` gồm đúng **2 file mã nguồn (~730 dòng)** và 1 file kiểm thử:

- [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py) (270 dòng Python) và [test_finite_set.py](file:///d:/BT/Project_3/project/tests/test_finite_set.py) (196 dòng, 10/10 unit tests đều pass trên đồ thị JSON dựng tay). Về bản chất, bộ giải là **Finite-Set Backward Evaluator** duyệt đệ quy ngược trên đồ thị High P-code SSA với 19 opcode và các biên chặn an toàn: giới hạn kích thước tập `K=8`, ngân sách duyệt `budget=200`, độ sâu `max_depth=100`, phát hiện chu trình (`CYCLE`), chặn đầu vào ngoài hàm (`UNSUPPORTED_INPUT`), kiểm tra căn chỉnh 2 hoặc 4 byte (`RV32_ALIGNMENT` cho RV32I/RV32C), và chốt chặn toán tử `LOAD` chỉ được đọc từ phân đoạn `.rodata` không có cờ ghi `PF_W` (`UNSAFE_MEMORY_LOAD`).
- [RV32IBPARecoveryPlugin.java](file:///d:/BT/Project_3/project/src/riscv_recovery/RV32IBPARecoveryPlugin.java) (462 dòng Java) đưa thuật toán đó vào Ghidra dưới dạng `GhidraScript` (chạy qua GUI hoặc `analyzeHeadless -postScript`). Script tự dò các site `BRANCHIND` (kể cả khi Ghidra đã hạ cấp thành `CALLIND`), ghi đè đích nhảy in-place qua `addOperandReference`, `COMPUTED_JUMP`, `JumpTable.writeOverride`, gọi `fixupFunctionBody`, rồi `flushCache()` và chạy decompile lượt 2.

Hạ tầng `benchmark/` dùng một lõi thực thi chung là `BenchmarkRunner` trong [runner.py](file:///d:/BT/Project_3/benchmark/core/runner.py) cho cả giao diện CLI ([cli.py](file:///d:/BT/Project_3/benchmark/cli.py)) và giao diện web Streamlit ([app.py](file:///d:/BT/Project_3/benchmark/ui/app.py)). Quy trình dùng [DumpRecovery.java](file:///d:/BT/Project_3/benchmark/ghidra_scripts/DumpRecovery.java) (67 dòng) để trích xuất `.dump.txt` và `.target.json` từ Ghidra headless, kiểm chứng ground truth độc lập bằng trình giả lập byte [verify_rv32i.py](file:///d:/BT/Project_3/benchmark/harness/verify_rv32i.py), đạt 35/35 benchmark tests pass (mock/replay) và 12/12 valid manifests (`45/45` tests toàn repo).

### 2.4. Chẩn đoán độ vênh giữa tài liệu và mã nguồn hiện tại

So sánh trực diện giữa lý thuyết BPA gốc (NDSS 2021) và code đang chạy cho thấy độ vênh rõ rệt:

| Tiêu chí | BPA gốc (NDSS 2021) | Code thật trong `finite_set.py` và plugin Java |
|---|---|---|
| Bài toán | `CALLIND` (con trỏ hàm) toàn chương trình | `BRANCHIND` (nhảy nội hàm) trong 1 hàm |
| Cơ chế giải | Datalog (Soufflé) chạy points-to toàn cục (fixpoint) | DFS đệ quy ngược trên đồ thị def-use High P-code SSA |
| Có bỏ numeric offset không | Có, gộp toàn bộ offset về 1 block ID | Không, tính chính xác từng địa chỉ (`a + b`, `a + b*c`, `a << b`) trong tập `|S| <= 8` rồi gọi `read_word(ptr_addr)` |
| Phần lấy từ CompCert/BPA | Mô hình khối đầy đủ cho global, stack, heap | Chỉ lấy chốt chặn phân vùng bất biến: cho phép `LOAD` trong `.rodata` (không có cờ `PF_W`), từ chối `.data`, stack, heap (`UNSAFE_MEMORY_LOAD`) |
| Khi gặp vòng lặp / logic phức tạp | Gộp theo khối (chấp nhận dư đích trong khối) | Từ chối hẳn (`REFUSED` / $\top$) khi gặp `CYCLE`, `INPUT`, RAM ghi được, hoặc `|S| > 8` |

Nguyên nhân lệch pha xuất phát từ quá trình phát triển (ghi trong [input_2.txt](file:///d:/BT/Project_3/research/evidence/source-audits/input_2.txt#L460-L575) và [WORKLOG.md](file:///d:/BT/Project_3/WORKLOG.md#L140-L147)): đề tài vốn bắt đầu với bộ đánh giá tập hữu hạn ngược trên High P-code SSA cho các mẫu `T2`, `T3_nested`, `T4`. Khi ghép thêm khung lý thuyết BPA/CompCert ngày 24/10, phần lõi DFS finite-set giữ nguyên, chỉ bổ sung kiểm tra `.rodata` không có cờ `PF_W` rồi gắn tên "BPA-Lite". Điều này dẫn tới 5 tồn đọng trong tài liệu và mã nguồn hiện tại:

1. Chương 3 luận văn ([3_Cong_nghe.tex](file:///d:/BT/Project_3/research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex#L513)) vẫn viết *"giải thuật của đồ án loại bỏ sự phụ thuộc vào các biến đổi số học phức tạp"*, mâu thuẫn với [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py#L214-L254) tính đầy đủ offset số học; đồng thời [đoạn kế tiếp](file:///d:/BT/Project_3/research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex#L520-L522) vẫn ghi căn chỉnh cố định 4 byte thay vì 2/4 byte của RV32C.
2. Văn phong ở một số báo cáo thực nghiệm cũ còn thổi phồng, chẳng hạn [BANG_DIEM_PROTOTYPE_PYTHON.md](file:///d:/BT/Project_3/research/evidence/evaluations/BANG_DIEM_PROTOTYPE_PYTHON.md#L85-L88) gọi 12 ca kiểm thử nhân tạo là *"chứng minh một cách thuyết phục và không thể chối cãi"* và vẫn ghi số test cũ là 8/8.
3. [defense_simulation_report.md](file:///d:/BT/Project_3/research/archive/superseded-notes/defense_simulation_report.md) vẫn liệt kê `CRIT-01` (căn chỉnh RV32C) và `WARN-04` (`INT_NOTEQUAL`) như lỗi chưa vá dù commit `8687744` đã sửa cả hai. (Hệ thống `CONTEXT.md`, `TASK.md` và `DEAD_ENDS.md` đã được đồng bộ ngày 2026-11-22.)
4. Thuật toán đang bị viết lặp giữa Python và Java nên sửa logic hoặc tham số `K` phải sửa cả hai nơi. Ngoài ra, vòng lặp trong [RV32IBPARecoveryPlugin.java](file:///d:/BT/Project_3/project/src/riscv_recovery/RV32IBPARecoveryPlugin.java#L377-L428) gọi `solver.evaluate()` trên mọi site tìm thấy chứ chưa kiểm tra `hf.getJumpTables()` xem Ghidra đã giải xong site đó chưa, hơi lệch với mô tả fallback khi `jmodel == null`.
5. Hàm `_discover_elf_memory()` trong [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py#L108-L127) tự đi dò ELF trong thư mục `benchmark/`, vi phạm nhẹ quy tắc tách biệt `project/` không phụ thuộc `benchmark/`. Ở chiều ngược lại, [DumpRecovery.java](file:///d:/BT/Project_3/benchmark/ghidra_scripts/DumpRecovery.java) đã có sẵn logic bắt đúng cả `BRANCHIND` lẫn `CALLIND` gốc từ `BRANCHIND`, rất tiện tái sử dụng cho khảo sát thực nghiệm.

## Phần 3: Đề xuất mô hình ghép BPA và Finite-Set cho `BRANCHIND`

### 3.1. Vì sao chuyển dụng BPA thuần chỉ giải được một nửa bài toán `BRANCHIND`

Giả sử ta lấy nguyên lý bỏ offset của BPA (vốn thiết kế cho `CALLIND`) để chuyển dụng sang đọc bảng nhảy `BRANCHIND` trên mã C biên dịch tối ưu (`-O2`, `-Os`, `-fPIC`) không làm rối. Đối chiếu với cách GCC và Clang sinh mã RV32I cho thấy cách này chỉ giải quyết được đúng một nửa bài toán:

- **Nửa vượt trội hơn Finite-Set thuần:** khi logic tính chỉ số tra bảng (`idx`) phức tạp, bị inline tách rời lệnh guard, phụ thuộc tham số đầu vào `a0` chưa rõ cận (như chính `T0_table` nếu chạy độc lập không có Ghidra giải trước), đi qua vòng lặp (máy trạng thái hoặc Control-Flow Flattening), hoặc con trỏ đích đi qua biến tạm trên stack. Finite-Set thuần lập tức trả về `UNSUPPORTED_INPUT`, `CYCLE` hoặc `UNSAFE_MEMORY_LOAD`, còn cách tiếp cận kiểu BPA bỏ qua phần offset `idx * step` để lấy toàn bộ khối bảng `B_table`.
- **Nửa sẽ gãy ngay cả trên phần mềm không làm rối:** trình biên dịch RV32I vẫn thường xuyên tính toán số học trực tiếp lên địa chỉ code ở ba tình huống thực tế. Thứ nhất là bảng nhảy offset tương đối khi bật `-Os` hoặc `-fPIC`/`-fPIE`: `.rodata` chỉ lưu offset 8-bit hoặc 16-bit để tiết kiệm 50% đến 75% Flash, rồi tính `target = anchor + sext(offset)`; bỏ offset ở phép cộng với `anchor` (thuộc `.text`) sẽ làm mọi nhãn sụp về "đâu đó trong thân hàm". Thứ hai là gom lệnh nạp 20 bit cao `lui` ra ngoài, mỗi nhánh chỉ giữ offset 12-bit rồi cộng chung một lần (`T4_phi3_affine`, hay bù trừ hằng kiểu `T3_nested`). Thứ ba là nhảy tính theo bước đều không qua bảng (`base + idx * stride`) khi các nhánh `case` ngắn bằng nhau.

Ngoài ra, bài toán `BRANCHIND` có một rủi ro riêng nặng hơn `CALLIND`: trong `.rodata` đã strip không có vạch ngăn giữa bảng nhảy của các hàm nằm sát nhau. Với `CALLIND` phục vụ CFI, lấy dư vài địa chỉ hàm chỉ làm bộ lọc CFI lỏng hơn chút; còn với `BRANCHIND` trong decompiler, cắt lẹm sang bảng của hàm hàng xóm sẽ sinh cạnh CFG giả nhảy thẳng sang hàm khác và phá hỏng mã dịch ngược.

### 3.2. Kiến trúc 3 chặng tách biệt hai loại offset

Hai phương pháp chỉ có vẻ ngược nhau khi gộp chung mọi phép cộng trừ vào một chữ "offset". Thực tế có hai loại offset tách biệt: offset trên **khối dữ liệu** (chỉ số tra bảng) nên bỏ theo kiểu BPA, còn offset trên **địa chỉ code** phải tính chính xác theo kiểu Finite-Set.

Xét một hàm ở vùng `0x10000` có 3 nhánh `case` tại `0x10060`, `0x10080`, `0x100a0`. Trình biên dịch đặt bảng offset 2-byte trong `.rodata` tại `0x11000..0x11005` (khối `B_table_A`), lưu khoảng cách tính từ mốc `0x10040`:

- `0x11000`: `+0x20` (`0x10040 + 0x20 = 0x10060`)
- `0x11002`: `+0x40` (`0x10040 + 0x40 = 0x10080`)
- `0x11004`: `+0x60` (`0x10040 + 0x60 = 0x100a0`)

Luồng dữ liệu đi qua 3 chặng:

```text
[Đầu vào a0, a1]
      │
      ▼  Chặng 1: tính chỉ số (logic rối, nhiều nhánh lồng, vòng lặp, không rõ cận)
  idx = ham_phuc_tap(a0, a1)
      │
      ▼  Chặng 2: tìm ô nhớ trong bảng dữ liệu B_table_A (0x11000..0x11005)
  ptr = 0x11000 + idx * 2          <-- phép cộng trên con trỏ DỮ LIỆU
  off = LOAD(ptr)                  <-- đọc ra +0x20, +0x40, hoặc +0x60
      │
      ▼  Chặng 3: cộng offset vào địa chỉ mốc trong .text
  target = 0x10040 + off           <-- phép cộng trên địa chỉ CODE
      │
      ▼
  jr target (BRANCHIND)            <-- đích cần tìm: {0x10060, 0x10080, 0x100a0}
```

Trên cùng sơ đồ trên, ba cách xử lý cho kết quả khác nhau rõ rệt:

- **Finite-Set thuần (code hiện tại):** đi ngược tới Chặng 1 gặp `a0, a1` chưa biết hoặc vòng lặp thì trả về `REFUSED` ngay.
- **Chuyển dụng BPA bỏ mọi offset:** qua gọn Chặng 1 và Chặng 2 để lấy `{+0x20, +0x40, +0x60}` từ `B_table_A`, nhưng tới Chặng 3 lại bỏ offset trong `0x10040 + off` nên chỉ biết `target` thuộc khối hàm `B_func`, mất sạch 3 nhãn đích.
- **Mô hình ghép 2 tầng (BPA + Finite-Set):** tầng BPA phụ trách từ Chặng 1 đến hết lệnh `LOAD` ở Chặng 2 để tìm khối dữ liệu `B_table_A` (hoặc nhiều bảng nếu có nhánh chọn giữa `B_table_A` và `B_table_B`) rồi rút ra tập hữu hạn `S_off = {+0x20, +0x40, +0x60}`, chặt đứt hoàn toàn logic rối ở Chặng 1. Sau đó tầng Finite-Set nhận tập `S_off`, tính chính xác mọi phép toán địa chỉ code ở Chặng 3 (`sext`, `+ 0x10040`, `MULTIEQUAL`), lọc điều kiện căn chỉnh lệnh rồi trả về `{0x10060, 0x10080, 0x100a0}`.

Hai trường hợp rút gọn cũng nằm gọn trong cùng sơ đồ: với bảng địa chỉ tuyệt đối (không có Chặng 3), tập lấy ra ở cuối Chặng 2 đã là địa chỉ đích nên Finite-Set chỉ cần hợp các nhánh bảng và kiểm tra hợp lệ; còn khi không dùng bảng nhớ (không có `LOAD`, gán trực tiếp hằng địa chỉ rồi cộng trừ như `T2`, `T3_nested`, `T4_phi3_affine`), bộ giải bỏ qua tầng BPA và chạy thẳng Finite-Set từ đầu đến cuối.

### 3.3. Ranh giới kỹ thuật và ma trận thích ứng 8 tổ hợp

Trước khi quyết định có hiện thực mô hình ghép 3 chặng hay không, cần chốt ba ranh giới cấu trúc:

1. **Không phải mọi `BRANCHIND` đều qua Chặng 1 rồi Chặng 2.** Hai nhóm không đi qua bảng `.rodata` gồm nhóm gán hằng địa chỉ qua `MULTIEQUAL` (`T1`, `T2`, `T3_nested`, `T4_phi3_affine`) và nhóm tính thẳng `base + idx * stride`. Bộ giải phải rẽ nhánh theo mẫu: lát cắt ngược gặp `LOAD(ptr)` trỏ vào `.rodata` mới kích hoạt tầng BPA (Chặng 1-2 rồi Chặng 3), còn không có `LOAD` thì chạy thẳng Finite-Set.
2. **Giới hạn biểu thức ở Chặng 3 sau lệnh `LOAD`.** Khi gộp nhiều bảng qua `MULTIEQUAL` (`T6_dual_table`), đi qua biến tạm trên stack, hoặc có vòng lặp sau `LOAD`, luồng dữ liệu sau bảng có thể rối trở lại. Cần khóa chặt Chặng 3 chỉ nhận đồ thị phi chu trình gồm `COPY`, `SEXT`/`ZEXT`, `MULTIEQUAL`, phép cộng hoặc dịch với hằng `anchor`, và lực lượng tập `<= K`; ngoài lớp đó thì từ chối an toàn.
3. **Nút thắt khoanh ranh giới block `.rodata` trên nhị phân đã strip.** Để cận trên và cận dưới của `B_table` không cắt lẹm sang dữ liệu khác, cần phối hợp ba nguồn thông tin: dấu vết ELF còn sót (symbol, relocation chưa strip hết, hoặc địa chỉ tham chiếu của chuỗi/bảng kề cận), điều kiện guard `idx < N` trong hàm nếu còn, và quét kiểm chứng từng phần tử từ `base_table` (đưa qua Chặng 3 nếu là bảng tương đối) sao cho kết quả ra địa chỉ lệnh căn chỉnh 2 hoặc 4 byte nằm trong `.text` (hoặc thân hàm hiện tại), gặp phần tử hỏng hoặc đụng dữ liệu khác thì dừng.

Định nghĩa trạng thái Có/Không của ba chặng để xét đủ $2^3 = 8$ tổ hợp trên thực tế RV32I:
- **Chặng 1 (`C1`):** có logic tính biến chọn hoặc chỉ số động phức tạp (nhận tham số ngoài, vòng lặp, nhiều nhánh lồng, guard tách xa).
- **Chặng 2 (`C2`):** có đọc bảng dữ liệu tĩnh trong `.rodata` (`LOAD` từ mảng con trỏ hoặc mảng offset).
- **Chặng 3 (`C3`):** có phép biến đổi số học lên địa chỉ code trước khi nhảy (`anchor + sext(off)`, cộng `base`, bù trừ hằng số).

| Mã | Tổ hợp (`C1, C2, C3`) | Thiếu chặng | Dạng mã máy RV32I ngoài thực tế | Cách mô hình BPA + Finite-Set thích ứng |
|---|---|---|---|---|
| `0` | Có, Có, Có | Đủ 3 chặng | Bảng nhảy tương đối (`-Os`, `-fPIC`) có logic tính `idx` phức tạp hoặc bị inline mất guard | Đất diễn chính: BPA chặt đứt `C1` và gom khối bảng ở `C2` ra tập `S_off`, Finite-Set tính chính xác `C3` ra tập đích |
| `1` | Có, Có, Không | Thiếu `C3` | Bảng nhảy địa chỉ tuyệt đối 32-bit (`-O2` non-PIC), gồm cả gom nhiều bảng (`T6_dual_table`) hoặc `idx` qua vòng lặp | Thích ứng tốt: BPA giải `C1` và `C2` lấy thẳng tập địa chỉ từ `.rodata`, tầng Finite-Set hợp nhánh (nếu có nhiều bảng) và kiểm tra căn chỉnh |
| `2` | Có, Không, Có | Thiếu `C2` | Gồm 2 dạng tách biệt: (`2a`) gộp hằng số qua `MULTIEQUAL` rồi cộng trừ (`T3_nested`, `T4_phi3_affine`); (`2b`) nhảy bước đều `base + idx * stride` không qua bảng với `idx` đầu vào có guard | Dạng `2a`: bỏ qua BPA, Finite-Set giải trọn vẹn. Dạng `2b`: điểm mù của cả hai (không có bảng cho BPA, `idx` là `INPUT` chưa rõ cận với Finite-Set), buộc trả `REFUSED` nếu `JumpBasic` của Ghidra cũng trượt |
| `3` | Không, Có, Có | Thiếu `C1` | Chọn 1 hoặc vài ô tĩnh cố định trong `.rodata` rồi cộng `anchor` (dạng tương đối của `T5_phi_table`) | Gọn: Finite-Set đi thẳng từ đầu tới cuối, hoặc BPA gom khối nhỏ |
| `4` | Không, Không, Có | Thiếu `C1, C2` | Nạp hằng số trên một hoặc vài nhánh rồi cộng trừ (`lui`/`addi`, cộng hằng) | Không cần BPA; 1 nhánh thì Ghidra tự gấp gọn, nhiều nhánh hằng qua `MULTIEQUAL` thì Finite-Set giải hết |
| `5` | Không, Có, Không | Thiếu `C1, C3` | Đọc thẳng địa chỉ tuyệt đối từ 1 hoặc vài ô bất biến trong `.rodata` | Finite-Set kèm chốt chặn `.rodata` giải trực tiếp |
| `6` | Có, Không, Không | Thiếu `C2, C3` | Gồm 2 dạng tách biệt: (`6a`) chọn trực tiếp hằng địa chỉ qua nhánh (`T1_phi2`, `T2_phi3`, một số `computed goto`); (`6b`) đích lấy từ tham số `a0`, giá trị trả về `CALL`, RAM/Heap, hoặc tail-call qua con trỏ hàm (`return fp(x)` thành `jr reg`) | Dạng `6a`: Finite-Set giải trọn vẹn. Dạng `6b`: ngoài phạm vi nhảy bảng nội hàm, bắt buộc từ chối an toàn (`UNSUPPORTED_INPUT` hoặc `UNSAFE_MEMORY_LOAD`) |
| `7` | Không, Không, Không | Thiếu cả 3 | `t0 = const; jr t0` (thực chất là nhảy trực tiếp) | Sau bước SSA của Ghidra đã gấp thành hằng số đơn, không phải ca khó |

Ba điểm rút ra từ bảng trên:
- Mô hình ghép không bị sụp đổ khi thiếu chặng, vì mỗi chặng thiếu làm tầng tương ứng rút gọn thành bước đi thẳng.
- Cần thừa nhận rõ hai giới hạn cứng: dạng `2b` (`base + idx * stride` không qua bảng, đòi hỏi Bounds Analysis kiểu SJA) và dạng `6b` (đích lấy từ ngoài hàm hoặc RAM khả biến).
- Trên RV32I bật `-O2`/`-Os`, lệnh `return callback(x);` hay được GCC/Clang tối ưu thành tail-call `jr t1` (`jalr x0, 0(t1)`). Vì `rd = x0`, SLEIGH nâng lệnh này thành `BRANCHIND` dù bản chất là lời gọi hàm gián tiếp (`6b`). Khi đo đạc thực nghiệm bắt buộc phải tách riêng nhóm này, nếu không tỷ lệ `BRANCHIND` sẽ bị hiểu sai nặng.

# Kế hoạch Khảo sát Thực nghiệm Corpus RV32I & Danh mục Nhiệm vụ

> Tài liệu tổng hợp ranh giới Fact vs Hypothesis, quy trình 4 bước Empirical Corpus Survey trên GCC/Clang RV32I và danh mục việc cần làm.
> Kế thừa từ Phần 4–5 của `tóm tắt project.md` (cập nhật đường dẫn sang cấu trúc 5 nhánh mới ngày 2026-11-22).
## Phần 4: Khoảng trống bằng chứng và kế hoạch khảo sát thực nghiệm

### 4.1. Thực trạng số liệu: Fact vs Hypothesis

Hai câu hỏi quyết định giá trị thực tiễn của hướng tiếp cận hiện chưa có số liệu trả lời:

1. Trong mã nguồn C biên dịch sang RV32I thực tế (GCC và Clang), mỗi tổ hợp từ `0` đến `7` chiếm tỷ lệ bao nhiêu, và bao nhiêu phần trăm các ca Ghidra thất bại thực sự nằm trong vùng giải được của BPA + Finite-Set?
2. Khi áp dụng bước tách khối `.rodata` theo kiểu BPA cho `BRANCHIND`, tỷ lệ đích giả (do cắt lẹm sang bảng khác hoặc chọn dư trong khối), mức thu hồi cải thiện thêm so với Ghidra gốc, và thời gian chạy thực tế trên nhị phân thật ra sao?

**Fact hiện có trên đĩa:**
- Toàn bộ 12 testcase trong repo hiện là mẫu kiểm soát nhỏ, chưa có số liệu đo đạc trên corpus phần mềm C biên dịch thật. Vì vậy [CONTEXT.md](file:///d:/BT/Project_3/CONTEXT.md#L35) ghi nhận giả thuyết về tần suất ngoài thực tế mới ở mức *Hypothesis*.
- Các bài báo quốc tế như BPA (NDSS 2021 đo `CALLIND` trên x86), SJA (ISSTA 2024) và SoK Disassembly (S&P 2021) không phân loại theo 8 tổ hợp trên và không đo trên RV32I. Do RV32I tách địa chỉ qua nhiều lệnh (`lui`/`auipc`/`lw`/`add`/`jr`) và dùng chung `jalr x0` cho tail-call, không thể lấy phần trăm đo trên x86 để suy cho RV32I.
- BPA gốc dùng Datalog toàn chương trình nên chi phí RAM và thời gian fixpoint cao; còn ở mô hình thu gọn nội hàm, độ phức tạp tập trung vào bước khoanh biên `.rodata` vốn chưa từng được đo thời gian và sai số trên nhị phân thật.

**Hypothesis cần đo để kiểm chứng:**
- Ở mã C thông thường biên dịch `-O2` non-PIC, phần lớn `switch` rơi vào dạng `1` (bảng tuyệt đối); khi bật `-Os` hoặc `-fPIC`/`-fPIE`, tỷ trọng dạng `0` (bảng offset tương đối đủ 3 chặng) tăng mạnh.
- Phần lớn `BRANCHIND` mà Ghidra giải trượt trong firmware nhiều callback có khả năng cao là tail-call qua con trỏ hàm hoặc điều phối ngữ cảnh RTOS (dạng `6b`).
- Các dạng `2a` như `T3_nested` hay `T4_phi3_affine` thường ít gặp trong mã C thông thường, chủ yếu xuất hiện ở máy ảo/trình thông dịch dùng `computed goto`, máy trạng thái viết tay, hoặc đoạn mã được tối ưu gộp đuôi nhánh.

### 4.2. Kịch bản Empirical Corpus Survey trên RV32I

Thay vì đoán tỷ lệ hay cài đặt vội thuật toán mới, cần chạy một khảo sát thực nghiệm bằng chính bộ công cụ đã có trên máy (WSL GCC 15.2.0, Clang 21.1.8, Ghidra 12.1.4 headless, tận dụng sẵn logic nhận diện site trong [DumpRecovery.java](file:///d:/BT/Project_3/benchmark/ghidra_scripts/DumpRecovery.java)). Quy trình gồm 4 bước:

1. Chọn tập mã nguồn C cỡ vừa thuộc 4 nhóm đại diện cho hệ nhúng RV32I: nhóm nhúng và RTOS chuẩn (CoreMark, ứng dụng mẫu FreeRTOS hoặc Zephyr); nhóm parser và nén dữ liệu nhiều `switch` (zlib, cJSON, hoặc HTTP/MQTT parser); nhóm thông dịch bytecode có `computed goto` (Lua, mini-regex, hoặc lõi QuickJS); và nhóm mã nhiều callback/con trỏ hàm để đo riêng tỷ lệ nhiễu từ tail-call.
2. Biên dịch sang ELF RV32I và RV32IC theo 3 bộ cờ phổ biến (`-O2`, `-Os`, `-O2 -fPIC`) trên cả GCC lẫn Clang; giữ lại một bản có DWARF debug info để đối chiếu mã nguồn và một bản strip để đưa vào Ghidra phân tích như nhị phân thực tế.
3. Chạy script Ghidra headless quét tất cả lệnh `jalr` (`rd = x0, rs1 != ra`) trong từng ELF, tách rõ hai nhóm: Ghidra phục hồi sạch và Ghidra báo `Too many branches` hoặc hạ cấp thành `CALLIND`.
4. Phân loại toàn bộ nhóm Ghidra thất bại (cùng mẫu đối chứng từ nhóm thành công) vào đúng 8 ô `0`..`7`, trong đó tách riêng tail-call của dạng `6b` dựa vào DWARF và mã nguồn C gốc. Nếu chạy thử nghiệm thuật toán tách block BPA, đo đủ 3 nhóm chỉ số: tỷ lệ đích giả trên tổng đích thu hồi, số site và số đích cứu thêm so với Ghidra gốc cộng với Finite-Set hiện tại, và thời gian chạy mỗi site/binary cùng kích thước tập giá trị trung bình.

Kết quả đo đạc này quyết định hướng đi tiếp theo. Nếu dữ liệu thật cho thấy trong nhóm `BRANCHIND` nội hàm mà Ghidra thất bại, dạng `0` và `1` chiếm tỷ trọng đáng kể (và tỷ lệ sai số khi tách block kiểm soát được), ta có căn cứ vững để chọn Hướng A và biết chính xác mẫu mã cần ưu tiên. Ngược lại, nếu đa số ca Ghidra trượt là tail-call (`6b`) hoặc rơi vào ngách nhỏ, ta tránh mất nhiều tuần viết code cho trường hợp hiếm gặp và đưa thẳng bảng số liệu thực nghiệm này vào Chương 2 và Chương 4 của luận văn.

## Phần 5: Ngã rẽ chiến lược và danh mục việc cần làm

### 5.1. Hai hướng chiến lược để chốt đồ án

Dựa trên số liệu khảo sát ở Mục 4.2, chọn một trong hai hướng:

1. **Hướng A (nâng cấp theo mô hình ghép BPA + Finite-Set):** bổ sung bước khoanh ranh giới block trong `.rodata` (cùng cân nhắc ô stack cục bộ hoặc xử lý chu trình đơn giản) để giải nhóm chỉ số phức tạp (`T0_table` chạy độc lập, bảng nhảy tương đối `-Os`/`-fPIC`, chỉ số qua vòng lặp/rẽ nhánh rối), đo lại sai số, mức thu hồi, thời gian chạy, rồi cập nhật Chương 3, 4, 5. Hướng này đòi hỏi thêm thời gian cài đặt và kiểm chứng.
2. **Hướng B (giữ lõi code hiện tại, chuẩn hóa lý thuyết cho khớp thực tế):** giữ nguyên 2 file lõi đã ổn định cùng 45/45 test xanh; sửa Chương 2 và Chương 3 luận văn để bỏ tuyên bố "không tính numeric offset", mô tả đúng bản chất code là *Phân tích tập giá trị hữu hạn cục bộ trên High P-code SSA kết hợp kiểm soát phân vùng bộ nhớ bất biến*. CompCert/BPA được trích dẫn làm cơ sở phân vùng `.rodata` vs `.data`, còn mô hình ghép BPA và số liệu khảo sát corpus đưa vào phần Khảo sát hoặc Hướng phát triển.

### 5.2. Danh mục việc cần làm (hợp nhất)

#### Nghiên cứu và thực nghiệm corpus
1. Chốt danh sách mã C cụ thể theo 4 nhóm ở Mục 4.2, xây dựng bộ tiêu chí phân loại tự động 8 tổ hợp `0`..`7` từ High P-code SSA đối chiếu với DWARF (đặc biệt quy tắc lọc tail-call `6b`), rồi chạy Empirical Corpus Survey trên RV32I/RV32IC.
2. Bổ sung vào bộ kiểm chuẩn các testcase đại diện cho dạng `0` (bảng nhảy offset tương đối `-Os`/`-fPIC`) và mẫu tail-call `6b` (phải từ chối an toàn với `UNSUPPORTED_INPUT`).
3. Nếu chọn Hướng A: nghiên cứu cơ chế khoanh ranh giới khối bảng trong `.rodata` trên ELF đã strip (kết hợp dấu vết ELF, guard `idx < N` nếu còn, và quét kiểm chứng phần tử hợp lệ từ `base_table`), đồng thời quy định ranh giới từ chối rõ cho dạng `2b` (`base + idx * stride`) và `6b`.

#### Dọn dẹp mã nguồn và kiểm thử
1. Kiểm tra `hf.getJumpTables()` trong [RV32IBPARecoveryPlugin.java](file:///d:/BT/Project_3/project/src/riscv_recovery/RV32IBPARecoveryPlugin.java#L377-L428) để giữ đúng vai trò fallback khi Ghidra chưa phục hồi được site, thay vì đánh giá lại cả những site Ghidra đã giải xong.
2. Tách `_discover_elf_memory()` khỏi [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py#L108-L127) bằng cách truyền `BlockMemory` từ [runner.py](file:///d:/BT/Project_3/benchmark/core/runner.py), giữ sạch ranh giới `project/` không phụ thuộc `benchmark/`.
3. Giữ đồng bộ logic và tham số `K` giữa Python và Java sau mọi chỉnh sửa, bảo đảm toàn bộ 45/45 test hiện tại vẫn xanh.

#### Chỉnh sửa luận văn và hồ sơ bằng chứng
1. Soát đối chiếu toàn bộ 6 chương trong `research/docs/DoAn_Report/` với mã nguồn và số liệu đo thật; đặc biệt sửa [3_Cong_nghe.tex](file:///d:/BT/Project_3/research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex#L513) (bỏ khẳng định loại bỏ biến đổi số học offset và cập nhật căn chỉnh 2/4-byte RV32C ở dòng 520), và chỉ đưa bảng số liệu mới vào Chương 2 / Chương 4 sau khi đo xong corpus RV32I.
2. Hạ giọng nhận định quá mức và cập nhật con số test `10/10` trong [BANG_DIEM_PROTOTYPE_PYTHON.md](file:///d:/BT/Project_3/research/evidence/evaluations/BANG_DIEM_PROTOTYPE_PYTHON.md), đồng thời cập nhật [defense_simulation_report.md](file:///d:/BT/Project_3/research/archive/superseded-notes/defense_simulation_report.md) để phản ánh `CRIT-01` và `WARN-04` đã được vá ở commit `8687744`.
