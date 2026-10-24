# Tư liệu lịch sử

`research-2026-10-17/` giữ các thư mục Ghidra, legacy và script trước refactor. `report-review/` giữ lịch sử review/build Chương 1; `report-generation/` giữ render và thư mục tạm sinh báo cáo.

Không chạy script trong archive như entry point của hệ thống hiện tại: một số script dùng đường dẫn và working directory cũ. Source hoạt động nằm ở `src/`, `benchmarks/`, `tools/` và `scripts/benchmark.py`.

Archive có thể chứa database Ghidra, cache, Java class và bản sao project LaTeX lớn. Nó không cần thiết để chạy quick replay: phần raw export nhỏ cần thiết đã tách vào `results/reference/`. Xem `docs/workspace-migration.json` để truy nguyên tệp và hash. Không tự xóa archive chỉ vì nó đã bị `.gitignore` loại.
