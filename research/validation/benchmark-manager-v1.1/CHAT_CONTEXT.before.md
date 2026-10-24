# Bối cảnh làm việc của cuộc trao đổi

> Cập nhật ngày 18/10/2026. Tài liệu này dùng để bàn giao bối cảnh cho người hoặc agent tiếp tục làm việc trong workspace `Project_3`. Đây không phải báo cáo khoa học và không thay thế bằng chứng gốc trong `analysis/evidence/`, kết quả có phiên bản trong `results/` hoặc hướng dẫn chạy tại `docs/REPRODUCING_TESTS.md`.

## 1. Mục tiêu chung

Workspace này phục vụ đồ án về **phục hồi đích nhảy gián tiếp cục bộ trên RV32I trong Ghidra**, tập trung vào các lệnh được Ghidra biểu diễn là `BRANCHIND` và khả năng dùng phân tích tập giá trị để tìm tập đích hữu hạn.

Câu hỏi nghiên cứu đang theo đuổi là:

1. Ghidra hiện đã có những cơ chế phân tích giá trị và phục hồi jump table nào?
2. Trong trường hợp nào pipeline hiện tại của Ghidra bỏ sót đích nhảy gián tiếp?
3. Có thể tái sử dụng cơ chế VSA/P-code sẵn có của Ghidra hay cần bổ sung một phép phân tích tập hữu hạn cục bộ?
4. Phần bổ sung có tạo ra giá trị đo được, có triển khai được trong phạm vi đồ án và có tái sử dụng được sản phẩm cũ hay không?

Phạm vi hiện tại là RV32I, phân tích nội hàm thủ tục quanh `BRANCHIND`, trên các trường hợp được kiểm soát. Chưa có cơ sở để tuyên bố đây là lời giải tổng quát cho call gián tiếp, return, heap, bộ nhớ thay đổi, phân tích liên thủ tục hoặc toàn bộ chương trình RISC-V.

## 2. Yêu cầu ban đầu của người dùng

Cuộc trao đổi bắt đầu từ yêu cầu đọc các báo cáo DOCX cũ, kiểm tra các giả thuyết trong đó, rồi viết lại báo cáo về:

- đề tài thực sự làm gì;
- đề tài có tồn tại và có giá trị hay không;
- phạm vi có đủ khả thi cho đồ án hay không;
- phần nào của sản phẩm RISC-V cũ có thể tái sử dụng;
- quy trình nghiên cứu trước đó còn điểm nào chưa tối ưu.

Người dùng cho phép dùng thêm agent/CLI đã cài sẵn để giảm chi phí token nhưng vẫn phải giữ chất lượng. Với phần báo cáo LaTeX, người dùng yêu cầu Gemini chịu trách nhiệm về văn phong và chỉnh sửa project; Codex giữ vai trò chỉ đạo, kiểm tra nội dung, kiểm chứng kỹ thuật và nghiệm thu.

Sau đó người dùng yêu cầu:

1. sao chép project mẫu trong `docs/template/` sang `docs/DoAn_Report/`;
2. hoàn thiện Chương 1 dựa trên nội dung đã khảo sát;
3. kiểm tra đoạn văn người dùng bổ sung ở cuối Chương 1 để bảo đảm biên dịch đúng;
4. tổ chức lại toàn bộ các phép thử thành một benchmark có thể tái lập;
5. chuẩn bị đường tích hợp với **NEAT/SUNBench25**;
6. viết tài liệu để người khác hiểu workspace và chạy lại được kết quả mà không cần biết lịch sử cuộc chat.

Người dùng đã xác nhận framework benchmark được nhắc đến là **NEAT/SUNBench25**.

## 3. Quy tắc nghiên cứu phải giữ

Mọi khẳng định kỹ thuật cần được gắn với một trong bốn mức sau:

- **Sự thật từ mã nguồn:** đọc trực tiếp từ source đã kiểm tra.
- **Sự thật thực nghiệm:** quan sát được từ một lần chạy có thể tái lập.
- **Suy luận:** kết luận hợp lý từ bằng chứng gián tiếp.
- **Giả thuyết:** cần thêm thí nghiệm hoặc dữ liệu để xác nhận.

Không được viết suy luận hoặc giả thuyết như một sự thật đã chứng minh. Các câu sau đặc biệt không được đưa vào báo cáo nếu không có bằng chứng mới:

