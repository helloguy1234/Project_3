# Context — project/

Last updated: 2026-12-13
Parent context: [../../CONTEXT.md](../../CONTEXT.md)

## Scope responsibility

Chứa phần triển khai được xem là đóng góp phần mềm của đồ án: evaluator tập giá trị hữu hạn trong `src/riscv_recovery/finite_set.py`, Ghidra Java Script trong `src/riscv_recovery/RV32IBPARecoveryPlugin.java` (tương thích Ghidra 12.1.4), cùng các unit test độc lập.

## Out of scope

- Sinh fixture, chạy compiler/Ghidra, tính benchmark metrics và lưu run thuộc `benchmark/`.
- Bằng chứng, báo cáo và diễn giải nghiên cứu thuộc `research/`.
- Tiện ích bảo trì, dependency máy và legacy audit thuộc `scripts/`, `.local/` và `archive/legacy-workspace/`.

## Current durable state

- **Bản chất triển khai (**M2 hoàn tất** `T01`..`T05`, `2026-12-01`):** Cả bản mẫu Python (`src/riscv_recovery/finite_set.py`) lẫn cổng thuần Java (`src/main/java/riscv/recovery/` — gồm `UnifiedGraph`, `LocalGuard`, `OracleContext`, `RodataMemory`, `InMemoryRodata`, `TablePointerExtractor`, `FiniteSetEvaluator`, `JumpTableAuditor`, `JumpTableAuditResult`) đã hiện thực trọn vẹn **Hybrid 3-Stage Evaluator (v2)**: đọc phần tử `.rodata` `1/2/4` byte kèm `-fPIC`, tách 2 tầng căn chỉnh và `k_phi=8`/`k_table=256`, **Exact-First Block-Fallback**, **Stage-3 Projection** một biến cho Lớp `0/1` & đa bảng, **Table Boundary Oracle** 3 tầng không guard (chống tràn lùi `disp_offset < 0`, dừng cọc `.rodata` + padding `0x00`, `SKIP` cho `next_func_entry` vs `STOP`, `EMPTY_OR_DEGENERATE_TABLE`) và cổng kiểm định **Cross-Function False Edge**.
- **Evaluator Python (`src/riscv_recovery/finite_set.py`):** Không phụ thuộc `benchmark/`, hiện thực tương đồng 1:1 với bản Java (`evaluate`, `BlockMemory`, `audit_jump_table_targets`); đạt **36/36 unit tests** trong `tests/test_finite_set.py`.
- **Ghidra Java Extension (`src/main/java/riscv/recovery/` + `src/riscv_recovery/RV32IBPARecoveryPlugin.java`, **M3 hoàn tất** `T06`..`T08` + vá Pass-D `CallStakeScanner` ở M4, `2026-12-01`):** Tích hợp đầu cuối Hybrid 3-Stage Evaluator (v2) với ghi đè hai chiều an toàn vào `ProgramDB` (giải mã đích mới, dựng khung hàm mồ côi khi `func == null`, xóa `COMPUTED_JUMP` cũ trước khi ghi đè, `JumpTable.writeOverride`, `fixupFunctionBody`, re-decompile Pass 2 sạch cảnh báo), hỗ trợ `--mode=infra-only|full`, `--json-out` và `--audit-clean-tables`, đồng thời tại Pass D (`--mode=full`) kiểm định các bảng nhảy mới sinh sau Stage 1 bằng `JumpTableDeferral.shouldAcceptInfraCleanSite(...)` và tập cọc `CallStakeScanner` (`JAL rd!=0`, `C.JAL`, `AUIPC+JALR ra`, biên `.text`) để loại các bảng tràn xuyên hàm do `Decompiler Switch Analysis` tự tạo trên `mongoose`; đóng gói cả JAR lẫn `ghidra_scripts/RV32IBPARecoveryPlugin.java` (0 `.py` lọt vào `.zip`), pass **62/62 JUnit 5 tests** không cần Ghidra Headless và đạt **0 DWARF cross-function false edges** trên toàn bộ `324` ELF của `full-v1`.
- Khung build Ghidra Extension (`2026-11-30`): cấu hình Gradle `8.13` chuẩn Ghidra 12.1.4 bên trong `project/` (`settings.gradle`, `build.gradle`, `extension.properties`, `Module.manifest`, `gradlew.bat`, JUnit 5) kèm `includeBuild('project')` ở gốc workspace.
- Việc chuyển đổi từ standalone `GhidraScript` sang `AbstractAnalyzer` chạy ngầm trong `AutoAnalysisManager` được xếp vào hướng phát triển tiếp theo do bài toán đồng bộ đa luồng và khóa giao tác trên `ProgramDB` (`b6b5b25`).
- **Cấu trúc gói Java Hexagonal + Pipeline (`2026-12-13`):** 23 tệp Java trong `src/main/java/riscv/recovery/` đã được tổ chức thành 9 sub-package không đổi tên lớp và không đổi hành vi runtime:
  - Tầng lõi thuần Java (`0` `import ghidra.*`, `0` `import riscv.recovery.adapter.*`): `domain.model` (7 tệp), `domain.port` (`RodataMemory` kèm `RodataMemory.empty()`), `domain.pipeline.disasm` (`RiscvInstructionFilter`), `domain.pipeline.staking` (`CallStakeScanner`, `PabFoldScanner`, `DualStakingIndex`), `domain.pipeline.audit` (`JumpTableAuditor`, `JumpTableDeferral` với `shouldAcceptInfraCleanSite(boolean auditFunctionBounds, ...)`), `domain.pipeline.solver` (`TablePointerExtractor`, `FiniteSetEvaluator`).
  - Tầng adapter: `adapter.ghidra` (4 tệp — duy nhất nhóm này `import ghidra.*`), `adapter.memory` (`InMemoryRodata`), `adapter.io` (`RecoveryOptions`, `RecoveryReport`).
  - Điểm vào `src/riscv_recovery/RV32IBPARecoveryPlugin.java` giữ nguyên ở default package với `//@importpackage` liệt kê đủ 8 sub-package; 17 tệp JUnit 5 được chuyển theo sub-package tương ứng (`BuildHarnessSmokeTest.java` giữ ở root test package).
  - Gói Ghidra Extension mới nhất: `project/dist/ghidra_12.1.4_PUBLIC_20261213_rv32i_hybrid_recovery.zip` (chứa `lib/rv32i_hybrid_recovery.jar`, `ghidra_scripts/RV32IBPARecoveryPlugin.java`, `0` tệp `.py`).
