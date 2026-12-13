# Mã nguồn triển khai

Thư mục `project/` chứa mã nguồn và bộ kiểm thử đơn vị của phần mở rộng Ghidra cho phục hồi đích nhảy gián tiếp RV32I/RV32C, tách biệt hoàn toàn với `benchmark/` và `research/`:

- `src/main/java/riscv/recovery/`: Thư viện lõi Java thuần và các adapter kết nối Ghidra, bộ nhớ, CLI.
- `src/riscv_recovery/RV32IBPARecoveryPlugin.java`: Điểm vào `GhidraScript` (default package) đóng gói vào `ghidra_scripts/`.
- `src/riscv_recovery/finite_set.py`: Nguyên mẫu thuật toán thuần Python dùng để kiểm thử đối chiếu.
- `src/test/java/` và `tests/`: Bộ kiểm thử đơn vị JUnit 5 (62 ca) và Python `unittest` (36 ca).

Hướng dẫn biên dịch Gradle, chạy kiểm thử và sơ đồ kiến trúc nằm tại [docs/README.md](../docs/README.md).
