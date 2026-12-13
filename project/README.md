# Thư mục triển khai (`project/`)

Thư mục này chứa toàn bộ mã nguồn triển khai và kiểm thử đơn vị của tiện ích mở rộng Ghidra cho phục hồi đích nhảy gián tiếp RV32I/RV32C, độc lập hoàn toàn với hạ tầng `benchmark/` và hồ sơ `research/`:

- `src/main/java/riscv/recovery/`: Thư viện lõi Java thuần và các adapter kết nối Ghidra/bộ nhớ/CLI.
- `src/riscv_recovery/RV32IBPARecoveryPlugin.java`: Điểm vào `GhidraScript` (default package) đóng gói vào `ghidra_scripts/`.
- `src/riscv_recovery/finite_set.py`: Nguyên mẫu thuật toán thuần Python cho kiểm thử đối chiếu.
- `src/test/java/` và `tests/`: Bộ kiểm thử đơn vị JUnit 5 (62 ca) và Python `unittest` (36 ca).

Toàn bộ hướng dẫn biên dịch Gradle, chạy kiểm thử và bản đồ kiến trúc nằm tại [docs/README.md](../docs/README.md).