- **36/36 Python unit tests** trong `tests/test_finite_set.py` và **62/62 JUnit 5 tests** trong `src/test/java/riscv/recovery/` pass hoàn toàn không cần Ghidra hay benchmark harness; Ghidra 12.1.4 Headless E2E smoke test trên `T3_nested.elf` phục hồi đủ `3/3` đích `{0x10060, 0x10080, 0x100a0}` tại `0x1002c`.

## Architecture / important concepts

API chính là `evaluate(graph, k=8, budget=200, max_depth=100, memory=None, alignment=None)`. Bộ đánh giá duyệt ngược đồ thị High P-code SSA qua 19 opcode được hỗ trợ (bao gồm `MULTIEQUAL`/PHI union không giới hạn bậc vào, các phép toán số học/logic/so sánh `INT_NOTEQUAL`/`INT_EQUAL`, pointer arithmetic `PTRADD`/`PTRSUB`, và `LOAD` trên khối bộ nhớ tĩnh `.rodata`), đồng thời thực thi kiểm tra căn chỉnh lệnh RV32I/RV32C (2 hoặc 4 byte). Khi gặp input không ràng buộc (`UNSUPPORTED_INPUT`), chu trình (`CYCLE`), vùng nhớ khả biến (`UNSAFE_MEMORY_LOAD`), địa chỉ lệch căn chỉnh (`RV32_ALIGNMENT`), opcode chưa hỗ trợ hoặc vượt ngưỡng $K$/budget (`SET_LIMIT`/`BUDGET`), bộ giải từ chối an toàn (`REFUSED`) thay vì cắt tập giá trị hay bỏ offset.

## Key decisions / invariants

- Artifact phải còn ý nghĩa nếu xóa toàn bộ `benchmark/`.
- Không đưa fixture, ground truth, Ghidra invocation hoặc thesis text vào project runtime.
- Model rejection không được biểu diễn như dự đoán tập rỗng thành công.
- Thay đổi thuật toán cần task và validation riêng; không trộn với refactor benchmark.

## Research-sensitive facts / hypotheses

- **Experiment fact:** evaluator Python và `RV32IBPARecoveryPlugin.java` phục hồi đủ ba đích của `T3_nested` (`0x10060`, `0x10080`, `0x100a0`), `T6_dual_table` (4/4 đích) và `C1_nested_switch` (3/3 đích) trên bộ kiểm chuẩn có kiểm soát.
- **Experiment fact:** evaluator từ chối `T0_table` trong graph export cũ vì root là `INPUT` không có RAM storage, từ chối `T7_unknown` (`UNSUPPORTED_INPUT`), `T8_unsafe_mem` (`UNSAFE_MEMORY_LOAD`) và `T9_set_limit` (`SET_LIMIT`).
- **Inference:** finite-set union + `BlockMemory` giải quyết được nút thắt `numInput() == 2` và trôi khoảng `CircleRange` dưới giả định nội thủ tục $K \le 8$.
- **Hypothesis:** tích hợp thành `AbstractAnalyzer` trong `AutoAnalysisManager` mà không tranh chấp khóa `ProgramDB` và áp dụng lên corpus C compiler thực tế sẽ mang lại lợi ích diện rộng; hiện chưa được chứng minh bằng thực nghiệm quy mô lớn.

## Important files / evidence / entry points

- [README.md](../../../../project/README.md) (stub trỏ sang [docs/README.md](../../../../docs/README.md))
- [src/riscv_recovery/RV32IBPARecoveryPlugin.java](../../../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java)
- [src/riscv_recovery/finite_set.py](../../../../project/src/riscv_recovery/finite_set.py)
- [tests/test_finite_set.py](../../../../project/tests/test_finite_set.py)
- [research/evidence/evaluations/evaluator_results_12.1.4.json](../../../../research/evidence/evaluations/evaluator_results_12.1.4.json)
- [research/archive/validation-snapshots/benchmark-manager-v1.1/validation.json](../../../../research/archive/validation-snapshots/benchmark-manager-v1.1/validation.json)

## Active work

- Task ID: none
- Status: none
- Authoritative task context: none

## Child scopes

Không có child scope nào cần context riêng ở trạng thái hiện tại.

## Related scopes

- [../../DEAD_ENDS.md](../../DEAD_ENDS.md): bẫy kỹ thuật và giới hạn an toàn (`DE-03`, `DE-04`, `DE-05`).
- [../benchmark/CONTEXT.md](../benchmark/CONTEXT.md): adapter gọi evaluator và đo kết quả.
- [../research/CONTEXT.md](../research/CONTEXT.md): diễn giải và bằng chứng nghiên cứu.
