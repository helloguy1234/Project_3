# Từ điển thuật ngữ (Project Glossary)

Từ điển này thống nhất tên gọi cho các khái niệm dùng chung trong phân tích nhảy gián tiếp RV32I trên Ghidra, bộ giải ghép của Hướng A và quy trình đánh giá.

## Bộ giải và thế hệ kiến trúc

**Finite-Set Backward Evaluator (v1)**:
Bộ giải thế hệ đầu tiên duyệt ngược trên đồ thị **High P-code SSA**, tính chính xác số học địa chỉ trong ngưỡng hẹp và chỉ cho phép đọc vùng nhớ chỉ đọc.
_Avoid_: BPA-Lite (khi chỉ phiên bản mới hoặc khi ngụ ý bỏ độ lệch số học).

**Hybrid 3-Stage Evaluator (v2)**:
Bộ giải ghép ba chặng của Hướng A, cắt truy ngược chỉ số động tại bảng hằng chỉ đọc (Chặng 1-2) rồi chiếu chính xác độ lệch mã lệnh để thu hồi đích nhảy (Chặng 3).
_Avoid_: BPA-Lite.

**Intraprocedural Jump Site**:
Vị trí một lệnh nhảy gián tiếp (`BRANCHIND`) mà mọi đích hợp lệ đều nằm bên trong cùng một hàm đang thực thi, thường sinh ra từ cấu trúc `switch-case`.
_Avoid_: Indirect call, **Tail-Call** (vốn chuyển luồng sang hàm khác).

**Tail-Call**:
Lời gọi hàm ở dòng cuối hàm được trình biên dịch tối ưu thành lệnh nhảy trực tiếp sang đầu hàm đích, dễ bị nâng lệnh thành `BRANCHIND` nhưng thuộc nhóm **Sound Refusal**.
_Avoid_: Switch jump table.

## Biểu diễn đồ thị và mốc địa chỉ bảng nhảy

**High P-code SSA**:
Đồ thị luồng dữ liệu bậc cao do bộ dịch ngược Ghidra dựng sau khi khôi phục khung hàm, biến gán một lần và nút gộp nhánh `MULTIEQUAL`.
_Avoid_: Raw IR.

**Raw P-code**:
Tập phép toán trung gian dịch thẳng từng lệnh máy sau bước giải mã lệnh, luôn trích xuất được ngay cả khi bộ dịch ngược không dựng được **High P-code SSA**.
_Avoid_: Decompiler IR.

**Unified Def-Use Graph**:
Đồ thị định nghĩa - sử dụng trung gian chuẩn hóa đầu vào từ cả **High P-code SSA** lẫn **Raw P-code** để lõi của **Hybrid 3-Stage Evaluator (v2)** xử lý đồng nhất.
_Avoid_: Raw dump.

**PAB Base**:
Hằng địa chỉ gốc trong phân đoạn chỉ đọc `.rodata` được nạp vào thanh ghi để làm điểm xuất phát cho phép tính con trỏ bảng nhảy (`pab_base`).
_Avoid_: `table_base` (dùng chung gây nhầm với địa chỉ đã dịch lùi).

**Effective Table Base**:
Địa chỉ bắt đầu lập chỉ mục thực tế tại nút đọc bảng sau khi cộng độ lệch tĩnh âm hoặc dương vào **PAB Base** (`effective_base`).
_Avoid_: `table_base`.

**Stage-3 Anchor**:
Hằng địa chỉ gốc được cộng với phần tử đọc ra từ bảng hằng ở Chặng 3 để tính ra địa chỉ lệnh đích trong vùng mã thực thi (`stage3_anchor`).
_Avoid_: `table_base`, `base` (mơ hồ).

**Stage-3 Projection**:
Hàm biến đổi một biến ánh xạ từng phần tử thô trong bảng hằng sang địa chỉ lệnh đích (`stage3_project`), dùng để kiểm tra biên bảng ngay trong lúc quét.
_Avoid_: Backward slice.

## Khoanh biên, kiểm soát an toàn và đánh giá

**Exact-First Block-Fallback**:
Chiến lược tại nút đọc bộ nhớ: chạy tập hữu hạn chính xác trước, chỉ chuyển sang quét khối `.rodata` khi nhánh chỉ số vướng biến động nhưng gốc con trỏ vẫn thuộc phân đoạn chỉ đọc.
_Avoid_: Unconditional block scan.

**Local Guard**:
Lệnh rẽ nhánh kiểm tra cận trên không dấu của chỉ số bảng ngay trước điểm nhảy (`local_guard`), cung cấp số lượng phần tử tối đa cho **Table Boundary Oracle**.
_Avoid_: Global range check.

**Dual Staking**:
Cơ chế cắm cọc kép trên tệp nhị phân: dựng tập cọc đầu hàm trên `.text` và tập cọc tham chiếu/khối trên `.rodata` làm ranh giới tĩnh cho **Table Boundary Oracle**.
_Avoid_: `func.getBody()` (bị cắt cụt ngay tại `BRANCHIND` chưa giải).

**Table Boundary Oracle**:
Bộ dò biên bảng ba tầng kết hợp **Local Guard**, cọc `.rodata` của **Dual Staking**, và sàng địa chỉ lệnh nội hàm để chặn đọc tràn trên **Stripped ELF**.
_Avoid_: Heuristic table sizer.

**Unreachable Hole**:
Ô trống trong bảng nhảy thưa trỏ tới nhãn rỗng 0-byte ở cuối hàm hiện tại (trùng địa chỉ đầu hàm kế tiếp), phải bỏ qua (`SKIP`) thay vì dừng quét sớm (`STOP`).
_Avoid_: **Cross-Function False Edge**.

**Orphan Site**:
**Intraprocedural Jump Site** nằm trong vùng mã lệnh chưa được giải mã hoặc chưa gắn vào bất kỳ đối tượng hàm hợp lệ nào của Ghidra.
_Avoid_: Dead code.

**Cross-Function False Edge**:
Cạnh nhảy sai nối một **Intraprocedural Jump Site** sang thân hoặc đầu của một hàm khác, gây hỏng cấu trúc hàm khi dịch ngược.
_Avoid_: **Unreachable Hole**.

**Sound Refusal**:
Hành vi từ chối trả về tập đích một cách tường minh khi biểu thức vượt ngoài giả định an toàn, như đọc vùng nhớ ghi được, con trỏ hàm, **Tail-Call**, hoặc phương trình hai ẩn động ở Chặng 3.
_Avoid_: Empty target set.

**Stripped ELF**:
Tệp thực thi ELF đã lược bỏ bảng ký hiệu và thông tin gỡ rối DWARF để kiểm định khả năng phục hồi độc lập ngoài thực tế.
_Avoid_: Debug binary.
