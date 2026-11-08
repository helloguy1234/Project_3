# Worklog — project/

## 2026-10-21 — T-20261021-01 — Bootstrap project context

Status at end: IN_PROGRESS
Task context: [../TASK.md](../TASK.md)

### What was done

Ghi lại trách nhiệm, API, giới hạn và các khẳng định nghiên cứu hiện có của artifact finite-set. Không sửa source hoặc thuật toán.

### Evidence / files

- `project/CONTEXT.md`
- `project/src/riscv_recovery/finite_set.py`
- `research/validation/benchmark-manager-v1.1/validation.json`

### Validation

Project tests sẽ được chạy ở checkpoint hoàn tất của task root.

### Decisions / findings

Không có task project đang hoạt động; task bootstrap có thẩm quyền tại root.

### Why work stopped

Chờ validation chung của task root.

### Exact next step

Chạy `python -m unittest discover -s project/tests -v` và cập nhật milestone khi task root hoàn tất.

## 2026-10-21 — T-20261021-01 — Project context validated

Status at end: DONE
Task context: [../TASK.md](../TASK.md)

### What was done

Nghiệm thu context của artifact finite-set; không sửa implementation.

### Evidence / files

- `project/CONTEXT.md`
- `project/tests/`

### Validation

2/2 project tests passed. Preservation checker xác nhận algorithm unchanged.

### Decisions / findings

Project scope không có active task sau bootstrap.



## 2026-11-08 — T-20261108-04 — Implement and verify Ghidra Java BPA Recovery Plugin

Status at end: DONE
Task context: [../TASK.md](../TASK.md)

### What was done

- Hiện thực `RV32IBPARecoveryPlugin.java` kế thừa `GhidraScript` tại `project/src/riscv_recovery/`.
- Chuyển tải tương đương 100% thuật toán BPA-Lite từ `finite_set.py` sang Ghidra Java API trên High P-code AST.
- Triển khai phân vùng Block Memory Model tĩnh kiểm tra nghiêm ngặt `MemoryBlock.isRead() && !MemoryBlock.isWrite()` và căn chỉnh 4 bytes.
- Thêm cơ chế override tự động: tạo tham chiếu `RefType.COMPUTED_JUMP`, tạo `JumpTable(branchindAddr, destList, true, 0)` và ghi đè qua `jumpTab.writeOverride(func)`, tái định hình thân hàm với `CreateFunctionCmd.fixupFunctionBody`.
- Kiểm chứng thực thi qua Ghidra Headless 12.1.4 trên `T3_nested.elf`, `T6_dual_table.elf`, `C1_nested_switch.elf`.

### Evidence / files

- `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java`
- Khử sạch hoàn toàn cảnh báo `Could not recover jumptable` / `Too many branches` trên decompiler output cả 3 ca kiểm thử.

### Validation

- `T3_nested.elf`: phục hồi 3/3 đích (`0x10060`, `0x10080`, `0x100a0`), tái tạo `switch(iVar1)` với cả 3 case `return 1;`, `return 2;`, `return 3;`.
- `T6_dual_table.elf`: phục hồi 4/4 đích (`0x10060`, `0x10080`, `0x100a0`, `0x100c0`) nạp từ `.rodata`, tái tạo `switch((uint)puVar1 & 0xfffffffe)` với 4 case `return 1..4;`.
- `C1_nested_switch.elf`: phục hồi 3/3 đích (`0x10060`, `0x10080`, `0x100a0`), tái tạo `switch(uVar1)` lồng nhau hoàn chỉnh.

### Decisions / findings

- Cơ chế `JumpTable.writeOverride` kết hợp `fixupFunctionBody` trong transaction tương thích hoàn hảo với Ghidra 12.1.4 headless.
- Thuật toán giải quyết triệt để hạn chế nhảy gián tiếp lồng nhau mà Ghidra baseline không tự giải quyết được.