- “Ghidra không có VSA.”
- “Ghidra không xử lý được `MULTIEQUAL`.”
- “Pipeline jump table không thực hiện suy luận giá trị hoặc khoảng.”
- “`T3_nested` là mẫu phổ biến của GCC/Clang.”
- “Tập hữu hạn chính xác luôn tốt hơn `CircleRange`.”
- “VSA có thể sửa ngữ nghĩa ISA/SLEIGH sai.”

Không thay ground truth để làm benchmark vượt qua. Nếu thay binary thì phải coi đó là phiên bản testcase mới, tính lại hash và kiểm chứng lại ground truth.

## 4. Kết luận kỹ thuật hiện có

### 4.1. Những điều đã được xác nhận

- Ghidra đã có hạ tầng VSA tổng quát, trong đó có các thành phần như `ValueSetSolver` và `CircleRange`.
- Việc phục hồi jump table của Ghidra chủ yếu đi qua các cơ chế chuyên biệt như `JumpBasic`, `JumpBasic2`, `PathMeld`, guard và emulation.
- Do đó hướng nghiên cứu hợp lý không phải “xây VSA đầu tiên cho Ghidra”, mà là khảo sát khả năng tái sử dụng/mở rộng phân tích giá trị để bổ sung các trường hợp pipeline jump table hiện tại bỏ sót.
- Bộ fixture RV32I hiện tại có sáu ELF32 little-endian được dựng xác định bằng bytes, không phụ thuộc GCC hay assembler.
- Với `T3_nested`, cả Ghidra 12.0.4 và 12.1.4 đều phục hồi hai trong ba đích tại site `0x1002c`: `0x10080` và `0x100a0`.
- Ground truth của `T3_nested` là `0x10060`, `0x10080`, `0x100a0`. Một witness độc lập từ bytes ELF với đầu vào `(a0, a1) = (1, 0)` đi đến đích bị thiếu `0x10060`.
- Prototype tập hữu hạn chạy trên đồ thị def-use High P-code phục hồi đủ ba đích của `T3_nested` dưới mô hình và giới hạn hiện tại.
- Các kết quả trên đã được lặp lại bằng Ghidra 12.0.4 và 12.1.4; chế độ replay cũng đối chiếu được với raw export đã khóa hash.

### 4.2. Những điều chưa được chứng minh

- Prototype hiện chưa phải extension Ghidra hoàn chỉnh.
- Chưa có phần ghi reference hoặc override ngược vào Ghidra.
- Chưa đánh giá trên corpus chương trình được biên dịch bằng nhiều phiên bản GCC/Clang.
- Chưa đo độ bao phủ, false positive và thời gian chạy ở quy mô corpus thực tế.
- Chưa chứng minh `T3_nested` là mẫu thường gặp trong chương trình do compiler sinh ra.
- Chưa chạy bộ RV32I này xuyên suốt bằng container/tool adapter chính thức của SUNBench25; mới xác nhận định dạng CFR và kiểm tra bằng validator upstream.
- Các fixture tổng hợp chứng minh sự tồn tại của một khoảng trống cụ thể, nhưng chưa đủ để chứng minh giá trị thực tế ở quy mô lớn.

Đề tài vì vậy **có cơ sở kỹ thuật và có một kết quả khả thi ban đầu**, nhưng giá trị rộng hơn vẫn phải được đánh giá bằng extension tích hợp và corpus compiler thực tế.

## 5. Bộ testcase và kết quả chuẩn

| Testcase | Ý nghĩa | Ground truth | Baseline Ghidra | Prototype hữu hạn |
|---|---|---:|---:|---:|
| `T0_table` | Bảng địa chỉ tuyệt đối có chặn | 3 đích | 3/3 | Từ chối do root export là `INPUT` |
| `T1_phi2` | Hợp hai giá trị | 2 đích | 2/2 | 2/2 |
| `T2_phi3` | Hợp phẳng ba giá trị | 3 đích | 3/3 | 3/3 |
| `T3_nested` | Hợp lồng nhau và cộng 4 | 3 đích | 2/3 | 3/3 |
| `T4_phi3_affine` | Offset hữu hạn cộng code base | 3 đích | 3/3 | 3/3 |
| `T7_unknown` | Giá trị đích không bị chặn | `UNKNOWN` | Không chấm điểm | Từ chối |

`T7_unknown` không được xem như ground truth rỗng. Nó dùng để kiểm tra hệ thống có từ chối đúng khi không thể chứng minh tập hữu hạn hay không.

