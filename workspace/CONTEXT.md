# Context — workspace/

Last updated: 2026-11-22
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility

Sở hữu công cụ hỗ trợ workspace: preservation checker, reproducibility packager, migration records/helpers đã hoàn tất và công cụ audit sản phẩm Java cũ.

## Out of scope

- Không sở hữu evaluator của đồ án, benchmark runtime hay research report.
- Không chứa/copy Ghidra distribution vào source tree; dependency lớn ở `.local/`.
- Không sửa external Ghidra source trong công việc bảo trì thông thường.

## Current durable state

- `ownership-migration.json` ghi mapping và hash của migration sang bốn ownership domain tại mốc `2026-10-18`.
- `maintenance/verify_workspace.py` đối chiếu hash các file bất biến theo snapshot `ownership-migration.json` (2026-10-18). Lưu ý quan trọng (`DE-05`): sau khi `project/src/riscv_recovery/finite_set.py` được nâng cấp hợp lệ hậu migration (thêm `BlockMemory`, `LOAD`, căn chỉnh RV32C, `INT_NOTEQUAL`), script này chủ đích báo `ValueError: Changed preserved artifact: .../finite_set.py`. Không revert `finite_set.py` để làm script này pass.
- `maintenance/package_benchmark.py` tạo gói tái lập không chứa local tools, cache, runs hoặc machine config.
- `legacy/reorganize_workspace.py` và `legacy/ownership_migration_v11.py` là helper migration đã hoàn tất; không chạy lại trên cấu trúc hiện tại.
- `legacy-tools/` audit một repository Java cũ được cung cấp qua `-LegacyRoot`; đây không phải benchmark RV32I ELF hiện hành.
- `.local/` giữ Ghidra và dependency cục bộ. Root `archive/`, `runs/`, `output/` giữ dữ liệu lịch sử và không bị repurpose.

## Architecture / important concepts

Workspace support được phép đọc/kiểm tra các ownership domain để đóng gói và xác nhận bảo toàn, nhưng không trở thành dependency runtime ngược của `project/`. Historical evidence được giữ nguyên; active workflow dùng đường dẫn mới trong root/benchmark README.

## Key decisions / invariants

- Không chạy lại one-time migration trên cấu trúc đã migrate.
- Không revert các nâng cấp thuật toán trong `project/` chỉ để khớp hash đóng băng ngày `2026-10-18` trong `ownership-migration.json` (`DE-05`); dùng `project/tests` và `benchmark/tests` để kiểm chứng trạng thái hiện hành.
- Không xóa archive/run/output lịch sử chỉ để làm cây thư mục gọn hơn.
- Đường dẫn tuyệt đối riêng máy nằm trong local config, không hard-code vào reusable source.
- Gói tái lập loại dependency lớn và generated state nhưng phải tự chạy replay/tests sau khi giải nén.
- Legacy audit phải biên dịch từ source, lưu provenance và fail nếu không phát hiện test hoặc có test thất bại.

## Research-sensitive facts / hypotheses

- **Experiment fact:** preservation checker tại mốc migration Benchmark Manager v1.1 (`2026-10-18`) đã đối chiếu 191 file không đổi; các nâng cấp thuật toán sau đó nằm ở các commit từ `T-20261024-01` và `8687744`.
- **Experiment fact:** external Java legacy audit trước đó có 110/110 JUnit thành công, nhưng không chứng minh indirect-jump recovery đúng.
- **Inference:** một phần parser/decoder/probe của sản phẩm cũ có thể tái sử dụng có điều kiện; cần đánh giá theo trách nhiệm, không dựa vào vị trí file cũ.

## Important files / evidence / entry points

- [README.md](README.md)
- [ownership-migration.json](ownership-migration.json)
- [maintenance/verify_workspace.py](maintenance/verify_workspace.py)
- [maintenance/package_benchmark.py](maintenance/package_benchmark.py)
- [legacy-tools/README.md](legacy-tools/README.md)
- [../migration-plan.md](../migration-plan.md)
- [../research/archive/validation-snapshots/benchmark-manager-v1.1/validation.json](../research/archive/validation-snapshots/benchmark-manager-v1.1/validation.json)

## Active work

- Task ID: none
- Status: none
- Authoritative task context: none

## Child scopes

Không có child scope cần context riêng ở trạng thái hiện tại.

## Related scopes

- [../DEAD_ENDS.md](../DEAD_ENDS.md): cảnh báo `DE-05` về `verify_workspace.py`.
- [../benchmark/CONTEXT.md](../benchmark/CONTEXT.md): run/exports do support tools đóng gói hoặc kiểm tra.
- [../research/CONTEXT.md](../research/CONTEXT.md): validation và preservation evidence.
