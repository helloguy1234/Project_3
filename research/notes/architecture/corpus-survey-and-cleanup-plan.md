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
