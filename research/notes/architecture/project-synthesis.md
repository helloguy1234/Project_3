# Tổng hợp Đề tài: Phục hồi đích nhảy gián tiếp RV32I trên Ghidra

> Tài liệu phân tích kiến trúc, mắt xích Ghidra, cơ sở lý thuyết VSA/BPA/CompCert, kết quả khảo sát corpus RV32I/RV32IC và định hướng nâng cấp bộ giải 3 chặng.
> Kế thừa từ `tóm tắt project.md`, cập nhật kết quả khảo sát `full-v1` và quyết định Hướng A ngày 2026-11-28.

Đề tài này xử lý bài toán phục hồi tập địa chỉ đích cho lệnh nhảy gián tiếp nội hàm (`BRANCHIND`) trên kiến trúc RV32I/RV32C khi cơ chế nhận diện bảng nhảy sẵn có của Ghidra thất bại. Phần mã nguồn lõi hiện chạy ổn định trong `project/src/` với 2 file (~730 dòng), đạt 12/12 ca kiểm thử tự dựng, đi kèm hạ tầng kiểm chuẩn và khảo sát đạt 83/83 unit test xanh toàn repo. Đợt khảo sát thực nghiệm `full-v1` trên 324 tệp ELF biên dịch từ 9 dự án C nhúng (`9,896` điểm nhảy thuộc mã nguồn corpus) đã chỉ rõ hai điểm nghẽn thực tế cần giải quyết ở chặng cuối. Thứ nhất, tài liệu lý thuyết vẫn gắn nhãn "BPA-Lite (không tính numeric offset)" trong khi code thật tính đủ phép toán địa chỉ. Thứ hai, bộ giải hiện tại đạt `0/204` trên nhóm bảng nhảy `switch` Lớp `0+1` bị lỗi ngoài thực tế vì phụ thuộc cứng vào `HighFunction`, truy ngược xuyên qua `LOAD`, đọc cứng 4 byte và khóa ngưỡng `K = 8`.

