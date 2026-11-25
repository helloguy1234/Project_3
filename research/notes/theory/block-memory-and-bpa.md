# Nền tảng Lý thuyết: Mô hình Bộ nhớ Khối (CompCert) và Phân tích Điểm trỏ BPA

> **Ghi chú nguồn:** Tài liệu tổng hợp kiến thức lý thuyết được chuẩn hóa từ ghi chú gốc `mô.txt` (bản nháp gốc được lưu trữ tại [research/archive/superseded-notes/mô.txt](../../archive/superseded-notes/mô.txt)).

---

## 1. Mô hình bộ nhớ phẳng (Flat Memory Model)

Trong mô hình phẳng (cách tổ chức phần cứng RAM vật lý):
- Không gian địa chỉ là một mảng byte tuyến tính trải dài từ $0$ đến $2^{32}-1$ (với kiến trúc 32-bit).
- Con trỏ đơn thuần là một số nguyên biểu diễn chỉ số offset trên mảng byte này.

**Hệ quả đối với phân tích tĩnh:**
- Hai con trỏ $p_1$ và $p_2$ có thể trỏ gối lên nhau hoặc trỏ sang nhau tùy thuộc vào phép toán số học cộng/trừ offset: $p' = p + \text{offset}$.
- Bộ phân tích buộc phải tính toán và duy trì chính xác từng giá trị offset để biết con trỏ đang trỏ vào đâu.

---

## 2. Giới hạn của Phân tích Tập giá trị (VSA) trên Mô hình Phẳng

Thuật toán VSA (Balakrishnan & Reps, CC 2004) cố gắng chia bộ nhớ thành các vùng (vùng trừu tượng `a-loc`). Tuy nhiên, do nền tảng là mô hình phẳng:
1. Các vùng `a-loc` nằm kề nhau trên cùng không gian số học; con trỏ tại một `a-loc` có thể tràn sang `a-loc` khác khi thực hiện phép cộng con trỏ.
2. Khi gặp các biểu thức tính offset phức tạp hoặc phụ thuộc đầu vào người dùng, để bảo đảm tính đúng (soundness), toán tử nới rộng (widening) buộc phải mở rộng miền giá trị ra toàn bộ không gian số học $\top = [0, 2^{32}-1]$.
3. Kết quả là tập giá trị bị bùng nổ, làm tê liệt khả năng thu hẹp đích nhảy trong các công cụ dịch ngược thời gian thực.

---

## 3. Mô hình Bộ nhớ Khối (CompCert Block Memory Model)

*Tham khảo chính:* Xavier Leroy and Sandrine Blazy, *"Formal verification of a C-like memory model and its uses for verifying program transformations"*, Journal of Automated Reasoning, vol. 41, no. 1, pp. 1–31, 2008.

**Nguyên lý cốt lõi:**
- Không gian bộ nhớ được mô hình hóa thành tập hợp các **khối rời rạc** (blocks), ký hiệu $b \in \text{block}$.
- Mỗi biến toàn cục, mỗi khung stack cục bộ của một hàm, hoặc mỗi vùng cấp phát heap động là một khối độc lập.
- Con trỏ được biểu diễn dưới dạng cặp có cấu trúc: $(b, \text{offset})$.
- **Tiên đề bảo toàn:** Các phép toán số học con trỏ hợp lệ trong ngôn ngữ C chỉ di chuyển con trỏ bên trong cùng một khối $b$. Một con trỏ trỏ vào khối $b$ không thể hợp lệ trỏ sang khối $b' \ne b$ thông qua phép cộng offset.

---

## 4. Thuật toán BPA (Block-based Points-to Analysis, NDSS 2021)

*Tham khảo chính:* Sun Hyoung Kim, Cong Sun, Dongrui Zeng, Gang Tan, *"Refining Indirect Call Targets at the Binary Level"*, in Proceedings of the Network and Distributed System Security Symposium (NDSS), 2021. Bản PDF lưu tại [research/references/papers/BPA_NDSS21.pdf](../../references/papers/BPA_NDSS21.pdf).

**Cách BPA khai thác Block Model:**
- BPA giải bài toán phục hồi lời gọi hàm gián tiếp `CALLIND` trên toàn bộ tệp nhị phân x86 strip để bảo vệ CFI.
- Nhận thức rằng việc tính toán chi tiết offset dẫn đến bùng nổ trạng thái, BPA **loại bỏ hoàn toàn biến đổi số học offset bên trong khối**.
- Mọi địa chỉ $p + \text{offset}$ trỏ vào khối $b_1$ đều được trừu tượng hóa về chung định danh khối $b_1$.
- Toàn bộ con trỏ và đích hàm trong cùng một khối được gom chung vào tập đích tiềm năng của khối đó, chuyển bài toán sang động cơ quan hệ Datalog (Soufflé).

---

## 5. Lưu ý Đối chiếu với Mã nguồn Hiện tại của Đề tài (`DE-09`)

> [!WARNING]
> Bộ giải hiện hành trong [project/src/riscv_recovery/finite_set.py](../../../project/src/riscv_recovery/finite_set.py) và [RV32IBPARecoveryPlugin.java](../../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java) là **Finite-Set Backward Evaluator** tính chính xác các phép toán số học địa chỉ trong ngưỡng hữu hạn $K=8$.
> Phần kế thừa từ mô hình khối ở hiện tại là **chốt chặn phân vùng bất biến** (`BlockMemory`): chỉ cho phép toán tử `LOAD` đọc từ phân đoạn `.rodata` không có quyền ghi (`PF_W`), và từ chối an toàn khi nạp từ RAM khả biến (`UNSAFE_MEMORY_LOAD`).
> Thuật toán chưa hiện thực hóa bước loại bỏ hoàn toàn numeric offset kiểu BPA gốc cho `BRANCHIND` (xem chi tiết ma trận thích ứng tại [project-synthesis.md](../architecture/project-synthesis.md)).
