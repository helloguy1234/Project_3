# 0003: Khoanh biên bằng Dual Staking và định vị sản phẩm Java Extension

Status: accepted

Trên tệp nhị phân đã xóa ký hiệu (**Stripped ELF**), `func.getBody()` của Ghidra bị cắt cụt tại lệnh `BRANCHIND` chưa giải, còn trong `.rodata` nhiều bảng nhảy nằm sát nhau hoặc chứa ô trống trỏ về nhãn rỗng cuối hàm (như `propagatemark` khiến Ghidra tự đọc tràn 5 hàm). Ta chọn **Dual Staking** kết hợp **Table Boundary Oracle** ba tầng phân biệt `SKIP` cho **Unreachable Hole** (`target == next_func_entry`) với `STOP` khi chạm thân hàm khác, đồng thời định vị sản phẩm chính là Ghidra Java Extension quản lý bằng Gradle (`includeBuild('project')`) để tái sử dụng toàn bộ hạ tầng giải mã và dịch ngược sẵn có của Ghidra.

## Alternatives Considered

- **Dùng `func.getBody()` làm biên hàm:** Bị bác bỏ vì 162/204 ca chưa có hàm và 42/204 ca còn lại bị Ghidra cắt cụt thân hàm ngay tại điểm nhảy.
- **Tự viết bộ giải mã RV32I và bộ đọc ELF đầy đủ trong Python:** Bị bác bỏ vì trùng lặp công việc mà Ghidra đã làm tốt; `finite_set.py` chỉ giữ vai trò bản mẫu thuật toán thuần JSON (xóa bỏ `_discover_elf_memory()`).

## Consequences

- `project/` vừa hoạt động như một Ghidra Extension độc lập (Gradle 8.13 + JDK 21 + JUnit 5), vừa liên kết mượt khi mở workspace ở thư mục gốc trên IntelliJ IDEA hoặc VS Code.
- Nhánh Python prototype trong `project/` không nhận nhiệm vụ đọc ELF trực tiếp từ thư mục `benchmark/`.
