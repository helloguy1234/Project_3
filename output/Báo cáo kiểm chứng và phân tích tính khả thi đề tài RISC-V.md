# BÁO CÁO KIỂM CHỨNG VÀ PHÂN TÍCH TÍNH KHẢ THI ĐỀ TÀI RISC-V

Phục hồi đích nhảy gián tiếp qua các điểm hội tụ dữ liệu — đối chiếu báo cáo cũ, mã nguồn và thực nghiệm. Ngày kiểm chứng: 17/10/2026.

## 1. Kết luận để quyết định chọn đề tài

**Có vấn đề thật để làm, và đã có phản ví dụ chạy được.** Trong sản phẩm RISC-V-disassembler cũ, một ca có bốn đích hợp lệ chỉ phục hồi được hai. Trên cả Ghidra **12.0.4 và 12.1.4**, một ELF RV32I có ba đích qua hai điểm hội tụ lồng nhau chỉ có reference tới hai đích. Một bộ đánh giá tập hữu hạn nhỏ, chạy trên P-code thực xuất từ từng bản Ghidra, suy ra đủ ba đích của ca này. Đây là bước tiến từ giả thuyết sang bằng chứng về sự tồn tại của vấn đề và khả năng giải một trường hợp cụ thể. Chi tiết và giới hạn ở mục 4–5.

**Nên làm đề tài ở mức đồ án phân tích tĩnh có benchmark và extension Ghidra.** Tên phù hợp là: “Khảo sát và cải thiện phục hồi đích nhảy gián tiếp cục bộ trên RISC-V bằng phân tích tập giá trị hữu hạn”. Tên này phản ánh cả việc đo năng lực baseline lẫn việc bổ sung một lớp ca đã xác nhận, không mặc định mọi nhánh đa đường đều là lỗi của Ghidra.

**Chưa có cơ sở gọi finite-set/PHI union là thuật toán mới.** Giá trị rõ nhất nằm ở bộ kiểm thử RV32I có tập đích chuẩn, phân tích nguyên nhân bỏ sót, bộ đánh giá có giới hạn và khả năng tích hợp kết quả trở lại Ghidra. Muốn phát triển thành đóng góp nghiên cứu mạnh hơn cần xác nhận thêm trên mã GCC/Clang sinh ra, so sánh cùng điều kiện và chỉ ra cải tiến vượt một vài fixture viết tay. Các công trình về jump-table analysis và miền tập giá trị đã có trước; xem mục 6 và nguồn sơ cấp ở mục 11.

**Có thể tái sử dụng sản phẩm cũ, nhưng mức kế thừa phụ thuộc sản phẩm cuối.** Với prototype độc lập, loader ELF, mô hình binary, decoder cú pháp, CFG và công cụ xuất có ích. Với extension Ghidra, phần kế thừa chính là benchmark, harness đo, ca hồi quy và đặc tả; AST/State riêng không thể dùng nguyên trạng thay cho P-code/SSA. Không nên duy trì hai bộ phân tích đầy đủ trong bản đầu.

## 2. Phạm vi khảo sát và cách hiểu bằng chứng

### 2.1. Bốn tài liệu đầu vào đã xử lý

| Mã | Tài liệu | Cách sử dụng trong bản mới |
|---|---|---|
| D1 | Báo cáo tổng hợp khảo sát và định hướng đề tài RISC-V - bản diễn giải dễ hiểu.docx | Giữ cách giải thích và ví dụ; kiểm chứng các giả thuyết ở mục 3–7. |
| D2 | docs/Báo cáo khảo sát mã nguồn Ghidra và xác định hướng Indirect Branch Recovery khả thi cho RISC-V.docx | Đối chiếu snapshot, pipeline, JumpBasic2, API tích hợp và diễn giải warning. |
| D3 | docs/Báo cáo khảo sát RISC-V-disassembler.docx | Đối chiếu caller production, semantics, test, sample và khả năng kế thừa. |
| D4 | docs/Báo cáo tổng hợp khảo sát và định hướng đề tài RISC-V.docx | Hợp nhất phạm vi, câu hỏi nghiên cứu và tiêu chí thực nghiệm; bỏ các suy luận chưa có chứng cứ. |

Bản mới thay thế vai trò kết luận/định hướng của bốn tài liệu; giữ các bản cũ làm lịch sử khảo sát. Bản trích văn bản có đánh số và ánh xạ tên file nằm tại `analysis/evidence/inputs.json` và `input_1.txt` đến `input_4.txt`.

### 2.2. Những gì thực sự đã kiểm tra

Mã nguồn project cũ được kiểm tra tại HEAD `6ee86e5bb45a6fa02273028fe69e9d7330768fda`. Repo có thay đổi chưa commit ở các vùng khác, nhưng `src/` và `pom.xml` dùng trong audit không khác HEAD. Đã biên dịch mới 44 file production, 25 file test bằng Java 21 và chạy trực tiếp JUnit: 110/110 test thành công. Đây không phải kiểm tra toàn bộ Maven lifecycle hay GUI.

