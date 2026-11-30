# Thiết kế nghiên cứu bóc tách cho Hướng đi A (Direction A Ablation Study Design)

> [!NOTE]
> **Mã tác vụ:** `T-20261128-01` (Thiết kế ở M1 — Đo kiểm ở M4)  
> **Phạm vi nghiên cứu:** Đánh giá phương pháp luận Hướng đi A trên bộ dữ liệu `full-v1` (324 file ELF bị lược bỏ biểu tượng, 9.896 điểm nhảy indirect, 2.282 điểm nội hàm, 640 điểm Ghidra chưa xử lý sạch, trong đó có 204 điểm bảng nhảy Class `0+1` mục tiêu).

---

## 1. Thuật ngữ cốt lõi (Terminology Glossary)

| Thuật ngữ tiếng Anh | Thuật ngữ tiếng Việt / Giải thích ý nghĩa | Vai trò trong hệ thống |
| :--- | :--- | :--- |
| **Ablation study** | **Nghiên cứu bóc tách thành phần:** Phương pháp đo đạc hiệu năng bằng cách lần lượt bật/tắt từng thành phần cấu thành để chứng minh đóng góp độc lập của mỗi phần. | Dùng để phân tách rõ phần cải thiện do bộ khung hạ tầng Ghidra so với phần do thuật toán giải toán tập giá trị (finite-set VSA) mang lại. |
| **Stripped ELF** | **File thực thi bị lược bỏ bảng ký hiệu:** Định dạng file nhị phân ELF đã bị xóa bỏ toàn bộ tên hàm và thông tin gỡ rối để mô phỏng môi trường thực tế. | Đóng vai trò là tập dữ liệu kiểm thử khắt khe nhất (`full-v1`) để đánh giá khả năng khôi phục của công cụ. |
| **PARTIAL_PDB** | **Thông tin gỡ rối một phần:** Các mốc địa chỉ hoặc hàm rời rạc còn sót lại trong file nhị phân sau khi lược bỏ ký hiệu. | Giúp xác định các điểm nhảy "mồ côi" mà hạ tầng cơ bản có thể dựa vào để khôi phục khung hàm. |
| **Orphan site** | **Điểm nhảy mồ côi:** Điểm rẽ nhánh gián tiếp nằm ngoài phạm vi bất kỳ hàm hợp lệ nào do thiếu cấu trúc `Function`. | Là nguyên nhân chính gây thất bại ở giai đoạn đầu phân tích, đòi hỏi cơ chế bù đắp hạ tầng. |
| **Cross-function false edge** | **Cạnh giả nhảy xuyên hàm:** Lỗi suy diễn sai lầm dẫn đến việc nối điểm nhảy đến một hàm hoàn toàn khác trong chương trình. | Cần phải triệt tiêu hoàn toàn thông qua tầng kiểm tra biên bảng (Table Boundary Oracle) để đảm bảo độ chính xác tuyệt đối. |
| **Sound refusal** | **Từ chối an toàn:** Hành vi tự động dừng lại và không đưa ra suy đoán sai khi gặp các cấu trúc quá phức tạp hoặc mập mờ (như `6b_tailcall`). | Giúp công cụ không sinh ra kết quả sai lệch (false positive), bảo vệ tính đúng đắn của phân tích tĩnh. |

---

## 2. Mục tiêu và Bối cảnh (Purpose & Context)

Khi đánh giá Hướng đi A (Direction A) trên tập dữ liệu `full-v1` với `204` điểm bảng nhảy Class `0+1` cần phục hồi, yêu cầu cốt lõi của hội đồng phản biện đồ án là phải phân định rạch ròi giữa hai yếu tố:
1. **Khả năng khôi phục hạ tầng (Infrastructure recovery):** Việc tự động nhận diện đoạn mã chưa dịch ngược (`UNDISASSEMBLED`), dựng lại ranh giới hàm (`CreateFunctionCmd`), và xử lý điểm mồ côi (`PARTIAL_PDB`).
2. **Khả năng giải thuật toán (Algorithmic recovery):** Việc cắt lát ngược qua con trỏ bộ nhớ đệm (`LOAD(.rodata)`), phân tích tập giá trị hữu hạn (`Finite-Set VSA`), và kiểm tra biên bảng.

