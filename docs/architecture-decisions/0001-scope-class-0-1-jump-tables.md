# 0001: Khóa phạm vi Hướng A (Mức A2) vào bảng nhảy Lớp 0+1

Status: accepted

Kết quả khảo sát `full-v1` trên 324 tệp **Stripped ELF** cho thấy mẫu rẽ nhánh lồng `T3_nested` xuất hiện 0/9.896 lần trong mã C thật, nhóm con trỏ hàm `6b` bắt buộc phải từ chối, còn nhóm `lua_jumptable -fPIC` (295/360 ca Lớp `2b`) đòi hỏi phân tích liên khối và xử lý relocation nằm ngoài quỹ thời gian ~4 tuần còn lại. Vì vậy, Hướng A khóa mục tiêu trực tiếp vào **204 ca bảng nhảy `switch` Lớp `0+1`** bằng kiến trúc **Hybrid 3-Stage Evaluator (v2)** kèm giải mã bù và **Raw P-code** cho các **Orphan Site**.

## Alternatives Considered

- **Chỉ vá trên High P-code SSA (Hướng B):** Bị bác bỏ vì 168/204 ca Lớp `0+1` thiếu `HighFunction`, khiến trần thu hồi không vượt nổi 36/204 ca.
- **Mở rộng sang `lua_jumptable -fPIC` (Lớp `2b`):** Giữ làm hướng mở rộng tùy chọn chỉ khi xong sớm Lớp `0+1`, tránh rủi ro trượt tiến độ bảo vệ.

## Consequences

- Toàn bộ ca `6b` (`6b_tailcall` và `6b_other`) tiếp tục trả **Sound Refusal**.
- 12 ca kiểm chuẩn ban đầu (gồm `T3_nested`) giữ vai trò phản ví dụ và kiểm thử hồi quy, không thay ground truth.