Snapshot Ghidra trong D2 là commit `918d44ebc2962a53d23eeee52b8f44c7816e7815`. Metadata chính thức xác nhận ngày 08/10/2026 và nội dung merge nhánh Ghidra_12.2. Binary cài sẵn được dùng cho lượt thực nghiệm đầu là **12.0.4**, revision `e40ed13014025f82488b1f8f7bca566894ac376b`. Hai đối tượng này được ghi riêng: đọc source 12.2 không biến kết quả chạy 12.0.4 thành kết quả chạy 12.2. [Commit Ghidra đã khảo sát](https://github.com/NationalSecurityAgency/ghidra/commit/918d44ebc2962a53d23eeee52b8f44c7816e7815).

Đã tải và chạy bổ sung bản phát hành chính thức **12.1.4**, revision `8b6bbb857accdfa20dc5b2f5dea471178c2e9fbc`, language/compiler `RISCV:LE:32:default:gcc`. Archive 569.649.598 byte có SHA-256 `ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db`, khớp digest chính thức. Đây là bản phát hành mới nhất được trang release liệt kê tại ngày khảo sát; vẫn **chưa build/chạy đúng snapshot 12.2-DEV** của D2. [Ghidra 12.1.4 chính thức](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build).

Có ba mức kết luận trong báo cáo: xác nhận từ source/tài liệu; xác nhận bằng chạy thực tế trên phiên bản và mẫu cụ thể; và chưa đủ chứng cứ. “Bác bỏ” chỉ áp dụng cho mệnh đề được nêu, không mở rộng thành phủ nhận toàn bộ đề tài. Chẳng hạn một mẫu ba nhánh được giải đủ sẽ bác câu “Ghidra luôn bỏ sót ba nhánh”, nhưng không chứng minh mọi mẫu ba nhánh đều được giải.

### 2.3. Các khái niệm cần để đọc kết quả

| Thuật ngữ | Hiểu trong báo cáo này |
|---|---|
| Site / target | Site là địa chỉ lệnh nhảy đang xét; target là một địa chỉ mà lệnh ấy có thể nhảy tới. |
| ELF / RV32I | ELF là định dạng file nhị phân; RV32I là tập lệnh cơ bản RISC-V 32 bit được chọn làm phạm vi. |
| CFG / reference | CFG là đồ thị các khả năng chuyển điều khiển; reference ghi nhận liên kết từ lệnh tới đích trong Ghidra. |
| P-code / High P-code | Biểu diễn ý nghĩa lệnh của Ghidra; bản High đã qua phân tích và đơn giản hóa. |
| BRANCHIND / CALLIND | Phép nhảy gián tiếp / gọi hàm gián tiếp. Cần phân biệt lệnh gốc với cách decompiler biểu diễn sau khi gặp lỗi recovery. |
| MULTIEQUAL / PHI | Nút biểu diễn một giá trị được nhận từ nhiều đường điều khiển hội tụ. Không phải lệnh CPU. |
| Finite-set / K | Giữ vài khả năng như {A,B,C}; K là số phần tử tối đa cho phép trước khi trả trạng thái không biết. |
| Ground truth / baseline | Tập đích đúng của binary để chấm kết quả / công cụ đối chứng trước khi bổ sung phương pháp. |

Ý tưởng cần kiểm tra rất đơn giản: nếu một đường đặt target=A, đường kia đặt target=B, bộ phân tích nên giữ `{A,B}`. Việc cần chứng minh nằm ở chỗ công cụ hiện có thực sự mất khả năng nào, dữ liệu còn đủ để suy ra không và kết quả bổ sung có đúng với binary hay không.

## 3. Bảng phán quyết đối với các giả thuyết chính

| ID | Nhận định cần kiểm chứng | Phán quyết | Bằng chứng và hệ quả |
|---|---|---|---|
| H1 | Sản phẩm cũ chỉ là disassembler, chưa có recovery thật. | Bác bỏ | Resolver được gọi từ discovery; test và probe chạy được. Giữ làm baseline/hạ tầng. |
| H2 | Khi nhiều đường hội tụ, sản phẩm cũ giữ đủ đích. | Bác bỏ bằng chạy | Ca hai bảng qua engine thật trả 2/4 đích; thứ tự predecessor làm đổi State. |
| H3 | Runtime đang gọi State.join rồi làm mất A/B thành Unknown. | Cần sửa | API join có hành vi đó nhưng production không gọi nó. Runtime hiện chọn một predecessor. |
| H4 | Chỉ đổi State.join là giải quyết được đa đường. | Bác bỏ | Cần traversal nhiều đường, transfer đúng, hợp state và xét lại site khi CFG/state thay đổi. |
| H5 | Worklist discovery đã là bộ giải state/target tới fixpoint. | Bác bỏ | Lệnh đã decode bị bỏ qua; thêm predecessor muộn không tự chạy lại recovery của site cũ. |
| H6 | Semantic AST hiện đầy đủ cho RV32I. | Bác bỏ bằng chạy | ANDI được decode nhưng không có semantic; State giữ giá trị cũ sau lệnh ghi đè. |
| H7 | Test jump table cũ kiểm thử đúng phạm vi BRANCHIND. | Bác bỏ | Ba ELF dùng jalr rd=ra, được decoder phân loại CALL; test chưa đo exact target edges. |
| H8 | Ghidra chưa có backward data-flow/range analysis. | Bác bỏ từ source | Ghidra đã có các cơ chế này; không dùng claim đó làm đóng góp. |
| H9 | JumpBasic2 có giới hạn cấu trúc hai input. | Xác nhận cục bộ | Có kiểm tra hai input trong model; chưa tự chứng minh toàn pipeline bỏ sót. |
| H10 | Mọi PHI ba input hoặc nested merge đều là gap chắc chắn. | Bác bỏ dạng tổng quát | T2 ba nhánh có đủ reference; T3 nested mới thiếu một đích trên bản đã chạy. |
| H11 | Warning “Too many branches” đồng nghĩa thiếu target. | Bác bỏ bằng chạy | T1/T2/T4 có warning nhưng vẫn đủ reference. Phải đo đích tại site. |
| H12 | Có ca RV32I thiếu đích và P-code còn đủ dữ liệu để bổ sung. | Xác nhận T3 ở hai release | Cả 12.0.4/12.1.4 có baseline 2/3; evaluator trên High P-code thật trả đúng 3/3. |
| H13 | Finite-set/PHI union có ngưỡng K là thuật toán mới. | Bác bỏ ở mức nguyên lý | Prior art đã có miền tập và phân tích nhiều đường. Định vị đóng góp triển khai/thực nghiệm. |
| H14 | Tập hữu hạn luôn bằng tập đích khả thi chính xác. | Bác bỏ | Mất tương quan hoặc giữ đường bất khả thi có thể sinh đích thừa. Chưa có chứng minh sound toàn hệ thống. |
| H15 | Relative jump table là khoảng trống mới chắc chắn của Ghidra. | Bác bỏ dạng tổng quát | Ghidra mô phỏng biểu thức target; gap matcher tương đối được xác nhận cho resolver cũ. |
| H16 | SJA, Cifuentes, NEAT và SUNBench25 chỉ là trích dẫn nghi vấn. | Đã xác nhận tồn tại | Nguồn tác giả/nhà xuất bản/hội nghị/repo chính chủ xác nhận. Không xem sự tồn tại là bằng chứng hiệu quả trên RV32I. |
| H17 | Có thể dùng nguyên SUNBench25 làm bộ chuẩn RV32I. | Bác bỏ | Repo hiện chứa x86-64; kế thừa schema/harness, không chuyển nguyên ground truth. |
| H18 | Đã đủ bằng chứng về hiệu quả trên phần mềm thực và novelty nghiên cứu. | Chưa đủ chứng cứ | Hiện là fixture kiểm soát và proof of concept; chưa có corpus GCC/Clang hay so sánh SJA cùng binary. |
| H19 | Issue #9271/#8892 chứng minh thiếu target RV32I. | Không thể suy ra | Issue thực có; #9271 còn nói listing có reference đúng. Chúng chỉ hỗ trợ bối cảnh lỗi decompiler. |
| H20 | Ghidra có cơ chế ghi target/override và sửa thân hàm. | Xác nhận API mẫu | SwitchOverride.java có đủ thao tác; extension mới vẫn chưa triển khai bước ghi/reanalysis. |

Các kết quả H1–H7 có file/dòng và log tại `analysis/evidence/legacy_verification.md`. H8–H11/H15 dựa trên source pinned cùng dump runtime; không suy từ một hàm con sang toàn bộ hệ thống. [Mã jump-table Ghidra theo commit](https://github.com/NationalSecurityAgency/ghidra/blob/918d44ebc2962a53d23eeee52b8f44c7816e7815/Ghidra/Features/Decompiler/src/decompile/cpp/jumptable.cc).

## 4. Kiểm chứng sản phẩm cũ: dùng được gì và giới hạn thật ở đâu?

### 4.1. Pipeline và phản ví dụ đa đường

Pipeline cũ có thật: ELF → BinaryImage → resolve section/symbol → code discovery → assembly/JSON/CFG. Khi gặp `jalr`, discovery có gọi resolver, đọc bảng và đưa target mới trở lại worklist khám phá mã. Đây là nền có thể sử dụng, không phải chỉ có các class chưa nối với nhau.

Tuy nhiên, `IndirectBranchResolver.buildState()` truy ngược tối đa 20 lệnh và dùng predecessor đầu tiên khi có nhiều đường vào. Probe giữ nguyên tập lệnh/CFG nhưng đổi thứ tự edge cho kết quả `t0=0x1040` hoặc `t0=0x1050`. Không có phép hợp hai khả năng trong đường chạy này. `State.join()` chỉ xuất hiện ở định nghĩa và các unit test, nên sửa riêng nó không tác động tới recovery production.

Phản ví dụ cấp engine có guard `a0<2`; tùy `a1`, base bảng là 0x2000 hoặc 0x2010. Hai bảng chứa lần lượt `{0x1040,0x1044}` và `{0x1050,0x1054}`. Cả hai đường đều khả thi. Engine/resolver/đọc memory gốc trả `{0x1040,0x1044}`: precision 1, recall 0,5, exact-match sai. Decoder trong probe trả IR đã kiểm soát để cô lập vấn đề traversal; đây **không phải** kết quả qua một ELF do compiler sinh và cũng không phải kết quả Ghidra. Log: `analysis/legacy/probe.log`.

Discovery có worklist mở rộng vùng mã, nhưng chưa có cơ chế vô hiệu hóa kết quả và xét lại `jalr` khi State/CFG thay đổi. Thiết kế mới cần giải bài toán phụ thuộc này nếu muốn nói phân tích đạt trạng thái ổn định; chỉ đưa địa chỉ vào queue chưa đủ.

### 4.2. Hai vấn đề làm tăng chi phí kế thừa

Thứ nhất, cú pháp decoder rộng hơn semantic AST. Probe giải mã byte thật cho chuỗi `lui t0,2; andi t0,t0,0; jalr x0,0(t0)`. ANDI được nhận dạng đúng nhưng semantic rỗng; State bỏ qua lần ghi đè, giữ 8192 trong khi giá trị thật là 0. Kết quả này chứng minh lỗi transfer/state, chưa khẳng định chuỗi đó sinh sai cạnh jump-table cuối. Muốn tái sử dụng analyzer phải bổ sung semantic hoặc đưa thanh ghi đích về Unknown khi gặp phép ghi chưa hỗ trợ. Còn phải giữ signedness của LOAD, bit width và mask của JALR.

Thứ hai, ba sample ELF jump table cũ có word `0x000380e7`, tức `jalr ra,0(t2)`: chúng là CALL theo decoder cũ. Pseudo `jalr t2` trong assembly không chứng minh đó là jump không ghi link. Mẫu simple còn gán `a0=2` cố định dù test mong đủ bốn case. Điều này có thể hữu ích khi đo candidate của cấu trúc switch, nhưng không phải ground truth tập đích khả thi từ entry. Test hiện đếm các lệnh case, chưa assert chính xác tập cạnh, loại cạnh và nguồn tạo cạnh.

**Kết luận audit:** test xanh chứng minh sản phẩm và bộ test hiện có chạy được. Nó không chứng minh bao phủ đúng phạm vi đề tài mới. Cần sửa corpus và metric trước khi dùng làm thực nghiệm nghiên cứu. Chi tiết raw word, site và caller có trong `analysis/legacy/samples.log` và bản audit.

## 5. Kiểm chứng Ghidra và khả năng giải bằng tập hữu hạn

### 5.1. Thiết kế thí nghiệm và tập đích chuẩn

Đã tạo sáu ELF32 little-endian, RV32I, ET_EXEC có entry 0x10000. Các ca dương dùng `jalr x0,0(t0)` tại site; raw P-code thực tế xác nhận `BRANCHIND`. ELF không có symbol/section table để tránh seed sẵn các case. T0 là bảng tuyệt đối có guard, dùng kiểm tra cấu hình; T1/T2/T3/T4 lần lượt là hợp hai nhánh, ba nhánh, hợp lồng và hợp rồi cộng base. T7 có đích từ input chưa biết, là ca từ chối.

Ca T3 có thể hình dung bằng mã tương đương sau; A=0x10060, B=0x10080, C=0x100a0. Một lần hợp chọn A−4 hoặc B−4, sau đó cộng 4; lần hợp ngoài chọn kết quả đó hoặc C.

```c
if (a0 == 0) target = C;
else {
    if (a1 == 0) tmp = A - 4;
    else         tmp = B - 4;
    target = tmp + 4;
}
goto *target;  /* possible targets: A, B, C */
```

Ground truth đã được kiểm tra độc lập từ **bytes ELF**, không chỉ đọc manifest do generator ghi. Verifier riêng nạp program headers, giải mã RV32I và thực thi tới site với 25 cặp `(a0,a1)` lấy từ `{0,1,2,3,0xffffffff}`. T1–T4 chỉ chia đường theo bằng/khác 0 nên các giá trị này phủ mọi lớp đường liên quan; T0 phủ index 0,1,2 và ngoài cận unsigned. Các đích dương đều có bytes lệnh hợp lệ trong vùng RX. SHA-256 của binary được lưu cùng manifest. Đây là kiểm chứng độc lập có phạm vi, không phải emulator RISC-V đầy đủ hay chứng minh hình thức.

### 5.2. Kết quả baseline hai phiên bản và prototype

| Ca / site | Ground truth tại JALR | Reference baseline ở cả 12.0.4 / 12.1.4 | Evaluator K=8 trên P-code từng bản |
|---|---|---|---|
| T0_table / 0x10020 | 0x10060, 0x10080, 0x100a0 | Đủ 3/3 | Từ chối INPUT; baseline đã xử lý, biểu thức sau decompile đã được chuẩn hóa. |
| T1_phi2 / 0x10018 | 0x10060, 0x10080 | Đủ 2/2, vẫn warning | Đúng 2/2. Không tăng số đích. |
| T2_phi3 / 0x10028 | 0x10060, 0x10080, 0x100a0 | Đủ 3/3, vẫn warning | Đúng 3/3. Không tăng số đích. |
| T3_nested / 0x1002c | 0x10060, 0x10080, 0x100a0 | Chỉ 0x10080, 0x100a0 | Đúng 3/3; thêm đích thật 0x10060. |
| T4_phi3_affine / 0x10030 | 0x10060, 0x10080, 0x100a0 | Đủ 3/3, vẫn warning | Đúng 3/3. Không tăng số đích. |
| T7_unknown / 0x10004 | Chưa biết; không phải tập rỗng | Không dùng để tính precision/recall | Từ chối do INPUT chưa biết. |

Các dump là trạng thái sau auto-analysis; script không thêm reference/override. Đo reference từ chính site thay vì lấy nguyên `JumpTable.getCases()`: T0 metadata chứa thêm default 0x10008, nhưng JALR không nhảy tới default đó. Phải tách khả năng tạo cạnh CFG khỏi khả năng dựng switch của decompiler. T1/T2/T4 là phản ví dụ rõ cho việc đếm warning như số ca thiếu đích.

Hai phiên bản cho cùng tập reference ở cả sáu fixture. Bản tổng hợp máy đọc được nằm tại `analysis/evidence/baseline_results.json`; kết quả 12.1.4 được lưu riêng trong `analysis/ghidra/baseline-12.1.4/`, không ghi đè bằng chứng 12.0.4.

Tại T3, `(a0,a1)=(1,0)` thực sự đi tới 0x10060. Chuỗi tính từ bytes là `0x10000 + 0x5c + 4 = 0x10060`; tại đó có `addi a0,x0,1` rồi return. Dump baseline thiếu reference này. Witness, trace và hash nằm trong `microbench_verification.json`; xem giải thích tại `microbench_review.md`.

### 5.3. P-code còn đủ dữ liệu, nhưng cách lấy site phải đổi

T3 có raw `BRANCHIND`, song sau recovery thất bại, decompiler đổi site thành High `CALLIND`. Biểu thức target vẫn còn hai `MULTIEQUAL` lồng, `INT_ADD`, `COPY`, `CAST` và `PTRSUB`. Nếu extension chỉ duyệt High `BRANCHIND`, nó sẽ bỏ chính ca cần sửa. Cách làm khả thi là xác định site từ raw P-code/computed jump, rồi đối chiếu phép điều khiển High cùng địa chỉ, bao gồm fallback đã được xác nhận có nguồn gốc raw BRANCHIND. Điều này không mở phạm vi sang mọi lời gọi gián tiếp.

Prototype `evaluate_target_sets.py` đã đọc def-use JSON xuất trực tiếp từ từng bản Ghidra, không dựng lại PHI giả để tự kiểm tra. Với T3 của cả hai bản, nó thăm 13 node và trả đúng `{0x10060,0x10080,0x100a0}`. Phải hiểu đúng `CAST` là sao chép giá trị và `PTRSUB` ở High P-code có phép tính **base + offset**; tên PTRSUB không có nghĩa trừ số nguyên. [Ngữ nghĩa P-code bổ sung chính thức](https://ghidra.re/ghidra_docs/languages/html/additionalpcode.html).

Đã kiểm tra các điều kiện từ chối trên cả hai bộ graph: K=2 trên T3 trả SET_LIMIT; ngân sách một node trả BUDGET; chu trình trả CYCLE; input không biết trả UNSUPPORTED_INPUT. Không cắt bỏ phần tử rồi trình bày tập thiếu như đã đầy đủ. Kết quả và hash từng đồ thị nằm trong `analysis/evidence/evaluator_results.json` và `evaluator_results_12.1.4.json`.

Cơ chế tích hợp có ví dụ chính thức: `SwitchOverride.java` thêm COMPUTED_JUMP, ghi JumpTable override và gọi `fixupFunctionBody`. Điều đó xác nhận có API phù hợp, chưa chứng minh writer mới đã chạy đúng. [SwitchOverride tại release 12.1.4](https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.1.4_build/Ghidra/Features/Decompiler/ghidra_scripts/SwitchOverride.java).

**Giới hạn quan trọng:** prototype mới chứng minh suy ra đích trên đồ thị thật; chưa ghi reference/override, chưa sửa function body hay đo decompiler sau tích hợp. Chưa triển khai LOAD tĩnh/range reasoning để xử lý T0 bằng evaluator mới. Chưa đo hiệu năng đại diện và chưa có corpus compiler sinh. Không cộng T0 vào thành tích của evaluator, cũng không coi T7 là một ca exact-match với tập rỗng.

## 6. Có giá trị không, và đóng góp được phép tuyên bố tới đâu?

### 6.1. Bài toán có giá trị thực tế

Nhảy gián tiếp lấy địa chỉ đích từ giá trị được tính trong chương trình. Thiếu một đích làm CFG thiếu cạnh và có thể làm decompiler hiểu sai/không dựng được cấu trúc điều khiển. Phục hồi jump table đã được nghiên cứu ít nhất từ công trình Cifuentes–Van Emmerik, và SJA 2024 tiếp tục xử lý bài toán bằng phân tích trừu tượng. Đây là một bài toán có cơ sở học thuật và ứng dụng; sự tồn tại của bài toán không đảm bảo mọi biến thể đề xuất đều mới. [Cifuentes–Van Emmerik 2001](https://doi.org/10.1016/S0167-6423(01)00014-4), [SJA tại ISSTA 2024](https://2024.issta.org/details/issta-2024-papers/44/Scalable-Sound-and-Accurate-Jump-Table-Analysis).

### 6.2. Những gì đã có trước

Finite-set, ngưỡng kích thước tập và hợp thông tin từ các đường đi đã thuộc kỹ thuật phân tích tĩnh có trước. Ví dụ Eva 22.0 có biểu diễn tập số nguyên và ngưỡng `-eva-ilevel`; cơ chế xấp xỉ của nó không nhất thiết giống chính sách TOP của prototype, nhưng đủ bác claim “giữ {A,B} là ý tưởng mới”. SJA cũng có phân tích nhiều đường và miền cho bài toán jump table. [Eva manual 22.0, mục 6.6.1](https://www.frama-c.com/download/eva-manual-22.0-Titanium.pdf), [SJA bản tác giả](https://www.seclab.cs.sunysb.edu/seclab/pubs/issta24.pdf).

NEAT: A Benchmark for Indirect Control Flow Recovery được xác nhận trên trang SAS 2026. SUNBench25 chính chủ chứa 100 binary x86-64 ELF/PE và ground truth; có thể tham khảo cách tổ chức, không lấy binary đó làm bằng chứng RV32I hoặc biên dịch lại rồi giữ nguyên ground truth. Lượt khảo sát này xác nhận metadata, repo và cách tổ chức; không tái hiện toàn bộ kết quả paper NEAT. [NEAT tại SAS 2026](https://conf.researchr.org/details/splash-issta-2026/sas-2026-papers/18/NEAT-A-Benchmark-for-Indirect-Control-Flow-Recovery), [SUNBench25](https://github.com/Program-Understanding/SUNBench25).

Relative jump table vẫn là phần cần bổ sung cho resolver cũ: pattern `CodeBase + LOAD(TableBase + index*scale)` bị matcher hiện tại từ chối. Tuy nhiên, Ghidra đã có mô phỏng đường tính target và LOAD; không được biến giới hạn matcher cũ thành claim Ghidra chưa biết bảng offset. Một mẫu RV32I cụ thể có giải được hay không vẫn phải chạy baseline.

Hai issue trong D2 cũng tồn tại, nhưng phải đọc đúng nội dung: #9271 báo conditional move và fallback của decompiler trên x86, đồng thời nói listing vẫn có reference đúng; #8892 báo switch coroutine từ clang-20 chưa decompile. Không issue nào thay thế ground truth RV32I hoặc chứng minh T3 có cùng nguyên nhân. Lượt này kiểm chứng nội dung issue, chưa chạy các attachment. [Ghidra #9271](https://github.com/NationalSecurityAgency/ghidra/issues/9271), [Ghidra #8892](https://github.com/NationalSecurityAgency/ghidra/issues/8892).

### 6.3. Định vị đóng góp phù hợp

| Mức đóng góp | Có thể bảo vệ bằng gì? | Trạng thái hiện tại |
|---|---|---|
| Kỹ thuật/đồ án | Corpus RV32I, ground truth độc lập, evaluator có lý do từ chối, adapter Ghidra và demo trước/sau. | Đã có bằng chứng nền và prototype; adapter ghi kết quả còn phải làm. |
| Thực nghiệm | Một lớp hình dạng biểu thức bị bỏ sót, độ nhạy theo compiler/optimization và ablation tái lập. | Mới xác nhận một fixture nested; chưa biết tần suất ngoài thực tế. |
| Thuật toán/nghiên cứu mới | Thành phần phân tích khác prior art, phân tích thuộc tính và cải thiện trên tập đánh giá thích hợp. | Chưa được xác lập; không đưa claim này vào tên/kết luận hiện tại. |

Đề tài có thể đạt chất lượng đồ án tốt dù không phát minh một miền trừu tượng mới. Giá trị tăng khi kết quả có thể kiểm chứng và phạm vi được giải thích chính xác. Nếu mục tiêu bắt buộc là bài báo hoặc novelty thuật toán, hiện chưa đủ bằng chứng để cam kết.

## 7. Đề tài sẽ làm cụ thể những gì?

### 7.1. Đầu vào, đầu ra và phạm vi

Đầu vào bản đầu là ELF32 little-endian RV32I đã được Ghidra phân tích, cùng các site có raw BRANCHIND trong một hàm. Đầu ra là tập candidate target, trạng thái đủ/không đủ dưới mô hình, lý do từ chối và provenance về phép định nghĩa; khi đạt điều kiện mới bổ sung reference/override rồi phân tích lại.

Ví dụ sản phẩm cần đạt: tại site T3 0x1002c, baseline có cạnh tới 0x10080 và 0x100a0; extension chỉ ra thêm 0x10060, giải thích nó đến từ nhánh input `(1,0)` qua phép cộng, ghi kết quả được chấp nhận và cho xem CFG/decompiler trước/sau. Không dùng việc danh sách candidate dài hơn như bằng chứng chất lượng nếu chưa đối chiếu ground truth.

| Hạng mục | Phạm vi bản đầu |
|---|---|
| Miền phân tích | Tập bit-vector hữu hạn tối đa K; Unknown/TOP tách khỏi trạng thái chưa có dữ liệu. |
| Biểu thức thiết yếu | Hằng, COPY, CAST, MULTIEQUAL, cộng/trừ hằng, INT_AND cho JALR; các pointer op xuất hiện thực tế phải được hiểu hoặc từ chối rõ. |
| Kiểm soát chi phí | Memoization, số node/depth, phát hiện chu trình, K; từ chối khi không đủ dữ liệu. |
| Nơi lấy site | Raw BRANCHIND; ánh xạ High target, kể cả fallback CALLIND đã xác nhận cùng site. |
| Ghi kết quả | Kiểm tra địa chỉ, căn chỉnh, provenance; transaction, reference/override, cập nhật body và reanalysis có điểm dừng. |
| Chưa đưa vào bản đầu | CALLIND tổng quát, liên thủ tục, heap/alias phức tạp, runtime-writable table, self-modifying code, ngữ nghĩa CALLOTHER chưa biết. |
| Mở rộng có điều kiện | LOAD địa chỉ hữu hạn trong bộ nhớ tĩnh, signed relative offset, ràng buộc nhánh và bảo toàn tương quan. |

RISC-V JALR tính `(rs1 + sext(imm12)) & ~1`; RV32I thuần yêu cầu đích căn 4 byte. Xóa bit thấp nhất chưa đủ đảm bảo căn chỉnh RV32I. Phép tính phải giữ độ rộng 32 bit và wraparound đúng. [Đặc tả RV32I cố định phiên bản 20240411](https://docs.riscv.org/reference/isa/v20240411/unpriv/rv32.html).

### 7.2. Các điểm khó cần giải quyết thật

Hợp các tập độc lập có thể làm mất tương quan. Nếu hai đường có `(base,index)=(A,0)` và `(B,1)`, việc hợp riêng từng biến có thể tạo thêm `(A,1)` và `(B,0)`. Vì vậy “đã xử lý hết op trong slice” chỉ là kết quả bao phủ dưới mô hình, không mặc nhiên exact theo đường khả thi. Bản đầu nên công khai trạng thái này, lưu candidate để review và chỉ tự ghi trong lớp ca có điều kiện kiểm tra rõ.

CFG hiện tại thiếu cạnh có thể kéo theo thiếu predecessor trong SSA. Mỗi lần thêm target phải cập nhật phần thân hàm, decompile lại và kiểm tra hội tụ; đặt ngân sách vòng lặp để không tự mở rộng mã vô hạn. Một địa chỉ trong vùng executable cũng có thể là dữ liệu hoặc giữa một lệnh; không dùng executable flag làm bằng chứng duy nhất.

LOAD tĩnh cần xét address space, endianness, kích thước và sign extension; cờ read-only của file không tự chứng minh không có phép ghi runtime. Nếu không có giả định đủ rõ, evaluator phải từ chối thay vì đọc bytes hiện có rồi coi chúng là chân lý cho mọi lần chạy. [P-code operation reference](https://ghidra.re/ghidra_docs/languages/html/pcodedescription.html).

## 8. Tái sử dụng sản phẩm cũ: giữ, sửa và viết mới

| Thành phần | Giá trị kế thừa | Quyết định triển khai |
|---|---|---|
| ElfLoader, adapter, BinaryImage/Section/Symbol | Đọc ELF32, ánh xạ memory, làm baseline độc lập. | Giữ cho audit/harness; extension dùng loader Ghidra để tránh hai pipeline song song. |
| Decoder RV32I và InstructionIr | Xác định instruction/site, in assembly, kiểm tra raw operands. | Giữ phần cú pháp; không tin semantic đầy đủ. Xác nhận jump/call/return bằng bytes. |
| Semantic AST, State, substitution | Tham khảo contract và test ý tưởng. | Không bê sang P-code. Nếu sửa tool cũ phải kill unsupported write, bổ sung width/signedness và traversal. |
| IndirectBranchResolver | Baseline matcher tuyệt đối và các failure mode cụ thể. | Đóng băng trước sửa; không gọi là implementation SJA đầy đủ. |
| CodeDiscoveryEngine/CFG | Khung khám phá mã và quan sát edge. | Giữ baseline; cần state/target worklist có revisit và edge provenance nếu tiếp tục phát triển. |
| Sample/test/harness | Tài nguyên hồi quy và cách chạy tự động. | Sửa corpus CALL thành jump đúng scope, input độc lập, exact target sets; bổ sung merge/unknown/correlation. |
| Emitters JSON/CFG/text, CLI/UI | Demo và debug kết quả. | Giữ khi thuận tiện; không đầu tư UI mới trước khi đo được cải thiện. |
| Ghidra adapter, High P-code evaluator và writer | Cầu nối trực tiếp cho sản phẩm đề xuất. | Viết mới theo API Ghidra; tái sử dụng đặc tả và ca kiểm tra, không thay P-code bằng AST cũ. |

Không có cơ sở đưa phần trăm “tái sử dụng 60–80%” từ số class hoặc số dòng. Giá trị tiết kiệm lớn nhất là đã có môi trường hiểu binary, phản ví dụ và baseline; chi phí còn lại nằm ở semantics, tích hợp và benchmark đáng tin. Với mục tiêu Ghidra, ưu tiên adapter/evaluator trực tiếp, chỉ giữ tool cũ ở vai trò đối chứng.

## 9. Đánh giá tính khả thi và kế hoạch nghiệm thu

### 9.1. Có làm được không?

**Khả thi về kỹ thuật cho phạm vi hẹp.** Đã tạo được ELF đúng scope, chạy headless, lấy được High def-use ngay cả khi recovery fallback và tính được tập đích thiếu trên dữ liệu đó. Rủi ro chưa giải quyết là ghi kết quả/reanalysis, ổn định API theo phiên bản, xử lý IR biến đổi và độ phổ biến của lớp ca ngoài fixture.

**Khả thi cho đồ án cá nhân nếu giữ phạm vi.** Một kế hoạch 8–10 tuần dưới đây là ước lượng với giả định đã quen Java và dành khoảng 15–20 giờ/tuần; không phải cam kết tiến độ đã được đo. Nếu cần học Ghidra API từ đầu hoặc bổ sung LOAD/constraints, cần tăng thời gian hoặc giảm corpus. Không nên cùng lúc làm RV64/RV32C, alias liên thủ tục và giao diện mới.

| Mốc | Sản phẩm cần bàn giao | Tiêu chí qua mốc |
|---|---|---|
| 1 — khoảng 1 tuần | Pin bản Ghidra mục tiêu; replay corpus; kiểm tra thêm biến thể T3. | Control đúng; có witness thiếu đích trên bản mục tiêu; lưu đủ raw/High/refs/hash. |
| 2 — khoảng 2 tuần | Evaluator Java và adapter site/def-use. | Đúng tập đích của ca dương; từ chối unknown/K/cycle; không bỏ site fallback. |
| 3 — khoảng 1–2 tuần | Ghi reference/override và reanalysis trong Ghidra. | Chạy trước/sau trong project sạch; bổ sung đúng edge, body hợp lệ; không lặp vô hạn hay ghi tập thiếu. |
| 4 — khoảng 2–3 tuần | Corpus GCC/Clang nhiều mức tối ưu và biến thể assembly. | Ground truth gắn binary; xác nhận thực có indirect site; report coverage và nguyên nhân thất bại. |
| 5 — khoảng 1–2 tuần | Ablation, tổng hợp số liệu và báo cáo/demo. | Có lệnh chạy lại, phân biệt exact/overapprox/refused và giới hạn theo phiên bản. |

Nếu bản mục tiêu mới đã giải các ca nested đang có, chuyển trọng tâm sang đo độ bao phủ và các lớp còn bỏ sót thay vì giữ claim lỗi đã hết. Nếu compiler thực tế không sinh đủ mẫu hữu ích, định vị kết quả như bộ hồi quy/benchmark và đóng góp kỹ thuật; không lấy fixture viết tay làm bằng chứng tần suất thực tế. Chỉ mở LOAD hoặc constraint khi kết quả cho thấy đó là nút thắt.

### 9.2. Thiết kế đánh giá cần hoàn thiện

So sánh riêng: resolver cũ; Ghidra chưa có extension; Ghidra có extension. Chúng có phạm vi khác nhau nên báo coverage và nhóm ca hỗ trợ, không gộp ca ngoài phạm vi để tạo bảng xếp hạng thiếu công bằng. Số liệu SJA trong paper không phải baseline chạy cùng binary; lượt này chưa chạy artifact SJA 8,7 GB và chưa xác minh đường hỗ trợ RV32I của nó. [Artifact SJA của tác giả](https://doi.org/10.5281/zenodo.12670597).

Với ground truth G và tập trả về R: TP là phần giao, FP là đích thừa, FN là đích thiếu. Đo precision = TP/(TP+FP), recall = TP/(TP+FN), exact-match của từng site; mẫu số không xác định ghi N/A. Báo riêng ca từ chối và ca unknown. Cần thêm thời gian/chi phí theo site, tổng thời gian startup/decompile, K, số node và số vòng reanalysis; không gọi phép đếm node là benchmark hiệu năng.

Ablation nên tắt lần lượt hợp nhiều đường, phép tính sau merge, đọc LOAD và constraint nếu đã triển khai. Thêm ca tương quan, unsupported write, signed overflow, ngưỡng K và negative case. Với GCC/Clang, lưu version, cờ, linker/PIC, source và hash binary; kiểm tra lệnh thật vì compiler có thể loại indirect jump hoặc biến nó thành cấu trúc khác.

## 10. Đánh giá quy trình làm việc và cách cải thiện

Quy trình đã có ba nhánh độc lập: audit sản phẩm cũ; source/runtime Ghidra; prior art. Agent chính tổng hợp và dựng prototype. Một lượt kiểm tra độc lập đọc bytes ELF để xác nhận ground truth, tránh dùng danh sách expected của chính generator làm bằng chứng duy nhất. Cách chia này có ích vì mỗi nhánh cung cấp một loại bằng chứng khác nhau.

Những bước tạo giá trị nhất là lần caller thay vì chỉ đọc hàm `join`; chạy phản ví dụ qua engine; kiểm tra raw machine word của sample; tách warning khỏi reference thật; và chạy evaluator trên P-code đã export thay vì PHI tự dựng. Chúng trực tiếp thay đổi kết luận, không chỉ thêm tài liệu.

Tuy vậy, quy trình chưa tối ưu hoàn toàn. Lượt đầu đã in quá nhiều văn bản từ nhiều tài liệu và liệt kê cả class build vào context; một lần in metadata commit một dòng cũng tạo output thừa. Cách tốt hơn là trích một lần, lập claim ledger sớm, đọc các đoạn liên quan và chỉ đưa verdict/evidence/limitation vào handoff. Đợt đầu dùng Ghidra cài sẵn trước khi đối chiếu release mới; bước khám phá version nên làm ngay đầu để giảm chạy lại. Đã khắc phục bằng lượt replay 12.1.4 riêng. Launcher bổ sung ban đầu chọn nhầm compiler spec, đã sửa theo language definition trước khi lấy kết quả. Các công cụ sẵn có được ưu tiên để tránh tải compiler hoặc artifact VM lớn khi chưa cần.

Agent đã dùng công cụ cộng tác tích hợp; không cần chạy thêm cả CLI Antigravity và Codex cho cùng phần việc. Chưa có số đo token/chi phí thống nhất giữa các agent, nên không thể tuyên bố đây là quy trình ít token nhất. Bài học áp dụng lần sau là giao context gọn, giới hạn đầu ra, tránh agent lặp khảo sát và chỉ mở một vòng phản biện vào những giả định có thể làm sai quyết định đề tài.

File `skill.md` đi kèm chuyển các bài học này thành quy trình tái sử dụng: bảng nhận định, bằng chứng theo phiên bản, caller audit, thí nghiệm có control, ground truth từ binary, giới hạn novelty, tổng hợp feasibility và kiểm tra DOCX. Skill không yêu cầu tin kết luận lần này; nó hướng dẫn cách tái kiểm chứng trên đề tài/phiên bản khác.

## 11. Tài liệu và đường dẫn bằng chứng

### 11.1. Nguồn sơ cấp đã đối chiếu

- [Ghidra commit 918d44...](https://github.com/NationalSecurityAgency/ghidra/commit/918d44ebc2962a53d23eeee52b8f44c7816e7815): metadata snapshot D2. Metadata lưu tại `analysis/ghidra/source/commit.json`.
- [Ghidra jumptable.cc theo snapshot](https://github.com/NationalSecurityAgency/ghidra/blob/918d44ebc2962a53d23eeee52b8f44c7816e7815/Ghidra/Features/Decompiler/src/decompile/cpp/jumptable.cc): JumpBasic/JumpBasic2 và mô phỏng target.
- [Ghidra funcdata_block.cc theo snapshot](https://github.com/NationalSecurityAgency/ghidra/blob/918d44ebc2962a53d23eeee52b8f44c7816e7815/Ghidra/Features/Decompiler/src/decompile/cpp/funcdata_block.cc): partial-function/recovery và failure modes.
- [Ghidra Additional P-code Operations](https://ghidra.re/ghidra_docs/languages/html/additionalpcode.html), [P-code reference](https://ghidra.re/ghidra_docs/languages/html/pcodedescription.html): ngữ nghĩa MULTIEQUAL/CAST/PTRSUB và phép điều khiển.
- [RISC-V RV32I, phiên bản 20240411](https://docs.riscv.org/reference/isa/v20240411/unpriv/rv32.html): JALR, immediate và căn chỉnh.
- [Nguyen, Priyadarshan, Sekar — SJA, ISSTA 2024](https://2024.issta.org/details/issta-2024-papers/44/Scalable-Sound-and-Accurate-Jump-Table-Analysis); DOI 10.1145/3650212.3680301; [bản tác giả](https://www.seclab.cs.sunysb.edu/seclab/pubs/issta24.pdf), [artifact v1](https://doi.org/10.5281/zenodo.12670597).
- [Cifuentes, Van Emmerik — Recovery of jump table case statements from binary code](https://doi.org/10.1016/S0167-6423(01)00014-4), Science of Computer Programming 40(2–3), 171–188, 2001.
- [NEAT — SAS 2026](https://conf.researchr.org/details/splash-issta-2026/sas-2026-papers/18/NEAT-A-Benchmark-for-Indirect-Control-Flow-Recovery), [SUNBench25 chính chủ](https://github.com/Program-Understanding/SUNBench25): metadata và cấu trúc benchmark; chưa pin commit repo để tái dùng dài hạn.
- [Eva 22.0 manual, CEA LIST, 2020](https://www.frama-c.com/download/eva-manual-22.0-Titanium.pdf), mục 6.6.1: prior art miền tập hữu hạn có ngưỡng.

### 11.2. Hồ sơ kiểm chứng trong thư mục làm việc

| Tệp/thư mục | Nội dung và cách dùng |
|---|---|
| analysis/evidence/legacy_verification.md | Audit chi tiết với source file/dòng, giới hạn và bảng kế thừa. |
| analysis/evidence/ghidra_verification.md; baseline_results.json | Phiên bản, digest, kết quả hai release, phán quyết source/runtime và issue. |
| analysis/legacy/Run-Audit.ps1 | Biên dịch mới/chạy JUnit và probe; chỉ đọc repo cũ, ghi output trong workspace. |
| analysis/legacy/probe.log, samples.log, tests.log | Kết quả phản ví dụ, raw sample và 110 test. |
| analysis/legacy/source_sha256.csv | Hash source/test/resource đã dùng cho audit. |
| analysis/ghidra/build_microbench.py; bench/manifest.json | Generator, site, ELF và hash của các fixture. |
| analysis/ghidra/scripts/DumpRecovery.java | Xuất listing/raw/High/refs và target def-use; không ghi override. Bản hiện tại phục vụ mỗi fixture một site. |
| analysis/ghidra/Run-Baseline.ps1 | Chạy baseline với GhidraRoot/Label riêng; lưu version, arguments và log. |
| analysis/ghidra/bench/*.dump.txt, *.target.json | Output 12.0.4 dùng cho kết quả mục 5. |
| analysis/ghidra/baseline-12.1.4/ | Version, lệnh, log và raw/High/refs/graphs cho lượt 12.1.4. |
| analysis/scripts/verify_microbench.py | Verifier độc lập từ bytes; kết quả ở microbench_verification.json. |
| analysis/scripts/evaluate_target_sets.py | Prototype finite-set; kết quả ở evaluator_results.json. |
| analysis/evidence/evaluator_results_12.1.4.json | Kết quả evaluator trên đồ thị thật của bản phát hành mới hơn. |
| analysis/evidence/prior_art_verification.md | Phán quyết và phạm vi kiểm chứng các nguồn học thuật. |
| analysis/evidence/microbench_review.md | Review độc lập về ground truth, metric, raw/High và giới hạn fixture. |

Các lệnh nhanh: `python analysis/scripts/verify_microbench.py`; `python analysis/scripts/evaluate_target_sets.py`; `powershell -ExecutionPolicy Bypass -File analysis/legacy/Run-Audit.ps1`. Replay Ghidra bằng `Run-Baseline.ps1` với đường dẫn bản cài phù hợp. Các script phục vụ bằng chứng có phạm vi rõ; chưa phải bộ benchmark/compiler harness hay extension hoàn chỉnh.