Việc thiết kế thí nghiệm theo 2 tầng bóc tách giúp chứng minh minh bạch rằng thuật toán cốt lõi của đề tài thực sự mang lại giá trị gia tăng chứ không đơn thuần chỉ nhờ vào việc vá lỗi dịch ngược cơ bản của Ghidra.

---

## 3. Trạng thái cơ sở (Baseline Analysis on `full-v1`)

Kết quả phân tích khảo sát từ dữ liệu thực tế (`sites.jsonl`) cho thấy:
- Tổng số điểm Class `0+1` chưa sạch: **204 điểm**.
- **Tường lửa 1 (Thiếu hạ tầng `HighFunction`):** Có tới `168/204` điểm (`82,35%`) gặp sự cố từ tầng cơ sở (trong đó có `100` điểm chưa được phân rã mã lệnh `UNDISASSEMBLED`, và `68` điểm thiếu biểu diễn trung gian cao cấp `MISSING_HIGH` gồm `62` trường hợp con trỏ hàm rỗng — với `44` trường hợp có sẵn mục tiêu `PARTIAL_PDB` và `18` trường hợp máy dịch ngược thất bại — cùng `36` điểm đã qua được tầng dịch ngược nhưng bị từ chối do lệnh gọi gián tiếp `CALLIND` hoặc rẽ nhánh `BRANCHIND`).
- **Hiệu năng hiện tại của bộ giải cũ (`finite_set.py` cũ):** Đạt `0/204` trường hợp khôi phục hoàn chỉnh (chỉ ghi nhận `2` trường hợp cắt lát một phần `folded_partial_slice=True`).

---

## 4. Tầng 1: Ablation 1 — Chỉ khôi phục hạ tầng (Infrastructure Only)

### Cơ chế thực thi
- Kích hoạt tính năng phân rã mã lệnh bù đắp (compensatory disassembly qua quét tuyến tính các khoảng trống `.text` chưa định nghĩa, bỏ qua phần đệm `0x0000`) và đóng gói khung hàm (`CreateFunctionCmd` / `fixupFunctionBody`).
- Sau đó, chạy bộ dịch ngược chuẩn của Ghidra **mà không** kích hoạt cơ chế lai 3 giai đoạn kết hợp bộ giải tập hữu hạn (`BPA + Finite-Set Solver`).

### Chỉ số đo đạc cần thu thập
1. Số lượng trong tổng số `204` điểm Class `0+1` (đặc biệt là `44` điểm mồ côi chứa `PARTIAL_PDB`) tự động chuyển sang trạng thái sạch (`CLEAN`) hoàn toàn nhờ vào việc sửa lỗi hạ tầng cơ sở của Ghidra.
2. Danh sách các điểm còn sót lại (residual sites) mà Ghidra vẫn chịu thua ngay cả khi đã được bù đắp phân rã và dựng khung hàm.

---

## 5. Tầng 2: Ablation 2 — Khôi phục hạ tầng kết hợp Bộ giải ghép 3 chặng (Full Direction A)

### Cơ chế thực thi
- Bật đồng thời phần khôi phục hạ tầng ở Tầng 1 (quét giải mã bù `.text` và dựng khung hàm) cùng **Hybrid 3-Stage Evaluator (v2)** (`--mode=full`):
  - Áp dụng quy tắc **Exact-First Block-Fallback** tại nút `LOAD(.rodata)` qua hai lớp chuyển đổi `HighPcodeAdapter` và `RawPcodeAdapter` sang `Unified Def-Use Graph`.
  - Tách riêng ngưỡng `k_phi = 8` và `k_table = 256`, đọc phần tử `1/2/4` byte, truyền hàm chiếu một biến **Stage-3 Projection**, và khóa biên `.rodata` bằng **Dual Staking** + **Table Boundary Oracle** 3 tầng (`SKIP` lỗ trống `next_func_entry`, `STOP` khi chạm thân hàm khác).