| Phần | Nội dung chính |
|---|---|
| [Thuật ngữ cốt lõi](#thuật-ngữ-cốt-lõi-dùng-trong-tài-liệu) | Giải thích nhanh các khái niệm dễ nhầm (`site nội hàm`, `mô hình nội hàm`, `tail-call`, `Raw/High P-code`, `Micro/Macro`...) |
| [Phần 1](#phần-1-bài-toán-branchind-trong-ghidra-và-bộ-mẫu-kiểm-chứng) | Cơ chế xử lý `BRANCHIND` của Ghidra, 4 mắt xích mã nguồn C++, bộ 12 testcase và phản ví dụ `T3_nested` |
| [Phần 2](#phần-2-nền-tảng-lý-thuyết-và-hiện-trạng-mã-nguồn-thực-tế) | Lý thuyết VSA, BPA, CompCert; giải phẫu code thật trong `project/` và `benchmark/`; chẩn đoán chỗ tài liệu lệch code |
| [Phần 3](#phần-3-đề-xuất-mô-hình-ghép-bpa-và-finite-set-cho-branchind) | Giới hạn khi áp dụng nguyên lý BPA cho `BRANCHIND`, mô hình 3 chặng và bảng thích ứng 8 tổ hợp (`0`..`7`) |
| [Phần 4](#phần-4-kết-quả-khảo-sát-thực-nghiệm-corpus-rv32irv32ic-và-bốn-nút-thắt-kỹ-thuật) | Số liệu `full-v1` trên 324 ELF, kiểm định các giả thuyết ban đầu và 4 bức tường khiến `finite_set.py` đạt `0/204` ở Lớp `0+1` |
| [Phần 5](#phần-5-quyết-định-chiến-lược-hướng-a-và-lộ-trình-triển-khai) | Căn cứ chốt Hướng A tại Trạm dừng S4 (`T-20261128-01`) và lộ trình 5 mốc công việc |

## Thuật ngữ cốt lõi dùng trong tài liệu

Nhiều khái niệm trong phân tích nhị phân khi dịch sang tiếng Việt hoặc viết tắt trong báo cáo thực nghiệm khá khó tra cứu lẻ bên ngoài. Bảng dưới đây giải nghĩa ngắn gọn các thuật ngữ xuất hiện xuyên suốt tài liệu:

| Thuật ngữ | Tên gốc / Ký hiệu | Giải nghĩa dễ hiểu |
|---|---|---|
| Điểm nhảy (`site`) | `Jump site` / `Indirect branch site` | Một vị trí địa chỉ cụ thể trong tệp nhị phân nơi đặt lệnh nhảy gián tiếp qua thanh ghi (ví dụ lệnh `jr t0` tại địa chỉ `0x1002c` được tính là 1 site). Một hàm có hai câu lệnh `switch` độc lập sẽ sinh ra 2 site. |
| Site nội hàm | `Intraprocedural jump site` | Điểm nhảy gián tiếp mà mọi đích đến của nó đều nằm **bên trong cùng một hàm đang chạy** (như nhảy vào các nhánh `case` của `switch`, hoặc `goto *ptr` giữa các nhãn trong cùng hàm). Đối lập với lệnh nhảy ra khỏi hàm hiện tại để chuyển sang hàm khác. |
| Mô hình nội hàm / Phân tích nội thủ tục | `Intraprocedural model / analysis` | Bộ giải chỉ đọc lệnh và lần theo dữ liệu **gói gọn trong phạm vi 1 hàm đơn lẻ**, không đi xuyên qua lời gọi hàm hay biến toàn cục. Nếu giá trị nhảy truyền từ tham số ngoài vào (`a0..a7`) thì từ chối. Ngược lại là **mô hình liên hàm / toàn chương trình** (`interprocedural`, như BPA gốc chạy Datalog nối dữ liệu xuyên hàng nghìn hàm, tốn RAM và thời gian hơn nhiều). |
| Lời gọi đuôi (`tail-call`) | `Tail-call` (`6b_tailcall`) | Tối ưu của trình biên dịch khi dòng cuối hàm A gọi sang hàm B qua con trỏ hàm (`return fp(x);`). Thay vì gọi rồi quay về, trình biên dịch sinh lệnh nhảy `jr t1` (`jalr x0, t1, 0`) bay thẳng sang đầu hàm B. Ở mức lệnh máy nó giống hệt lệnh nhảy bảng `switch`, khiến bộ nâng lệnh SLEIGH của Ghidra xếp nhầm vào `BRANCHIND` dù bản chất là gọi hàm (`CALLIND`). |
| Cặp nhảy/gọi xa `auipc + jr` | `Direct PC-relative jump` (Lớp `7`) | Khi biên dịch RV32 với `-mcmodel=medany`, lệnh nhảy hoặc gọi tới một hàm cố định ở xa được tách thành 2 lệnh: `auipc t0, imm20` rồi `jr imm12(t0)`. Tuy dùng lệnh `jr` qua thanh ghi, đích đến thực chất chỉ là 1 địa chỉ cố định duy nhất. |
| Raw P-code và High P-code SSA | `PcodeOp` vs `PcodeOpAST` (`HighFunction`) | Hai tầng ngôn ngữ trung gian của Ghidra. **Raw P-code** dịch trực tiếp từ từng lệnh máy ngay sau bước giải mã lệnh (luôn có sẵn miễn là vùng nhớ đã disassemble). **High P-code SSA** là đồ thị luồng dữ liệu bậc cao sau khi Decompiler gom hàm, giải biến stack, đánh số biến gán một lần (`SSA`) và chèn nút gộp nhánh `MULTIEQUAL` ($\phi$-node); nếu Decompiler thất bại giữa chừng thì không có `HighFunction` (`MISSING_HIGH`). |
| Lát cắt ngược | `Backward slice` | Phần đồ thị thu được khi đứng tại thanh ghi đích của lệnh `jr target` rồi truy ngược lên các phép toán phía trước xem những lệnh nào đã tính ra giá trị `target`. |
| Mã độc lập vị trí và bảng nhảy tương đối | `PIC` (`-fPIC`) / `Relative jump table` | Chế độ biên dịch cho phép nạp chương trình vào địa chỉ bất kỳ lúc chạy. Bảng nhảy trong `.rodata` khi đó không lưu địa chỉ tuyệt đối 32-bit (Lớp `1`), mà chỉ lưu độ lệch 1, 2 hoặc 4 byte tính từ một mốc `anchor`, lúc chạy mới cộng `anchor + offset` để ra địa chỉ đích (Lớp `0`). |
| Vùng mã mồ côi / sót giải mã | `Orphaned code` (`UNDISASSEMBLED`) | Các khối lệnh nằm bên dưới một bảng nhảy bị gãy. Khi Ghidra không tìm ra tập đích của bảng nhảy phía trên, bộ disassembler không biết đường lần xuống các nhánh `case` bên dưới, bỏ trắng vùng code đó như dữ liệu chưa giải mã. |
| Tỷ lệ trung bình Micro và Macro | `Micro-average` vs `Macro-average` | Hai cách tính phần trăm trên corpus 9 dự án. **Micro** gộp chung tất cả các site của cả 9 dự án rồi chia tổng (dự án nào lớn, nhiều lệnh nhảy như `lua` sẽ kéo tỷ lệ chung về phía nó). **Macro** tính phần trăm riêng trên từng dự án trước rồi lấy trung bình cộng của 9 con số đó để mỗi dự án có trọng số ngang nhau. |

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

Dù toàn workspace có hơn 24.000 file, phần lớn nằm ở các thư mục phụ trợ: `.local/` chứa hơn 14.700 file môi trường, mã nguồn corpus và Ghidra; `benchmark/` chứa hàng nghìn file log và artifact của các đợt chạy trong `runs/`; `archive/` lưu hơn 1.100 file lịch sử; cộng với luận văn 106 trang ([DoAn.pdf](file:///d:/BT/Project_3/research/reports/DoAn_Report/DoAn.pdf)) và các báo cáo phản biện.

Đóng góp kỹ thuật lõi hiện nằm trong `project/src/` gồm đúng **2 file mã nguồn (~730 dòng)** và 1 file kiểm thử:

- [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py) (270 dòng Python) và [test_finite_set.py](file:///d:/BT/Project_3/project/tests/test_finite_set.py) (196 dòng, 10/10 unit tests đều pass trên đồ thị JSON dựng tay). Về bản chất, bộ giải hiện tại là **Finite-Set Backward Evaluator** duyệt đệ quy ngược trên đồ thị High P-code SSA với 19 opcode và các biên chặn an toàn: giới hạn kích thước tập `K=8`, ngân sách duyệt `budget=200`, độ sâu `max_depth=100`, phát hiện chu trình (`CYCLE`), chặn đầu vào ngoài hàm (`UNSUPPORTED_INPUT`), kiểm tra căn chỉnh 2 hoặc 4 byte (`RV32_ALIGNMENT` cho RV32I/RV32C), và chốt chặn toán tử `LOAD` chỉ được đọc từ phân đoạn `.rodata` không có cờ ghi `PF_W` (`UNSAFE_MEMORY_LOAD`). Giải thích riêng về nguồn gốc và cơ chế của thuật toán này xem tại [finite-set-backward-analysis.md](file:///d:/BT/Project_3/research/notes/theory/finite-set-backward-analysis.md).
- [RV32IBPARecoveryPlugin.java](file:///d:/BT/Project_3/project/src/riscv_recovery/RV32IBPARecoveryPlugin.java) (462 dòng Java) đưa thuật toán đó vào Ghidra dưới dạng `GhidraScript` (chạy qua GUI hoặc `analyzeHeadless -postScript`). Script tự dò các site `BRANCHIND` (kể cả khi Ghidra đã hạ cấp thành `CALLIND`), ghi đè đích nhảy in-place qua `addOperandReference`, `COMPUTED_JUMP`, `JumpTable.writeOverride`, gọi `fixupFunctionBody`, rồi `flushCache()` và chạy decompile lượt 2.

Hạ tầng `benchmark/` dùng một lõi thực thi chung là `BenchmarkRunner` trong [runner.py](file:///d:/BT/Project_3/benchmark/core/runner.py) cho cả giao diện CLI ([cli.py](file:///d:/BT/Project_3/benchmark/cli.py)) và giao diện web Streamlit ([app.py](file:///d:/BT/Project_3/benchmark/ui/app.py)), kết hợp đường ống khảo sát tự động `benchmark/corpus_survey/` và [CorpusSurveyScan.java](file:///d:/BT/Project_3/benchmark/ghidra_scripts/CorpusSurveyScan.java). Quy trình vi kiểm chuẩn dùng [DumpRecovery.java](file:///d:/BT/Project_3/benchmark/ghidra_scripts/DumpRecovery.java) (67 dòng) để trích xuất `.dump.txt` và `.target.json` từ Ghidra headless, kiểm chứng ground truth độc lập bằng trình giả lập byte [verify_rv32i.py](file:///d:/BT/Project_3/benchmark/harness/verify_rv32i.py), đạt 73/73 benchmark tests (35 test vi kiểm chuẩn + 38 test khảo sát corpus) và 12/12 valid manifests (`83/83` tests toàn repo).

### 2.4. Chẩn đoán độ vênh giữa tài liệu và mã nguồn hiện tại

So sánh trực diện giữa lý thuyết BPA gốc (NDSS 2021) và code đang chạy cho thấy độ vênh rõ rệt:

| Tiêu chí | BPA gốc (NDSS 2021) | Code thật trong `finite_set.py` và plugin Java |
|---|---|---|
| Bài toán | `CALLIND` (con trỏ hàm) toàn chương trình | `BRANCHIND` (nhảy nội hàm) trong 1 hàm |
| Cơ chế giải | Datalog (Soufflé) chạy points-to toàn cục (fixpoint) | DFS đệ quy ngược trên đồ thị def-use High P-code SSA |
| Có bỏ numeric offset không | Có, gộp toàn bộ offset về 1 block ID | Không, tính chính xác từng địa chỉ (`a + b`, `a + b*c`, `a << b`) trong tập `|S| <= 8` rồi gọi `read_word(ptr_addr)` |
| Phần lấy từ CompCert/BPA | Mô hình khối đầy đủ cho global, stack, heap | Chỉ lấy chốt chặn phân vùng bất biến: cho phép `LOAD` trong `.rodata` (không có cờ `PF_W`), từ chối `.data`, stack, heap (`UNSAFE_MEMORY_LOAD`) |
| Khi gặp vòng lặp / logic phức tạp | Gộp theo khối (chấp nhận dư đích trong khối) | Từ chối hẳn (`REFUSED` / $\top$) khi gặp `CYCLE`, `INPUT`, RAM ghi được, hoặc `|S| > 8` |

Nguyên nhân lệch pha xuất phát từ quá trình phát triển (ghi trong [input_2.txt](file:///d:/BT/Project_3/research/evidence/source-audits/input_2.txt#L460-L575) và [WORKLOG.md](file:///d:/BT/Project_3/.agents/memory/WORKLOG.md#L140-L147)): đề tài vốn bắt đầu với bộ đánh giá tập hữu hạn ngược trên High P-code SSA cho các mẫu `T2`, `T3_nested`, `T4`. Khi ghép thêm khung lý thuyết BPA/CompCert ngày 24/10, phần lõi DFS finite-set giữ nguyên, chỉ bổ sung kiểm tra `.rodata` không có cờ `PF_W` rồi gắn tên "BPA-Lite". Lịch sử phát triển đó để lại 5 tồn đọng cần giải quyết đồng bộ khi triển khai Hướng A:

1. Chương 3 luận văn ([3_Cong_nghe.tex](file:///d:/BT/Project_3/research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex#L513)) viết *"giải thuật của đồ án loại bỏ sự phụ thuộc vào các biến đổi số học phức tạp"*, mâu thuẫn với [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py#L214-L254) đang tính đầy đủ offset số học; [đoạn kế tiếp](file:///d:/BT/Project_3/research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex#L520-L522) vẫn ghi căn chỉnh cố định 4 byte thay vì 2/4 byte của RV32C.
2. Văn phong ở một số báo cáo thực nghiệm cũ còn phóng đại, chẳng hạn [BANG_DIEM_PROTOTYPE_PYTHON.md](file:///d:/BT/Project_3/research/evidence/evaluations/BANG_DIEM_PROTOTYPE_PYTHON.md#L85-L88) gọi 12 ca kiểm thử nhân tạo là *"chứng minh một cách thuyết phục và không thể chối cãi"* và vẫn ghi số test cũ là 8/8.
3. Bản lưu trữ [defense_simulation_report.md](file:///d:/BT/Project_3/research/archive/superseded-notes/defense_simulation_report.md) liệt kê `CRIT-01` (căn chỉnh RV32C) và `WARN-04` (`INT_NOTEQUAL`) từ thời điểm trước khi commit `8687744` vá hai lỗi này. Hệ thống bộ nhớ sống trong `.agents/memory/` đã được đồng bộ đến ngày 2026-11-28.
4. Thuật toán đang viết lặp giữa Python và Java nên sửa logic hoặc tham số `K` phải sửa cả hai nơi. Ngoài ra, vòng lặp trong [RV32IBPARecoveryPlugin.java](file:///d:/BT/Project_3/project/src/riscv_recovery/RV32IBPARecoveryPlugin.java#L377-L428) gọi `solver.evaluate()` trên mọi site tìm thấy mà chưa kiểm tra `hf.getJumpTables()` xem Ghidra đã giải xong site đó chưa.
5. Hàm `_discover_elf_memory()` trong [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py#L108-L127) tự đi dò ELF trong thư mục `benchmark/`, vi phạm nhẹ quy tắc tách biệt `project/` không phụ thuộc `benchmark/`.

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

Khi hiện thực mô hình ghép 3 chặng, bộ giải phải tuân thủ ba ranh giới cấu trúc:

1. **Rẽ nhánh tự động theo sự hiện diện của `LOAD(.rodata)`.** Hai nhóm không đi qua bảng `.rodata` gồm nhóm gán hằng địa chỉ qua `MULTIEQUAL` (`T1`, `T2`, `T3_nested`, `T4_phi3_affine`) và nhóm tính thẳng `base + idx * stride`. Lát cắt ngược gặp `LOAD(ptr)` trỏ vào `.rodata` mới kích hoạt tầng BPA (Chặng 1-2 với ngưỡng bảng `K_table` riêng, rồi sang Chặng 3), còn không có `LOAD` thì chạy thẳng Finite-Set với ngưỡng tổ hợp `K_phi = 8`.
2. **Khóa chặt tập toán tử ở Chặng 3 sau lệnh `LOAD`.** Khi gộp nhiều bảng qua `MULTIEQUAL` (`T6_dual_table`), đi qua biến tạm trên stack, hoặc có vòng lặp sau `LOAD`, luồng dữ liệu sau bảng có thể rối trở lại. Chặng 3 chỉ nhận đồ thị phi chu trình gồm `COPY`, `SEXT`/`ZEXT`, `MULTIEQUAL`, phép cộng hoặc dịch với hằng `anchor`; ngoài lớp đó thì từ chối an toàn.
3. **Khoanh ranh giới khối `.rodata` trên nhị phân đã strip.** Để cận trên của `B_table` không cắt lẹm sang dữ liệu kế bên, bộ chặn biên bảng (Table Boundary Oracle) phối hợp ba tầng điều kiện dừng: cận guard cục bộ `idx < N` trước điểm nhảy nếu còn, dấu vết tham chiếu dữ liệu hoặc symbol kề cận trong `.rodata`, và kiểm chứng từng phần tử từ `base_table` sau khi qua Chặng 3 phải rơi vào địa chỉ lệnh căn chỉnh 2 hoặc 4 byte hợp lệ trong `.text` (không vượt sang hàm khác).

Định nghĩa trạng thái Có/Không của ba chặng để xét đủ $2^3 = 8$ tổ hợp trên thực tế RV32I:
- **Chặng 1 (`C1`):** có logic tính biến chọn hoặc chỉ số động phức tạp (nhận tham số ngoài, kết quả `CALL`, vòng lặp, nhiều nhánh lồng, guard tách xa).
- **Chặng 2 (`C2`):** có đọc bảng dữ liệu tĩnh trong `.rodata` (`LOAD` 1, 2 hoặc 4 byte từ mảng con trỏ hoặc mảng offset).
- **Chặng 3 (`C3`):** có phép biến đổi số học lên địa chỉ code trước khi nhảy (`anchor + sext(off)`, cộng `base`, bù trừ hằng số).

| Mã | Tổ hợp (`C1, C2, C3`) | Thiếu chặng | Dạng mã máy RV32I ngoài thực tế | Cách mô hình BPA + Finite-Set thích ứng |
|---|---|---|---|---|
| `0` | Có, Có, Có | Đủ 3 chặng | Bảng nhảy tương đối (`-Os`, `-fPIC`, hoặc GCC RV32) có logic tính `idx` động | Đất diễn chính: BPA chặt đứt `C1` và gom khối bảng ở `C2` ra tập `S_off`, Finite-Set tính chính xác `C3` ra tập đích |
| `1` | Có, Có, Không | Thiếu `C3` | Bảng nhảy địa chỉ tuyệt đối 32-bit (phổ biến ở Clang non-PIC), gồm cả gom nhiều bảng (`T6_dual_table`) hoặc `idx` qua vòng lặp | Thích ứng tốt: BPA giải `C1` và `C2` lấy thẳng tập địa chỉ từ `.rodata`, tầng Finite-Set hợp nhánh và kiểm tra căn chỉnh |
| `2` | Có, Không, Có | Thiếu `C2` | Gồm 2 dạng: (`2a`) gộp hằng số qua `MULTIEQUAL` rồi cộng trừ (`T3_nested`, `T4_phi3_affine`); (`2b`) nhảy bước đều `base + idx * stride` hoặc `computed goto` giữ con trỏ bảng qua thanh ghi vòng lặp lớn nên lát cắt cục bộ mất dấu `LOAD` | Dạng `2a`: bỏ qua BPA, Finite-Set giải trọn vẹn. Dạng `2b`: điểm mù của lát cắt cục bộ (không thấy bảng `.rodata`, đầu vào lại động), buộc trả `REFUSED` nếu Ghidra cũng trượt |
| `3` | Không, Có, Có | Thiếu `C1` | Chọn 1 hoặc vài ô tĩnh cố định trong `.rodata` rồi cộng `anchor` (dạng tương đối của `T5_phi_table`) | Gọn: Finite-Set đi thẳng từ đầu tới cuối, hoặc BPA gom khối nhỏ |
| `4` | Không, Không, Có | Thiếu `C1, C2` | Nạp hằng số trên một hoặc vài nhánh rồi cộng trừ (`lui`/`addi`, cộng hằng) | Không cần BPA; 1 nhánh thì Ghidra tự gấp gọn, nhiều nhánh hằng qua `MULTIEQUAL` thì Finite-Set giải hết |
| `5` | Không, Có, Không | Thiếu `C1, C3` | Đọc thẳng địa chỉ tuyệt đối từ 1 hoặc vài ô bất biến trong `.rodata` | Finite-Set kèm chốt chặn `.rodata` giải trực tiếp |
| `6` | Có, Không, Không | Thiếu `C2, C3` | Gồm 2 dạng: (`6a`) chọn trực tiếp hằng địa chỉ qua nhánh (`T1_phi2`, `T2_phi3`); (`6b`) đích lấy từ tham số `a0`, giá trị trả về `CALL`, trường struct trong RAM/Heap, hoặc tail-call qua con trỏ hàm (`return fp(x)` thành `jr reg`) | Dạng `6a`: Finite-Set giải trọn vẹn. Dạng `6b`: ngoài phạm vi nhảy bảng nội hàm, bắt buộc từ chối an toàn (`UNSUPPORTED_INPUT` hoặc `UNSAFE_MEMORY_LOAD`) |
| `7` | Không, Không, Không | Thiếu cả 3 | Nhảy/gọi xa trực tiếp tới địa chỉ cố định qua cặp `auipc + jr/jalr` (do `-mcmodel=medany`) hoặc `t0 = const; jr t0` | Thực chất là đích cố định đơn trị, cần lọc riêng khi thống kê để tránh làm loãng mẫu nhảy bảng |

Ba điểm rút ra từ bảng trên:
- Mô hình ghép vẫn chạy xuyên suốt khi thiếu chặng, vì mỗi chặng thiếu làm tầng tương ứng rút gọn thành bước đi thẳng.
- Cần giữ hai giới hạn cứng: dạng `2b` không lộ bảng `.rodata` trong lát cắt cục bộ và dạng `6b` lấy đích từ con trỏ hàm ngoài hàm hoặc RAM khả biến.
- Trên RV32I bật `-O2`/`-Os` với `-mcmodel=medany`, cả lệnh gọi/nhảy xa trực tiếp (`auipc + jr`, Lớp `7`) lẫn tail-call qua con trỏ hàm (`return callback(x);` thành `jr t1`, Lớp `6b_tailcall`) đều có `rd = x0` nên bị SLEIGH nâng thành `BRANCHIND`. Mọi phép đo thực nghiệm bắt buộc phải tách riêng hai nhóm này trước khi tính tỷ lệ lỗi nội hàm.

## Phần 4: Kết quả khảo sát thực nghiệm corpus RV32I/RV32IC và bốn nút thắt kỹ thuật

### 4.1. Quy mô đo kiểm `full-v1` và kiểm định các giả thuyết ban đầu

Để trả lời câu hỏi phân bố thực tế của 8 tổ hợp trên mã C biên dịch thật, đường ống `benchmark/corpus_survey/` kết hợp [CorpusSurveyScan.java](file:///d:/BT/Project_3/benchmark/ghidra_scripts/CorpusSurveyScan.java) đã chạy hai đợt khảo sát (`pilot-b1` và `full-v1`, báo cáo đầy đủ tại [SURVEY_REPORT.md](file:///d:/BT/Project_3/research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md) và 30 mẫu đối chứng mã nguồn tại [spot_check_sample.md](file:///d:/BT/Project_3/research/evidence/evaluations/corpus-survey/full-v1/spot_check_sample.md)).

Tập mẫu `full-v1` biên dịch 9 dự án C nhúng thực tế thuộc 4 họ ứng dụng (`coremark`, `embench-iot`, `freertos_kernel`, `coremqtt`, `mongoose` thay thế `mbedtls` qua Van S3 do thiếu submodule, `picohttpparser`, `zlib`, `lua_switch`, `lua_jumptable`) qua 12 cấu hình (`rv32i` và `rv32imac`, GCC 15.2.0 và Clang 21.1.8, ba mức cờ `-O2`, `-Os`, `-O2 -fPIC`), thu được `324/324` tệp ELF hợp lệ. Toàn bộ `16,124` điểm nhảy thô được đối chiếu DWARF để lọc giữ `9,896` site thuộc mã nguồn corpus với `0` ca rò rỉ từ newlib hay CRT. Riêng cấu hình nền `rv32imac_gcc_O2` có `812` site corpus (`452` vị trí nguồn duy nhất), vượt ngưỡng cỡ mẫu tối thiểu 300 site.

Số liệu thực nghiệm từ `full-v1` giải đáp trực tiếp ba giả thuyết đặt ra trước khi khảo sát:

1. Trên `9,896` site corpus, Lớp `7` (`auipc+jr`) chiếm tới `7,396` site (`74.74%`). Trong `2,500` site còn lại, `6b_tailcall` chiếm `218` site (`8.72%`), tách sạch phần còn lại thành **`2,282` site nội hàm**. Trên tập nội hàm này, Ghidra phục hồi sạch `1,642` site (`71.95%`) và lỗi hoặc thiếu một phần trên **`640` site** (`28.05%` theo micro; `47.37%` theo trung bình macro trên 9 repo; gồm `563` ca `DECOMPILER_FAILED` và `77` ca `PARTIAL_PDB`). Nhóm con trỏ hàm nội hàm `6b_other` (như gọi callback từ trường struct trong `luaE_warning` hay `mongoose`) chỉ chiếm `76/640` ca chưa sạch (`11.88%`), thấp hơn dự đoán ban đầu rằng đa số ca lỗi rơi vào `6b`.
2. Trên `2,282` site nội hàm, Lớp `0` có `912` site (`39.96%`), Lớp `1` có `474` site (`20.77%`), Lớp `2b` có `812` site (`35.58%`), `6b_other` có `84` site (`3.68%`), còn các lớp `3`, `4`, `5`, `6a` đều bằng `0`. Khác với giả thuyết ban đầu chỉ gắn Lớp `0`/`1` theo cờ `-O2` hay `-Os`, phân tách thực tế phụ thuộc mạnh vào trình biên dịch: GCC sinh bảng thuộc Lớp `0` ở cả `-O2` lẫn `-Os`, còn toàn bộ các ca Lớp `1` chưa sạch nằm ở nhánh Clang non-PIC. Tính trong `640` ca Ghidra chưa sạch, **nhóm bảng nhảy Lớp `0+1` chiếm `204/640` ca** (`31.87%` micro; `46.31%` macro theo 9 repo; tăng lên **`59.07%` (`127/215`)** ở nhánh non-PIC và **`61.43%` (`180/293`)** khi tách riêng `lua_jumptable`), xuất phát từ `51` vị trí câu lệnh `switch` duy nhất trong mã nguồn C.
3. Mẫu Lớp `2a` (`T3_nested`) xuất hiện **`0/9,896` lần** trên toàn bộ corpus. Kết quả này xác nhận `T3_nested` chỉ giữ vai trò phản ví dụ có kiểm soát để minh họa điểm mù cục bộ của `JumpBasic2`, tuyệt đối không đại diện cho mã máy do GCC/Clang tự sinh từ C thông thường. Ở Lớp `2b`, một cơ chế đặc thù kéo lệch `360` ca lỗi: riêng `lua_jumptable` khi bật `-O2 -fPIC` chiếm tới **`295/360` ca (`81.9%`)** do vòng lặp máy ảo dùng `computed goto` (`#define vmbreak goto *disptab[GET_OPCODE(i)]`) làm mất `HighFunction` (`288` ca `MISSING_HIGH`, `7` ca `CALLIND`), dù ở non-PIC chính Ghidra giải sạch `437/441` ca `lua_jumptable`.

### 4.2. Bốn bức tường kỹ thuật khiến `finite_set.py` hiện đạt `0/204` trên Lớp `0+1`

Khi chạy bộ giải [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py) hiện tại trên `640` ca nội hàm Ghidra chưa sạch, số ca phục hồi đầy đủ là **`0/640`** (chỉ có `2` ca trả về `FINITE_UNDER_MODEL` nhưng bị gấp cụt lát cắt `folded_partial_slice = True`). Truy vấn trực tiếp `sites.jsonl` trên `204` ca lỗi mục tiêu của Lớp `0+1` chỉ ra bốn bức tường kỹ thuật nối tiếp nhau:

1. Đứt gãy trước khi có High P-code (`168/204` ca = `82.35%`). Trong đó `100` ca ở trạng thái `UNDISASSEMBLED` (Ghidra Auto-Analysis chưa dịch ngược tới lệnh `jr`/`c.jr`, thường do một bảng nhảy phía trên bị gãy làm mồ côi các khối lệnh bên dưới) và `68` ca ở trạng thái `MISSING_HIGH` (`48` ca `PARTIAL_PDB` và `20` ca `DECOMPILER_FAILED` không xuất nút tương ứng trong `HighFunction`). Chỉ có `36/204` ca lọt tới `HighFunction` (`34` ca `REFUSED`, `2` ca bị gấp lát cắt). Bù lại, cả **`204/204` ca Lớp `0+1`** đều dựng được đồ thị `raw_graph` đầy đủ (`raw_graph_truncated = False`) từ tầng lệnh máy và raw P-code, nên nếu chỉ sửa trên `HighFunction` thì trần thu hồi không vượt quá `36/204` ca.
2. Truy ngược xuyên qua `LOAD` làm nổ `REFUSED` ở Chặng 1 (`34` ca). Trên `34` ca có `HighFunction`, lý do từ chối gồm `UNSUPPORTED_CALL` (`12` ca, chỉ số `switch` lấy từ hàm gọi như `luaL_checkoption`), `UNSUPPORTED_INDIRECT` (`10` ca, biến trạng thái vướng alias bộ nhớ SSA trong vòng lặp như `switch (state->mode)` của `zlib/infback.c`), `UNSUPPORTED_INPUT` (`8` ca, chỉ số đi từ tham số hàm), `RV32_ALIGNMENT` (`2` ca), `UNSUPPORTED_SUBPIECE` (`1` ca), và `UNSAFE_MEMORY_LOAD` (`1` ca do `-fPIC` gộp `.rodata` chung segment có cờ ghi). Số liệu này buộc bộ giải phải cắt đứt truy ngược chỉ số `idx` ngay tại lệnh `LOAD(.rodata)` theo đúng sơ đồ 3 chặng ở Phần 3.2.
3. Ngưỡng `K = 8` quá nhỏ và phần tử bảng chỉ có 1 hoặc 2 byte. Đo trên `1,182` bảng nhảy Lớp `0+1` mà Ghidra giải sạch trong corpus cho thấy trung vị là `8` đích, nhưng **`47.1%` (`557` bảng) có trên 8 đích** (`p90 = 14`, lớn nhất `85` đích); trong `63` ca `PARTIAL_PDB` của Lớp `0+1` cũng có **`28.6%` (`18` ca) vượt 8 đích** (lên tới `56` đích). Cùng lúc đó, `BlockMemory.read_word()` hiện chỉ đọc word 4 byte căn chỉnh 4 byte, còn bảng offset tương đối Lớp `0` thường nạp phần tử `1` byte (`lbu`/`lb`) hoặc `2` byte (`lhu`/`lh`). Bộ giải mới cần giữ `K_phi = 8` cho nhánh tổ hợp không bảng, tách riêng `K_table = 256` và hỗ trợ đọc `1/2/4` byte cho nhánh quét tuyến tính bảng `.rodata`.
4. Khoanh biên khối `.rodata` trên nhị phân đã strip. Đây là câu hỏi thực nghiệm còn lại cần đo khi nâng cấp code: một khi cắt bỏ Chặng 1 trên tệp ELF không còn symbol, bộ chặn biên bảng 3 tầng (local guard, tham chiếu `.rodata` kề cận và kiểm tra đích lệnh hợp lệ trong phạm vi hàm) cứu được bao nhiêu trong `204` ca Lớp `0+1` mà vẫn giữ đúng `0` cạnh giả nhảy xuyên hàm.

## Phần 5: Quyết định chiến lược Hướng A và lộ trình triển khai

### 5.1. Căn cứ chốt Hướng A tại Trạm dừng S4 (`T-20261128-01`)

Tại Trạm dừng S4 ngày `2026-11-28`, đối chiếu ma trận chi phí và lợi ích trong [SURVEY_REPORT.md](file:///d:/BT/Project_3/research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md#L123-L136) với quỹ thời gian khoảng 4 tuần còn lại, dự án chọn **Hướng A ở mức đầy đủ cho Lớp `0+1`** (theo dõi tại nhiệm vụ `T-20261128-01` trong [TASK.md](file:///d:/BT/Project_3/.agents/memory/TASK.md)) thay vì dừng ở Hướng B.

Phạm vi nâng cấp tập trung giải quyết nhóm **`204` ca bảng nhảy Lớp `0+1`** bằng kiến trúc ghép 3 chặng (BPA khoanh khối `.rodata` ở Chặng 1-2 kết hợp Finite-Set tính địa chỉ code ở Chặng 3), đi kèm cơ chế **Disassemble bù và Raw P-code fallback** khi thiếu `HighFunction`. Cách đi này xóa bỏ độ vênh lý thuyết `DE-09` và khép kín vòng lặp nghiên cứu từ phát hiện điểm nghẽn trên corpus thật đến cải thiện định lượng đo lại được.

Để kiểm soát tiến độ 4 tuần và giữ kỷ luật an toàn, dự án đặt ba ranh giới không làm: bỏ qua phương án nửa vời chỉ sửa trên `HighFunction` (vì sót `168/204` ca ngay từ đầu vào), giữ nguyên từ chối an toàn cho toàn bộ nhóm con trỏ hàm `6b` (`218` ca `6b_tailcall` và `76` ca `6b_other`), và tách nhóm `lua_jumptable -fPIC` (`295` ca Lớp `2b` đòi hỏi phân tích liên khối toàn hàm lớn kèm xử lý relocation `.data.rel.ro`) khỏi phạm vi bắt buộc.

### 5.2. Lộ trình công việc hợp nhất (M1 đến M5)

Các đầu việc khảo sát corpus đã hoàn tất được khóa lại; phần công việc còn lại chia thành 5 mốc tuần tự của `T-20261128-01`:

1. M1 (Đặc tả kỹ thuật và kế hoạch kiểm thử): Thiết kế luật nhận diện `LOAD(.rodata)` `1/2/4` byte trên cả `high_graph` lẫn `raw_graph`, quy tắc dừng 3 tầng của Table Boundary Oracle (local guard, ranh giới tham chiếu `.rodata`, kiểm tra lệnh hợp lệ trong `.text` và phạm vi hàm), cùng tập toán tử Chặng 3 (`SEXT`/`ZEXT`, cộng `anchor` PC-relative, hợp nhánh `MULTIEQUAL`).
2. M2 (Nâng cấp lõi `finite_set.py` và kiểm thử đơn vị): Cài đặt mô hình 3 chặng với hai ngưỡng tách biệt (`K_phi = 8`, `K_table = 256`), hỗ trợ đọc `.rodata` `1/2/4` byte và fallback trên `raw_graph`; tách bỏ `_discover_elf_memory()` khỏi [finite_set.py](file:///d:/BT/Project_3/project/src/riscv_recovery/finite_set.py#L108-L127) để `project/` không phụ thuộc `benchmark/`. Giữ nguyên 12/12 testcase kiểm soát cũ và đo thử offline ngay trên `sites.jsonl` của `full-v1`.
3. M3 (Đồng bộ `RV32IBPARecoveryPlugin.java` và vòng lặp Ghidra): Bổ sung kiểm tra `hf.getJumpTables()` đầu vòng lặp trong [RV32IBPARecoveryPlugin.java](file:///d:/BT/Project_3/project/src/riscv_recovery/RV32IBPARecoveryPlugin.java#L377-L428) để bỏ qua site Ghidra đã giải sạch; thêm bước gọi `DisassembleCommand` bù cho vùng mã mồ côi, trích `raw_graph` khi vắng `HighFunction`, ghi `JumpTable.writeOverride`, disassemble các đích mới lộ ra, gọi `fixupFunctionBody` và chạy decompile lượt 2.
4. M4 (Đánh giá hậu kiểm trên corpus thực tế): Chạy kiểm chứng lại từ `pilot-b1` sang `full-v1` (xuất sang thư mục kết quả mới, bảo toàn hồ sơ baseline `full-v1`), đo mức thu hồi tăng thêm trên `204` ca Lớp `0+1`, thời gian chạy mỗi site/binary, và đối chiếu DWARF để xác nhận `0` cạnh giả nhảy xuyên hàm.
5. M5 (Đồng bộ luận văn và bảng điểm): Cập nhật toàn bộ 6 chương trong `research/reports/DoAn_Report/` theo kiến trúc 3 chặng và bảng số liệu Before/After trên cả 12 mẫu chuẩn lẫn 324 ELF thực tế (sửa câu chữ tại [3_Cong_nghe.tex](file:///d:/BT/Project_3/research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex#L513-L522), đồng bộ lại [BANG_DIEM_PROTOTYPE_PYTHON.md](file:///d:/BT/Project_3/research/evidence/evaluations/BANG_DIEM_PROTOTYPE_PYTHON.md) và [BANG_DIEM_CO_SO_GHIDRA_BASELINE.md](file:///d:/BT/Project_3/research/evidence/evaluations/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md)), biên dịch lại [DoAn.pdf](file:///d:/BT/Project_3/research/reports/DoAn_Report/DoAn.pdf) sạch lỗi.
