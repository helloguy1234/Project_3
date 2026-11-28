# Tư liệu lịch sử

`research-2026-10-17/` giữ các thư mục Ghidra, legacy và script trước refactor. `report-review/` giữ lịch sử review/build Chương 1; `report-generation/` giữ render và thư mục tạm sinh báo cáo.

Không chạy script trong archive như entry point của hệ thống hiện tại: một số script dùng đường dẫn và working directory cũ. Source hoạt động nằm ở `src/`, `benchmarks/`, `tools/` và `scripts/benchmark.py`.

Archive có thể chứa database Ghidra, cache, Java class và bản sao project LaTeX lớn. Nó không cần thiết để chạy quick replay: phần raw export nhỏ cần thiết đã tách vào `results/reference/`. Xem `docs/workspace-migration.json` để truy nguyên tệp và hash. Không tự xóa archive chỉ vì nó đã bị `.gitignore` loại.

## Bảng ánh xạ di dời (Old -> New)

| Đường dẫn cũ | Đường dẫn mới | Ghi chú |
|---|---|---|
| `runs/` | `archive/legacy-runs/` | Untracked legacy benchmark runs |
| `output/` | `archive/legacy-output/` | Tracked legacy verification reports & archives |
| `workspace/legacy/`, `workspace/legacy-tools/`, `workspace/{CONTEXT,WORKLOG,README}.md`, `workspace/ownership-migration.json` | `archive/legacy-workspace/` | Tracked legacy workspace scripts, probes & migration records |
| `migration-plan.md` | `archive/migration-records/migration-plan.md` | Tracked root migration plan |