- Mặc định plugin bỏ qua các điểm nhảy mà Ghidra đã giải sạch không cảnh báo để giữ nguyên mẫu số `204` ca lỗi nền. Một lượt chạy đối chứng bổ sung bật cờ `--audit-clean-tables` để thống kê riêng số ca Ghidra tự nhận sạch nhưng đọc tràn xuyên hàm (như mẫu `propagatemark`) mà không làm nhiễu bảng đối chiếu chính.

### Chỉ số đo đạc cần thu thập
1. **Tổng số ca Lớp `0+1` phục hồi hoàn chỉnh** trên `204` điểm mục tiêu, và **độ tăng ròng thuần thuật toán** ($\Delta = \text{Ablation 2} - \text{Ablation 1}$) nhằm tách biệt đóng góp của bộ giải 3 chặng khỏi phần sửa lỗi hạ tầng Ghidra.
2. **Phân rã theo nguồn đồ thị đầu vào:** Tỷ lệ ca cứu được qua nhánh **High P-code SSA** so với nhánh dự phòng **Raw P-code**, kèm thời gian xử lý trung vị và p95 trên mỗi site / mỗi ELF.
3. **Bảo toàn tính đúng đắn nội hàm:** Tỷ lệ thu hồi trên 12 testcase kiểm chuẩn cũ, tỷ lệ từ chối an toàn (**Sound Refusal**) trên `6b_tailcall` (`218` ca) và `6b_other` (`76` ca), cùng kết quả kiểm tra tràn hàm từ lượt chạy `--audit-clean-tables`.

### Bảng đối chiếu 3 cấu hình đánh giá (dự kiến điền số liệu tại M4)

| Chỉ số | Baseline Ghidra 12.1.4 | Tầng 1: Infra Only | Tầng 2: Full Direction A |
| :--- | :--- | :--- | :--- |
| Ca Lớp `0+1` phục hồi sạch (`/204`) | `0` | `[đo tại M4]` | `[đo tại M4]` |
| Đóng góp ròng thuật toán ($\Delta$) | — | — | `Ablation 2 - Ablation 1` |
| Cạnh giả xuyên hàm (so với DWARF) | `0` (trên 204 lỗi); `>0` ở ngoại lệ sạch `lgc.c` | `[đo tại M4]` | Mục tiêu `0` |
| Lọt lưới nhóm `6b` (`294` ca) | `0` | `[đo tại M4]` | Mục tiêu `0` |

---

## 6. Chỉ số lan truyền Dương tính giả (False Positive Propagation Metrics)

Để đánh giá nghiêm ngặt chất lượng của Hướng đi A, hệ thống theo dõi 3 tầng chỉ số kiểm soát dương tính giả (FP) xuyên suốt quá trình thực thi:
1. **Disassembly-level FP (Cấp 1):** Tỷ lệ sinh sai mã lệnh tại Cửa 1 so với trạng thái chuẩn của `objdump`/DWARF chưa lược bỏ ký hiệu. (Số liệu nền thực nghiệm trên `full-v1`: `0/2,351` ứng viên rác — `[Experiment fact]`).
2. **Non-Table Leakage Rate (Cấp 2):** Tỷ lệ lọt lưới các ứng viên không phải bảng nhảy từ các trường hợp phức tạp như `6b_tailcall` (`218` ca) hoặc `6b_other` (`76` ca), hay các ứng viên qua bộ giải 3 chặng — mục tiêu kiểm soát tuyệt đối ở mức `0%`.
3. **Target-level FP (Cấp 3):** Độ chính xác ở cấp độ đích nhảy tại Bức tường 4, được chia thành hai mức:
   - *Mức nặng:* `0` cạnh nhảy xuyên hàm trỏ nhầm sang hàm khác so với thông tin DWARF.
   - *Mức mịn:* Kiểm tra các đích thừa nằm trong cùng một hàm so với bảng gốc.
