# 0002: Cắt Chặng 1 kiểu Exact-First Block-Fallback và hàm chiếu một biến

Status: accepted

Trên 34 ca Lớp `0+1` đã vào tới **High P-code SSA** của `full-v1`, bộ giải cũ thất bại vì truy ngược biến chỉ số xuyên qua lệnh `LOAD(.rodata)` vào tham số ngoài, lời gọi hàm hoặc alias bộ nhớ, đồng thời khóa cứng một ngưỡng `K = 8` chung cho cả nút gộp nhánh lẫn kích thước bảng. Ta chọn quy tắc **Exact-First Block-Fallback** tại `LOAD(.rodata)`, tách riêng ngưỡng `k_phi = 8` khỏi `k_table = 256` kèm đọc phần tử `1/2/4` byte, và truyền từ trên xuống hàm chiếu một biến **Stage-3 Projection** để đổi ngay từng ô bảng sang địa chỉ đích.

## Alternatives Considered

- **Chuyển thẳng sang quét khối BPA tại mọi `LOAD`:** Bị bác bỏ vì sẽ phá hỏng cơ chế giải chính xác các ca chỉ đọc vài ô cố định hoặc ca kiểm chuẩn nhỏ như `T5_phi_table` và `T9_set_limit`.
- **Nới ngưỡng chung `K` lên 256 cho cả `MULTIEQUAL`:** Bị bác bỏ vì phép nhân tổ hợp không nhạy đường đi có độ phức tạp $O(K_\phi^2)$ và dễ tạo đích giả khi gộp hai biến độc lập.
- **Tự phân tích biểu thức phức tạp kiểu SJA toàn CFG:** Bị bác bỏ vì chi phí hiện thực vượt quá khung thời gian đồ án.

## Consequences

- Nếu Chặng 3 xuất hiện thêm biến động thứ hai chưa biết (khiến **Stage-3 Projection** không còn là hàm một biến), bộ giải từ chối mở quét khối (**Sound Refusal**).
- Plugin mặc định bỏ qua mọi điểm nhảy Ghidra đã có bảng sạch và không cảnh báo; chế độ kiểm tra rào chắn hàm (`--audit-clean-tables`) chạy tách biệt để không làm nhiễu mẫu số 204 ca lỗi nền.
