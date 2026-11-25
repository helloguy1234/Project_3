# Khảo sát Nền tảng: Phục hồi Bảng Nhảy (Jump Table) và Kỹ thuật SJA (ISSTA 2024)

> **Ghi chú nguồn:** Tài liệu khảo sát được chuẩn hóa từ ghi chú gốc `Jump Table Trong Phục Hồi Indirect Branch.md` (bản gốc đầy đủ được lưu trữ tại [research/archive/superseded-notes/Jump Table Trong Phục Hồi Indirect Branch.md](../../archive/superseded-notes/Jump%20Table%20Trong%20Ph%E1%BB%A5c%20H%E1%BB%93i%20Indirect%20Branch.md)).

---

## 1. Phân loại Rẽ nhánh Gián tiếp (Indirect Branch) trong Mã nhị phân

Trong các chương trình C/C++ biên dịch sang mã máy nhị phân, các cấu trúc rẽ nhánh gián tiếp thường xuất hiện dưới các dạng:
1. **Bảng nhảy (`switch-case`):** Dạng phổ biến nhất của nhảy nội hàm (`BRANCHIND`), tối ưu hóa việc phân nhánh theo biến trạng thái.
2. **Con trỏ hàm (Function Pointers):** Lời gọi callback, bảng điều phối hàm (thường là `CALLIND`).
3. **Gọi phương thức ảo (Virtual Function Calls):** Thông qua bảng phương thức ảo (`vtable`) trong lập trình hướng đối tượng.
4. **Tối ưu hóa gọi đuôi (Tail-Call Optimization):** Lệnh gọi hàm ở vị trí cuối được thay bằng `jr reg` (trên RV32I, `jalr x0, reg, 0` được Ghidra SLEIGH nâng thành `BRANCHIND` dù ngữ nghĩa là gọi hàm).
5. **Bảng xử lý ngoại lệ (Exception Handling):** Bảng dispatch cho các khối `try-catch`.

---

## 2. Cấu trúc Bảng nhảy và Ba Bài toán con

Địa chỉ đích ($TA$) của một lệnh nhảy gián tiếp qua bảng nhảy được tính theo công thức tổng quát:
$$TA = \text{Base} + (\text{Index} \times \text{Scale})$$

Để phục hồi chính xác, bộ phân tích tĩnh cần giải quyết ba bài toán con:
1. **Theo dõi Cấu trúc Biểu thức (Structural Tracking):** Bóc tách các thành phần $\text{Base}$, $\text{Index}$, và $\text{Scale}$ từ dòng dữ liệu def-use mà không bị ảnh hưởng bởi biến đổi tối ưu hóa của trình biên dịch.
2. **Phân tích Ranh giới (Bounds Analysis):** Xác định cận trên và cận dưới của biến $\text{Index}$ thông qua các lệnh kiểm tra điều kiện (guard checks) trước điểm nhảy.
3. **Phân giải Mục tiêu (Target Resolution):** Truy xuất các địa chỉ hợp lệ từ bảng dữ liệu trong bộ nhớ chỉ đọc và gán các cạnh đích vào Đồ thị Luồng điều khiển (CFG).

---

## 3. Tổng quan Kỹ thuật SJA (ISSTA 2024)

*Tham khảo chính:* H. Nguyen, S. Priyadarshan, and R. Sekar, *"Scalable, Sound, and Accurate Jump Table Analysis"*, in Proceedings of the 33rd ACM SIGSOFT International Symposium on Software Testing and Analysis (ISSTA '24), Vienna, Austria, Sep. 2024, pp. 541–552.

**Các cải tiến kiến trúc của SJA:**
- **Miền trừu tượng Cấu trúc (Abstract Domain D):** Thay vì tính toán giá trị số cụ thể hoặc mở rộng ra $\top$, SJA lưu trữ biểu thức dưới dạng cây cú pháp đại số (AST), duy trì quan hệ cấu trúc giữa các biến.
- **Lớp tương đương (Equivalence Classes):** Gom các biến/thanh ghi có cùng giá trị trên các nhánh thực thi vào cùng một lớp.
- **Lan truyền Ràng buộc Hai chiều (Bidirectional Constraint Propagation):** Khi tìm thấy lệnh kiểm tra cận (ví dụ `bltu a0, 5`), giới hạn được lan truyền đồng thời cho mọi biến thuộc cùng lớp tương đương với độ phức tạp $O(1)$.
- **Lặp điểm cố định (Fixpoint Iteration):** Đan xen quá trình khám phá mã (code discovery) và giải bài toán nhảy gián tiếp cho đến khi toàn bộ CFG hội tụ.

---

## 4. Tài liệu Tham khảo Liên quan

1. H. Nguyen, S. Priyadarshan, and R. Sekar, "Scalable, Sound, and Accurate Jump Table Analysis," in *ISSTA '24*, pp. 541–552, 2024.
2. G. Balakrishnan and T. W. Reps, "Analyzing Memory Accesses in x86 Executables," in *CC '04*, pp. 5–23, 2004.
3. C. Cifuentes and M. Van Emmerik, "Recovery of Jump Table Destinations Through Static Program Analysis," in *WCRE '01*, pp. 33–42, 2001.
4. M. Santra et al., "iResolveX: Multi-Layered Indirect Call Resolution via Static Reasoning and Learning-Augmented Refinement," *arXiv:2601.17888*, 2026.
