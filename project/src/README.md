# Mã prototype

`riscv_recovery/finite_set.py` chứa evaluator trên graph JSON do `DumpRecovery.java` xuất. Nó không biết đường dẫn suite, version baseline hoặc ground truth; các phần ấy thuộc harness.

Trạng thái `FINITE_UNDER_MODEL` chỉ nói tính được tập theo ngữ nghĩa/mô hình đang hỗ trợ. `REFUSED` kèm lý do như `UNSUPPORTED_INPUT`, `SET_LIMIT`, `BUDGET`, `CYCLE`, `RV32I_ALIGNMENT`. Không cắt tập rồi trình bày kết quả còn lại như một tập đầy đủ.

Đây chưa phải Ghidra extension hoặc chứng minh soundness toàn chương trình. Chưa có writer/reference override, phân tích liên thủ tục hay bộ nhớ tổng quát. Đồ thị SSA cũng có thể thiếu predecessor nếu CFG baseline chưa đầy đủ.
