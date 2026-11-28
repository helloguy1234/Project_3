# Giải pháp Kỹ thuật 4 Bức tường cho Hướng đi A (`T-20261128-01`)

> [!NOTE]
> **Mã tác vụ:** `T-20261128-01` (Cột mốc M4)  
> **Mục tiêu:** Tài liệu kỹ thuật tổng hợp giải pháp chi tiết cho 4 bức tường kiểm thử của Hướng đi A trên bộ dữ liệu `full-v1`, làm cơ sở trực tiếp để biên soạn đặc tả M1.

---

## 1. Thuật ngữ cốt lõi (Terminology Glossary)

| Thuật ngữ tiếng Anh | Thuật ngữ tiếng Việt / Giải thích ý nghĩa | Vai trò trong hệ thống |
| :--- | :--- | :--- |
| **Dataflow Direction (Đọc / Ghi)** | **Chiều ĐỌC (Backward Dataflow) và Chiều GHI (Forward Dataflow):** Hướng phân tích dòng dữ liệu từ điểm rẽ nhánh ngược về ô nhớ đích (Đọc) và từ kết quả giải ngược cập nhật lại cấu trúc chương trình (Ghi). | Phân định rõ chức năng giữa bộ giải thuật toán (Đọc) và bộ công cụ can thiệp hệ thống Ghidra (Ghi). |
| **Unified Def-Use Graph** | **Adapter chuẩn hóa (Đồ thị Định nghĩa - Sử dụng Thống nhất):** Lớp trừu tượng hóa trung gian bọc lấy các cấu trúc P-code khác nhau. | Giúp bộ giải 3 chặng chỉ cần xử lý một định dạng đồ thị duy nhất dù đầu vào là High P-code hay Raw P-code. |
| **Demand-driven disassembly** | **Giải mã theo nhu cầu:** Phương pháp chỉ thực hiện phân rã mã lệnh (disassemble) tại các vùng địa chỉ thực sự cần thiết do bộ giải đề xuất. | Giúp tiết kiệm tài nguyên tính toán và vượt qua các vùng dữ liệu nhiễu trong file nhị phân bị lược bỏ biểu tượng. |
| **Linear sweep** | **Quét giải mã tuyến tính:** Phương pháp quét tuần tự qua các phân đoạn thực thi để tìm kiếm và giải mã các lệnh chưa được lập chỉ mục. | Bổ trợ cho giải mã theo nhu cầu để đảm bảo không bỏ sót mã lệnh hợp lệ. |
| **False Positive (FP)** | **Dương tính giả:** Lỗi suy diễn trong đó công cụ nhận diện sai một vùng dữ liệu thuần túy thành mã lệnh hoặc bảng nhảy hợp lệ. | Cần phải được triệt tiêu hoàn toàn bằng các tầng kiểm tra biên bảng nghiêm ngặt. |

---

## 2. Bảng tiến độ chốt 4 bức tường (Four Walls Status Summary)

| Bức tường kiểm thử | Nội dung chính | Trạng thái hiện tại |
| :--- | :--- | :--- |
| **Bức tường 1** | Khắc phục đứt gãy trước High P-code (`168/204` ca Lớp `0+1`). | **ĐÃ CHỐT** |
| **Bức tường 2** | Cắt Chặng 1 tại `LOAD(.rodata)` trên đồ thị chuẩn hóa. | **Chờ phân tích** |
| **Bức tường 3** | Mở rộng cỡ bảng `K_table = 128` và hỗ trợ phần tử nạp `1/2/4` byte. | **Chờ phân tích** |
| **Bức tường 4** | Khoanh biên `.rodata` qua Table Boundary Oracle để triệt tiêu cạnh giả. | **Chờ phân tích** |

---

## 3. Bức tường 1: Khắc phục đứt gãy tiền đề High P-code (`168/204` ca)

### Nguyên nhân gốc (Root Cause Analysis)
Khảo sát thực tế trên `sites.jsonl` cho thấy `168/204` trường hợp Lớp `0+1` thất bại do thiếu biểu diễn cao cấp `HighFunction`:
1. **100 trường hợp** hoàn toàn chưa được phân rã mã lệnh (`UNDISASSEMBLED`).
2. **68 trường hợp** thiếu `HighFunction`, trong đó có `62` trường hợp không thuộc cấu trúc hàm hợp lệ (gồm `44` trường hợp có chứa mốc `PARTIAL_PDB` và `18` trường hợp máy dịch ngược gặp lỗi `DECOMPILER_FAILED`), cùng với `6` trường hợp nằm trong hàm nhưng bị bộ dịch ngược cắt nhánh cụt.
3. **36 trường hợp** đã vào được tới `HighFunction` nhưng bị từ chối do lệnh gọi gián tiếp (`CALLIND`) hoặc rẽ nhánh phức tạp (`BRANCHIND` chứa `folded_partial_slice`).

