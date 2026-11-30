# Context — project/

Last updated: 2026-11-30
Parent context: [../../CONTEXT.md](../../CONTEXT.md)

## Scope responsibility

Chứa phần triển khai được xem là đóng góp phần mềm của đồ án: evaluator tập giá trị hữu hạn trong `src/riscv_recovery/finite_set.py`, Ghidra Java Script trong `src/riscv_recovery/RV32IBPARecoveryPlugin.java` (tương thích Ghidra 12.1.4), cùng các unit test độc lập.

## Out of scope

- Sinh fixture, chạy compiler/Ghidra, tính benchmark metrics và lưu run thuộc `benchmark/`.
- Bằng chứng, báo cáo và diễn giải nghiên cứu thuộc `research/`.
- Tiện ích bảo trì, dependency máy và legacy audit thuộc `scripts/`, `.local/` và `archive/legacy-workspace/`.

## Current durable state

- **Bản chất triển khai (Finite-Set Backward Evaluator, 270L Python + 462L Java):** cả hai tệp đều hiện thực **bộ đánh giá tập hữu hạn duyệt ngược** trên đồ thị High P-code SSA với `K=8`, `budget=200`, `max_depth=100`, hỗ trợ **19 opcodes** (gồm `COPY`, `CAST`, `MULTIEQUAL`, `INT_ADD`, `INT_SUB`, `INT_MULT`, `INT_AND`, `INT_OR`, `INT_XOR`, `INT_LEFT`, `INT_RIGHT`, `INT_SRIGHT`, `INT_ZEXT`, `INT_SEXT`, `INT_NOTEQUAL`, `INT_EQUAL`, `PTRADD`, `PTRSUB`, `LOAD`) và căn chỉnh động RV32C 2/4-byte (`CRIT-01`, `8687744`), kết hợp chốt chặn đọc bộ nhớ bất biến `.rodata` (`BlockMemory`, từ chối `UNSAFE_MEMORY_LOAD` trên phân đoạn ghi được `PF_W`). **Quan trọng:** mã nguồn hiện tại **vẫn tính toán đầy đủ offset số học**; cơ chế block-abstraction / loại bỏ numeric offset của BPA gốc (NDSS 2021) **chưa** được hiện thực (`../../DEAD_ENDS.md#DE-09`).
- **Evaluator Python (`src/riscv_recovery/finite_set.py`, 270 dòng):** nhận High P-code def-use graph và trả `FINITE_UNDER_MODEL` hoặc `REFUSED` kèm lý do. *Dọn dẹp nhỏ còn tồn:* `_discover_elf_memory()` (dòng 108–127) hiện tự dò file ELF trong `benchmark/`, tạo phụ thuộc nhẹ từ `project/` sang `benchmark/` cần tách bỏ bằng cách truyền `BlockMemory` từ caller.
- **Ghidra Java Script (`src/riscv_recovery/RV32IBPARecoveryPlugin.java`, 462 dòng):** kế thừa `GhidraScript`, chạy theo yêu cầu trên Ghidra GUI hoặc hàng loạt qua `analyzeHeadless -postScript`. Duyệt High P-code SSA `VarnodeAST`, áp dụng `BlockMemory` + căn chỉnh động `getInstructionAlignment()`, thêm tham chiếu `COMPUTED_JUMP`, ghi đè `JumpTable.writeOverride` và gọi `CreateFunctionCmd.fixupFunctionBody` để khôi phục `switch-case` sạch cảnh báo. *Dọn dẹp nhỏ còn tồn:* vòng lặp site (dòng 377–428) hiện gọi `solver.evaluate()` trên mọi site tìm thấy mà chưa kiểm tra `hf.getJumpTables()` trước để bỏ qua các site Ghidra đã giải thành công.
- **Khung build Ghidra Extension (`2026-11-30`):** đã khởi tạo cấu hình Gradle `8.13` chuẩn Ghidra 12.1.4 bên trong `project/` (`settings.gradle`, `build.gradle`, `extension.properties`, `Module.manifest`, `gradlew.bat`, JUnit 5) kèm `includeBuild('project')` ở gốc workspace để mở trực tiếp trên IntelliJ IDEA / VS Code; smoke test `BuildHarnessSmokeTest` xác nhận nạp thành công classpath Ghidra (`PcodeOp.BRANCHIND`) qua `./gradlew.bat test buildExtension`.
- Việc chuyển đổi từ standalone `GhidraScript` sang `AbstractAnalyzer` chạy ngầm trong `AutoAnalysisManager` được xếp vào hướng phát triển tiếp theo do bài toán đồng bộ đa luồng và khóa giao tác trên `ProgramDB` (`b6b5b25`).
- **10/10 unit tests** trong `tests/test_finite_set.py` pass hoàn toàn bằng Python stdlib (không cần Ghidra hay benchmark harness).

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
- Authoritative task context: [../../TASK.md](../../TASK.md) (M1a xong khung Gradle Ghidra Extension; chuẩn bị viết Spec & tách ticket Scrum TDD cho Hybrid 3-Stage Evaluator (v2))

## Child scopes

Không có child scope nào cần context riêng ở trạng thái hiện tại.

## Related scopes

- [../../DEAD_ENDS.md](../../DEAD_ENDS.md): bẫy kỹ thuật và giới hạn an toàn (`DE-03`, `DE-04`, `DE-05`).
- [../benchmark/CONTEXT.md](../benchmark/CONTEXT.md): adapter gọi evaluator và đo kết quả.
- [../research/CONTEXT.md](../research/CONTEXT.md): diễn giải và bằng chứng nghiên cứu.