Không có binary `T5` và `T6`. Các ID này được giữ trống vì lịch sử nghiên cứu; không được tự tạo ELF mới chỉ để lấp số thứ tự. Kiểm tra giới hạn `K`, budget và cycle hiện là kiểm tra ở mức đồ thị.

Thiết lập mặc định của evaluator là `K = 8`, `budget = 200`, `max_depth = 100`. Đây là ngưỡng thử nghiệm, chưa phải tham số tối ưu đã được chứng minh.

## 6. Trạng thái báo cáo

Project LaTeX hiện nằm tại `docs/DoAn_Report/`; template gốc ở `docs/template/` được giữ nguyên.

Chương 1 đã được viết cho đề tài hiện tại. Người dùng đã bổ sung một đoạn nhỏ gần cuối chương nói về đánh đổi của tập hữu hạn, ngưỡng `K = 8` tạm thời và quan hệ với SJA. Đoạn này đã được kiểm tra và biên dịch như một đoạn văn bình thường; không cần thêm sửa đổi ở thời điểm nghiệm thu.

Trạng thái lúc kiểm tra gần nhất:

- project đầy đủ biên dịch thành công bằng `latexmk`;
- Chương 1 có nội dung thực của đề tài;
- các chương 2–6 và một số phần đầu vẫn còn nội dung mẫu hoặc placeholder;
- thông tin hành chính chính thức của sinh viên, giảng viên, khoa và mốc thời gian vẫn cần người dùng cung cấp/xác nhận;
- có một số cảnh báo trình bày về font, header và bibliography nhưng không có lỗi tham chiếu làm hỏng bản PDF.

Khi tiếp tục sửa nội dung báo cáo, cần giữ quy ước đã thống nhất: Gemini phụ trách bản thảo văn chương và thao tác sửa LaTeX; Codex kiểm tra tính đúng của khẳng định, nguồn, số liệu và kết quả biên dịch. Không tự nâng mức khẳng định chỉ để câu văn nghe mạnh hơn.

## 7. Cấu trúc workspace hiện tại

Workspace được chia theo bốn miền sở hữu:

```text
project/      = phần triển khai đóng góp của đồ án
benchmark/    = hạ tầng đánh giá phần triển khai
research/     = bằng chứng, phân tích, báo cáo và tài liệu nghiên cứu
workspace/    = công cụ máy, dependency ngoài, bảo trì và dữ liệu lịch sử
```

Trong cấu trúc vật lý hiện tại, các miền này được thể hiện như sau:

| Đường dẫn | Vai trò |
|---|---|
| `src/riscv_recovery/` | Lõi evaluator tập hữu hạn thử nghiệm của đồ án. |
| `benchmarks/` | Fixture, generator, oracle độc lập và harness benchmark. |
| `scripts/benchmark.py` | CLI chung cho doctor, verify, replay, run và export CFR. |
| `tools/ghidra/` | Adapter/GhidraScript xuất dữ liệu phân tích. |
| `tools/legacy/` | Audit và probe cho sản phẩm RISC-V cũ. |
| `tests/` | Regression test của benchmark contract. |
| `analysis/evidence/` | Bằng chứng nghiên cứu đã dùng trong báo cáo. |
| `results/reference/` | Raw export Ghidra 12.0.4 và 12.1.4 đã khóa hash. |
| `results/validation/` | Biên bản nghiệm thu tái tổ chức và kiểm tra CFR. |
| `runs/` | Đầu ra riêng của từng lần chạy, có thể sinh lại. |
| `docs/inputs/` | Tài liệu đầu vào cũ; nội dung gốc được giữ. |
| `docs/DoAn_Report/` | Project LaTeX đang soạn. |
| `docs/template/` | Template LaTeX gốc, không sửa. |
| `integrations/neat/` | Tài liệu và metadata tích hợp NEAT/SUNBench25. |
| `archive/` | Snapshot lịch sử, log, cache và script cũ. |
| `.local/` | Ghidra tải về, release ZIP và tài liệu upstream cục bộ; không phải source của đồ án. |
| `maintenance/` | Script migration một lần và kiểm tra bảo toàn dữ liệu. |
| `output/` | Báo cáo và gói bàn giao đã xuất. |

Nguyên tắc phụ thuộc cần giữ:

```text
benchmark -> project
benchmark -> external tools
research  -> exported benchmark results
project   -> required external APIs/libraries
```