### Giải pháp kỹ thuật 3 bước: Chiều ĐỌC — Lõi giải — Chiều GHI
1. **Thông Cửa 1 (Chiều ĐỌC & Khảo sát ban đầu):** Chỉ quét phân đoạn `.text` thực thi (`block.isExecute() && block.isInitialized()`), bỏ qua các vùng đệm giá trị `0x0000`, thực hiện giải mã theo nhu cầu từ các đích mới được cứu kết hợp quét tuyến tính bổ trợ (`DisassembleCommand`). Cơ chế này giúp thu thập đầy đủ `raw_graph` cho toàn bộ `204/204` điểm.
2. **Thông Cửa 2 & 3 (Adapter chuẩn hóa):** Tách biệt tầng **Adapter** thành hai module độc lập (`HighPcodeGraphAdapter` sử dụng `extractBfsGraph` và `RawPcodeGraphAdapter` sử dụng `extractRawBackwardGraph` được định nghĩa trong `benchmark/ghidra_scripts/CorpusSurveyScan.java`). Cả hai module này đều quy đổi dữ liệu về chung một định dạng `Unified Def-Use Graph` (`id`, `opcode`, `inputs`, `constant`, `size`, `storage` kèm theo `local_guard`), giúp bộ giải lõi 3 chặng chỉ phải triển khai một lần duy nhất.
3. **Khép Cửa 2 (Chiều GHI can thiệp hệ thống):** Sau khi bộ giải 3 chặng trả về tập đích `{t_1..t_n}`, hệ thống tiến hành gọi `DisassembleCommand` cho các đích mới, tạo mới cấu trúc hàm bằng `CreateFunctionCmd` (cho các điểm mồ côi) hoặc hiệu chỉnh thân hàm (`fixupFunctionBody`), ghi đè bảng nhảy qua `JumpTable.writeOverride`, và tiến hành dịch ngược lượt thứ hai (`DecompileCmd`).

### Hệ thống kiểm soát Dương tính giả (False Positive) không cần mã nguồn
Để đảm bảo an toàn tuyệt đối, hệ thống áp dụng 4 lớp kiểm soát tuần tự:
1. Chỉ quét phân đoạn `.text` thực thi hợp lệ.
2. Loại bỏ hoàn toàn các chuỗi byte đệm `0x0000`.
3. Kiểm định cú pháp tập lệnh kiến trúc RISC-V (RV32I).
4. Áp dụng nguyên tắc kiểm soát: *"Cửa 1 chỉ đề xuất ứng viên, các Bức tường 2 đến 4 mới có quyền phê duyệt và ghi vào cơ sở dữ liệu `ProgramDB`"*.

**Bằng chứng thực nghiệm trên `full-v1`:** Thống kê thực tế ghi nhận `2,351/2,351` (`100%`) ứng viên từ vòng lọc sơ cấp `Pass 1B` đều ánh xạ chính xác vào các hàm thực tế trong thông tin gỡ rối DWARF, ghi nhận `0` trường hợp rác (`[Experiment fact]`). Chi tiết về phương pháp đo đạc bóc tách và các chỉ số lan truyền sai số được tham chiếu trực tiếp tại [direction-a-ablation-study-design.md](direction-a-ablation-study-design.md).

---

## 4. Bức tường 2: Cắt Chặng 1 tại `LOAD(.rodata)`

> [!IMPORTANT]
> Phần nội dung này sẽ được cập nhật chi tiết sau khi hoàn tất phân tích thực nghiệm chặng cắt lát ngược.

---

## 5. Bức tường 3: Cỡ bảng `K_table = 128` & Phần tử `1/2/4` byte

> [!IMPORTANT]
> Phần nội dung này sẽ được cập nhật chi tiết sau khi hoàn tất khảo sát phân bố kích thước bảng `.rodata`.

---

## 6. Bức tường 4: Table Boundary Oracle khoanh biên `.rodata`

> [!IMPORTANT]
> Phần nội dung này sẽ được cập nhật chi tiết sau khi hoàn tất thiết kế cơ chế kiểm tra biên chéo hàm.
