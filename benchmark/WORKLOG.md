# Worklog — benchmark/

## 2026-10-21 — T-20261021-01 — Bootstrap benchmark context

Status at end: IN_PROGRESS
Task context: [../TASK.md](../TASK.md)

### What was done

Ghi lại execution core, testcase/reference ownership, run contract, trạng thái WSL toolchain và giới hạn nghiên cứu của Benchmark Manager hiện tại. Không sửa behavior hoặc dữ liệu benchmark.

### Evidence / files

- `benchmark/CONTEXT.md`
- `benchmark/README.md`
- `research/validation/benchmark-manager-v1.1/validation.json`
- `research/validation/wsl-toolchain/validation.json`

### Validation

Benchmark tests sẽ được chạy ở checkpoint hoàn tất của task root.

### Decisions / findings

Chưa cần context con cho `testcases/` hoặc `integrations/neat/`; nội dung hiện tại vẫn được bao phủ bởi benchmark context và README chuyên biệt.

### Why work stopped

Chờ validation chung của task root.

### Exact next step

Chạy `python -m unittest discover -s benchmark/tests -v` và cập nhật milestone khi task root hoàn tất.

## 2026-10-21 — T-20261021-01 — Benchmark context validated

Status at end: DONE
Task context: [../TASK.md](../TASK.md)

### What was done

Nghiệm thu context của Benchmark Manager, fixture/reference và WSL toolchain state; không sửa runtime behavior.

### Evidence / files

- `benchmark/CONTEXT.md`
- `benchmark/tests/`

### Validation

35/35 benchmark tests passed, gồm hai Streamlit AppTest.

### Decisions / findings

Benchmark scope không có active task sau bootstrap.



## 2026-11-08 — T-20261024-01 — Mở rộng bộ kiểm chuẩn 12 ca & Ghidra 12.1.4 Extended Reference

Status at end: DONE
Task context: [../TASK.md](../TASK.md) *(tái dựng từ `WORKLOG.md` root và repo)*

### What was done

- Bổ sung bộ sinh xác định `benchmark/generators/rv32i_extended.py` tạo 5 ca mở rộng (`T5_phi_table`, `T6_dual_table`, `T8_unsafe_mem`, `T9_set_limit`, `C1_nested_switch`), nâng tổng bộ kiểm chuẩn lên 12 ca hợp lệ.
- Chạy Ghidra 12.1.4 headless qua `DumpRecovery.java` và lưu tham chiếu tại `benchmark/reference/extended-12.1.4/`.

### Evidence / files

- `benchmark/generators/rv32i_extended.py`, `benchmark/testcases/`, `benchmark/reference/extended-12.1.4/`

### Validation

- `python -m benchmark.cli doctor`: 12 valid manifests; `benchmark/tests`: 35/35 passed.

## 2026-11-15 — T-20261115-01 — Hỗ trợ cờ ELF RV32C và căn chỉnh 2-byte trong Benchmark Runner

Status at end: DONE
Task context: [../TASK.md](../TASK.md) *(tái dựng từ commit `e0a9acf`)*

### What was done

- Cập nhật `benchmark/core/compiler.py` cho phép `EF_RISCV_RVC = 0x0001` khi validate ELF32 RV32I/RV32C (`WARN-01`).
- Cập nhật `benchmark/core/testcase.py` kiểm tra căn chỉnh địa chỉ site và ground-truth theo 2-byte hoặc 4-byte tùy thuộc cờ `rvc`/`is_rvc`/`alignment`.

### Evidence / files

- Commit `e0a9acf` (`benchmark/core/compiler.py`, `benchmark/core/testcase.py`)

### Validation

- `python -m unittest discover -s benchmark/tests`: 35/35 passed; `python -m benchmark.cli doctor`: 12 valid manifests.

## 2026-11-22 — T-20261122-01 — Đồng bộ benchmark/CONTEXT.md

Status at end: DONE
Task context: [../TASK.md](../TASK.md)

### What was done

- Cập nhật `benchmark/CONTEXT.md` từ mốc `2026-10-21` lên `2026-11-22`, bổ sung 5 ca mở rộng, `reference/extended-12.1.4/`, hỗ trợ `EF_RISCV_RVC` và kết quả `35/35` tests.

### Evidence / files

- `benchmark/CONTEXT.md`

### Validation

- `python -m unittest discover -s benchmark/tests`: 35/35 passed; `check_context_md.py`: Exit 0.
