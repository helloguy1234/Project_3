# Context — project/

Last updated: 2026-12-01
Parent context: [../../CONTEXT.md](../../CONTEXT.md)

## Scope responsibility

Chứa phần triển khai được xem là đóng góp phần mềm của đồ án: evaluator tập giá trị hữu hạn trong `src/riscv_recovery/finite_set.py`, Ghidra Java Script trong `src/riscv_recovery/RV32IBPARecoveryPlugin.java` (tương thích Ghidra 12.1.4), cùng các unit test độc lập.

## Out of scope

- Sinh fixture, chạy compiler/Ghidra, tính benchmark metrics và lưu run thuộc `benchmark/`.
- Bằng chứng, báo cáo và diễn giải nghiên cứu thuộc `research/`.
- Tiện ích bảo trì, dependency máy và legacy audit thuộc `scripts/`, `.local/` và `archive/legacy-workspace/`.

## Current durable state

- **Bản chất triển khai (`T01`..`T04` hoàn tất `2026-12-01`):** Cả bản mẫu Python (`src/riscv_recovery/finite_set.py`) lẫn cổng thuần Java (`src/main/java/riscv/recovery/` — gồm `UnifiedGraph`, `LocalGuard`, `OracleContext`, `RodataMemory`, `InMemoryRodata`, `TablePointerExtractor`, `FiniteSetEvaluator`) đã hiện thực **Finite-Set Backward Evaluator**, đọc phần tử `.rodata` `1/2/4` byte kèm nhận diện `-fPIC`, tách 2 tầng căn chỉnh và `k_phi=8`/`k_table=256`, chiến lược **Exact-First Block-Fallback** tại `LOAD(.rodata)` có `LocalGuard`, và hàm chiếu đệ quy một biến **Stage-3 Projection** cho bảng độ lệch tương đối Lớp `0` (`1/2/4` byte) cùng gộp đa bảng `MULTIEQUAL` (từ chối ngay `STAGE3_MULTI_DYNAMIC` với `0` lần đọc bảng khi có hai ẩn động ở Chặng 3). **Table Boundary Oracle** không guard (`T05`) đang chuẩn bị triển khai kế tiếp.
- **Evaluator Python (`src/riscv_recovery/finite_set.py`):** Không phụ thuộc `benchmark/`, hỗ trợ `SUBPIECE`, `local_guard` / `oracle_ctx`, `read_entry(addr, size)` 1/2/4 byte, ELF32 Section Header `-fPIC`, `k_phi` / `k_table`, Exact-First Block-Fallback và Stage-3 Projection Lớp 0/1; đạt **32/32 unit tests** trong `tests/test_finite_set.py`.
- **Ghidra Java Extension (`src/main/java/riscv/recovery/` + `src/riscv_recovery/RV32IBPARecoveryPlugin.java`, `T06`, `T07`, `T02`..`T04` hoàn tất `2026-12-01`):** Bổ sung `RecoveryOptions`, `RiscvInstructionFilter`, `JumpTableDeferral`, `RecoveryReport`, `DualStakingIndex`, `PabFoldScanner`, `GhidraDualStakingCollector`, `LocalGuardDetector`, `HighPcodeGraphBuilder`, `RawPcodeGraphBuilder`, `TablePointerExtractor`, `Stage3Projection` trong `FiniteSetEvaluator`, `isRodataAddr` và `readEntry(addr, size)`; đóng gói cả JAR lẫn `ghidra_scripts/RV32IBPARecoveryPlugin.java` (0 `.py` lọt vào `.zip`), pass **48/48 JUnit 5 tests** không cần Ghidra Headless.
- Khung build Ghidra Extension (`2026-11-30`): cấu hình Gradle `8.13` chuẩn Ghidra 12.1.4 bên trong `project/` (`settings.gradle`, `build.gradle`, `extension.properties`, `Module.manifest`, `gradlew.bat`, JUnit 5) kèm `includeBuild('project')` ở gốc workspace.
- Việc chuyển đổi từ standalone `GhidraScript` sang `AbstractAnalyzer` chạy ngầm trong `AutoAnalysisManager` được xếp vào hướng phát triển tiếp theo do bài toán đồng bộ đa luồng và khóa giao tác trên `ProgramDB` (`b6b5b25`).
- **32/32 Python unit tests** trong `tests/test_finite_set.py` và **48/48 JUnit 5 tests** trong `src/test/java/riscv/recovery/` pass hoàn toàn không cần Ghidra hay benchmark harness.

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

- [README.md](../../../../project/README.md)
- [src/riscv_recovery/RV32IBPARecoveryPlugin.java](../../../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java)
- [src/riscv_recovery/finite_set.py](../../../../project/src/riscv_recovery/finite_set.py)
- [tests/test_finite_set.py](../../../../project/tests/test_finite_set.py)
- [research/evidence/evaluations/evaluator_results_12.1.4.json](../../../../research/evidence/evaluations/evaluator_results_12.1.4.json)
- [research/archive/validation-snapshots/benchmark-manager-v1.1/validation.json](../../../../research/archive/validation-snapshots/benchmark-manager-v1.1/validation.json)

## Active work

- Task ID: T-20261128-01
- Status: IN_PROGRESS
- Authoritative task context: [../../TASK.md](../../TASK.md) (`T01` `#2`, `T06` `#8`, `T07` `#9`, `T02` `#4`, `T03` `#5` & `T04` `#6` đã hoàn tất; sẵn sàng triển khai `T05` `#7` theo Red-Green TDD)

## Child scopes

Không có child scope nào cần context riêng ở trạng thái hiện tại.

## Related scopes

- [../../DEAD_ENDS.md](../../DEAD_ENDS.md): bẫy kỹ thuật và giới hạn an toàn (`DE-03`, `DE-04`, `DE-05`).
- [../benchmark/CONTEXT.md](../benchmark/CONTEXT.md): adapter gọi evaluator và đo kết quả.
- [../research/CONTEXT.md](../research/CONTEXT.md): diễn giải và bằng chứng nghiên cứu.