Không để `project` phụ thuộc vào benchmark hay tài liệu báo cáo. Nếu xóa toàn bộ `benchmark/`, phần triển khai của đồ án vẫn phải là một artifact phần mềm có ý nghĩa.

## 8. Cách tái lập kết quả

Yêu cầu tối thiểu cho replay là Python 3.11 trở lên. Chạy từ thư mục gốc workspace:

```powershell
python scripts/benchmark.py doctor
python scripts/benchmark.py replay --version 12.1.4 --expect-reference
```

Replay dựng lại fixture, kiểm tra bytes và ground truth, nạp raw export Ghidra đã lưu, chạy evaluator và xuất CFR. Replay không chạy Ghidra từ đầu.

Để chạy mới bằng Ghidra 12.1.4 đã tải trong workspace:

```powershell
python scripts/benchmark.py run --ghidra-home .local/tools/ghidra_12.1.4_PUBLIC --expect-reference
```

Kiểm tra regression của harness:

```powershell
python -m unittest discover -s tests -v
```

Kiểm tra và xuất CFR:

```powershell
python scripts/benchmark.py export-cfr
```

Mỗi lần chạy phải tạo một thư mục mới dưới `runs/`. Không dùng chung một `result.json` toàn cục và không ghi đè output cũ. Mỗi run lưu lệnh, phiên bản công cụ, hash source/fixture, log, kết quả và trạng thái `PASS` hoặc `FAIL`.

Kết quả nghiệm thu gần nhất:

- 10/10 test của harness vượt qua;
- 110/110 JUnit của sản phẩm cũ vượt qua cùng các probe đã định nghĩa;
- fresh run thành công trên Ghidra 12.0.4 và 12.1.4;
- replay thành công trên cả hai bộ reference;
- năm CFR có ground truth hữu hạn vượt qua validator chính thức của upstream;
- gói ZIP đã được giải nén sang một đường dẫn khác rồi chạy replay và test thành công;
- project LaTeX biên dịch thành công.

Gói bàn giao có thể dùng ngay nằm tại `output/rv32i-benchmark-reproducibility.zip`.

## 9. Tích hợp NEAT/SUNBench25

Upstream được đối chiếu tại commit:

```text
f169137e24c8c76595c59458e4ddcff985c2767a
```

Những điểm phải nhớ khi tích hợp:

- Dataset gốc của SUNBench25 gồm binary x86-64 ELF/PE. Suite RV32I là phần bổ sung, không phải bản “recompile” của dataset cũ mà vẫn giữ nguyên ground truth.
- CFR dùng **file offset**, không dùng virtual address.
- Chuyển đổi địa chỉ theo segment `PT_LOAD`: `p_offset + (VA - p_vaddr)`.
- Chỉ năm testcase có ground truth hữu hạn được xuất CFR; `T7_unknown` bị loại khỏi chấm điểm set.
- `cfr.py` kiểm tra hash binary, ánh xạ offset, vùng executable/file-backed, câu hỏi và ground truth.
- Validator upstream chủ yếu kiểm tra schema và file chương trình; nó không tự chứng minh ground truth. Ground truth vẫn phải qua oracle độc lập của suite.
- Dockerfile upstream được kiểm tra dùng Ghidra 11.2. Đây không phải cùng phiên bản với baseline 12.0.4/12.1.4 của nghiên cứu.

Việc chạy toàn bộ container chính thức của SUNBench25 vẫn là công việc còn lại. Hướng dẫn hiện hành nằm tại `integrations/neat/README.md`.

## 10. Tái sử dụng sản phẩm cũ

Sản phẩm cũ nằm ngoài workspace tại `D:/BT/RISC-V-disassembler` và được audit bằng `tools/legacy/Run-Audit.ps1`.

Những phần có thể tái sử dụng có điều kiện gồm parser/decoder, mô hình lệnh, fixture hoặc probe kiểm tra ngữ nghĩa và một phần khung giao diện/CLI nếu còn phù hợp. Tuy nhiên, test cũ vượt qua không chứng minh sản phẩm đã phục hồi đúng indirect jump. Audit đã quan sát một số sample cũ phân loại `jalr` với `rd = ra` là `CALL`, không phải `BRANCHIND`; resolver cũ cũng có hành vi lấy predecessor đầu tiên trong trường hợp join. Các điểm này phải được coi là giới hạn cần sửa hoặc tách riêng, không phải hành vi chuẩn để benchmark thích nghi theo.

Script audit hiện:

