# Context — project/

Last updated: 2026-11-08
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility

Chứa phần triển khai được xem là đóng góp phần mềm của đồ án. Bao gồm evaluator tập giá trị hữu hạn trong `src/riscv_recovery/finite_set.py` (nghiên cứu nguyên mẫu) và Ghidra Java Plugin/Script trong `src/riscv_recovery/RV32IBPARecoveryPlugin.java` (tích hợp trực tiếp vào Ghidra 12.1.4 Decompiler), cùng các test artifact độc lập.

## Out of scope

- Sinh fixture, chạy compiler/Ghidra, tính benchmark metrics và lưu run thuộc `benchmark/`.
- Bằng chứng, báo cáo và diễn giải nghiên cứu thuộc `research/`.
- Dependency máy, migration và legacy audit thuộc `workspace/`.

## Current durable state

- Evaluator Python (`finite_set.py`) nhận graph def-use đã export và trả `FINITE_UNDER_MODEL` hoặc `REFUSED` kèm lý do.
- Plugin Java (`RV32IBPARecoveryPlugin.java`) kế thừa `GhidraScript` chạy trực tiếp trong Ghidra 12.1.4, duyệt High P-code SSA VarnodeAST, áp dụng Block Memory Model ($M_{rodata}$ read-only), tự động thêm tham chiếu `COMPUTED_JUMP`, ghi JumpTable override và fixupFunctionBody để khôi phục cấu trúc switch/case sạch cảnh báo trong Ghidra Decompiler.
- Mặc định thử nghiệm vẫn là `K=8`, `budget=200`, `max_depth=100`.
- Artifact chỉ dùng thư viện chuẩn Java / Ghidra API, không phụ thuộc benchmark harness.

## Architecture / important concepts

API chính là hàm `evaluate(graph, k=8, budget=200, max_depth=100)`. Mô hình hiện hỗ trợ constant, `MULTIEQUAL`/PHI union, copy/cast, một số phép toán số nguyên và pointer arithmetic. Khi gặp input không bị chặn, chu trình, opcode chưa hỗ trợ hoặc vượt giới hạn, evaluator từ chối thay vì cắt tập rồi tuyên bố hoàn chỉnh.

## Key decisions / invariants

- Artifact phải còn ý nghĩa nếu xóa toàn bộ `benchmark/`.
- Không đưa fixture, ground truth, Ghidra invocation hoặc thesis text vào project runtime.
- Model rejection không được biểu diễn như dự đoán tập rỗng thành công.
- Thay đổi thuật toán cần task và validation riêng; không trộn với refactor benchmark.

## Research-sensitive facts / hypotheses

- **Experiment fact:** evaluator hiện phục hồi đủ ba đích của `T3_nested` trên High P-code graph đã lưu.
- **Experiment fact:** evaluator từ chối `T0_table` trong graph export hiện tại vì root là `INPUT`, và từ chối `T7_unknown` vì không chứng minh được tập hữu hạn.
- **Inference:** finite-set union xử lý được khoảng trống cụ thể trong `T3_nested` dưới mô hình hiện tại.
- **Hypothesis:** mô hình này có thể tích hợp hiệu quả vào Ghidra và có lợi trên corpus thực tế. Chưa được chứng minh.

## Important files / evidence / entry points

- [README.md](README.md)
- [src/riscv_recovery/RV32IBPARecoveryPlugin.java](src/riscv_recovery/RV32IBPARecoveryPlugin.java)
- [src/riscv_recovery/finite_set.py](src/riscv_recovery/finite_set.py)
- [tests/test_finite_set.py](tests/test_finite_set.py)
- [../research/analysis/evidence/evaluator_results_12.1.4.json](../research/analysis/evidence/evaluator_results_12.1.4.json)
- [../research/validation/benchmark-manager-v1.1/validation.json](../research/validation/benchmark-manager-v1.1/validation.json)

## Active work

- Related task: T-20261024-01
- Status: IN_PROGRESS
- Authoritative task context: [../TASK.md](../TASK.md)

## Child scopes

Không có child scope nào cần context riêng ở trạng thái hiện tại.

## Related scopes

- [../benchmark/CONTEXT.md](../benchmark/CONTEXT.md): adapter gọi evaluator và đo kết quả.
- [../research/CONTEXT.md](../research/CONTEXT.md): diễn giải và bằng chứng nghiên cứu.