- nhận `-LegacyRoot` thay vì hard-code đường dẫn;
- biên dịch lại từ source với Java 21;
- lưu hash, Git head/status/diff và provenance;
- tạo output mới dưới `runs/`;
- báo lỗi nếu không phát hiện test hoặc nếu có test không thành công.

## 11. Các file quan trọng để tiếp tục

- `README.md`: điểm bắt đầu và quickstart.
- `AGENTS.md`: quy tắc kiến trúc, tính đúng nghiên cứu và cách thay đổi repository.
- `docs/WORKSPACE.md`: giải thích chi tiết từng thư mục và lịch sử migration.
- `docs/REPRODUCING_TESTS.md`: hướng dẫn chạy, đọc kết quả, xử lý lỗi và thêm testcase.
- `integrations/neat/README.md`: tích hợp với NEAT/SUNBench25.
- `benchmarks/rv32i-edgecases/README.md`: mô tả sáu testcase.
- `analysis/evidence/README.md`: bằng chứng đã dùng trong báo cáo.
- `results/validation/reorganization.json`: kết quả nghiệm thu có cấu trúc.
- `docs/DoAn_Report/Chuong/1_Gioi_thieu.tex`: Chương 1 hiện tại.
- `TASK_REORGANIZE_BENCHMARK_V1_1.md`: đặc tả chi tiết của lần tái tổ chức benchmark.
- `project_tree.txt`: ảnh chụp cây thư mục để tra cứu; cần tạo lại nếu cấu trúc thay đổi đáng kể.

File `skill.md` từng được nhắc đến trong lịch sử trao đổi nhưng hiện không có ở root workspace. Không nên giả định nội dung của file đó còn là chỉ dẫn hiện hành; dùng `AGENTS.md` và các README hiện tại làm nguồn quy tắc.

## 12. Cách làm việc đã thống nhất

- Đọc nội dung và caller/import trước khi di chuyển file.
- Ưu tiên thay đổi nhỏ, có lý do và giữ tương thích nếu chi phí thấp.
- Không trộn refactor repository với thay đổi thuật toán hoặc ground truth.
- Giữ phần triển khai, benchmark, nghiên cứu và dependency ngoài thành các miền riêng.
- Mọi benchmark quan trọng phải lưu đủ provenance và failure reason có cấu trúc.
- Không che lỗi bằng tập đích rỗng hoặc thông báo thành công chung chung.
- Chạy kiểm tra nhỏ nhất trước, sau đó mới đến integration/fresh Ghidra khi cần.
- Nếu công cụ không có thì ghi rõ phần nào chưa được xác minh; không giả lập kết quả.
- Không xóa evidence lịch sử chỉ vì layout cũ; archive hoặc migration có kiểm chứng hash.
- Khi viết báo cáo, chỉ trích dẫn kết quả từ run/reference có thể truy nguyên.

## 13. Công việc hợp lý tiếp theo

Các bước tiếp theo chưa được hoàn thành và nên được tách thành nhiệm vụ độc lập:

1. Thiết kế extension/plugin Ghidra tối thiểu để gọi phân tích tập hữu hạn tại `BRANCHIND` và ghi kết quả theo cơ chế có thể kiểm tra.
2. Quyết định ranh giới tái sử dụng `ValueSetSolver`/`CircleRange` so với evaluator tập hữu hạn riêng bằng prototype tích hợp, không chỉ bằng phân tích source.
3. Dựng corpus GCC/Clang có manifest rõ ràng, nhiều mức tối ưu và ground truth có thể kiểm chứng.
4. Chạy đánh giá độ chính xác, từ chối, false positive, thời gian và giới hạn `K` trên corpus đó.
5. Chạy adapter chính thức trong môi trường SUNBench25 và ghi riêng ảnh hưởng của Ghidra 11.2 so với 12.x.
6. Hoàn thiện các chương 2–6 của báo cáo từ evidence thực nghiệm mới; không điền trước kết luận chưa có số liệu.
7. Xác nhận thông tin hành chính và yêu cầu hình thức của trường trước khi đóng bản báo cáo cuối.

Khi bắt đầu một nhiệm vụ mới, trước hết hãy đọc `AGENTS.md`, sau đó đọc đúng README gần miền sở hữu cần sửa. Nếu kết quả mới mâu thuẫn tài liệu này, ưu tiên bằng chứng mới có thể tái lập và cập nhật cả tài liệu lẫn provenance liên quan.
