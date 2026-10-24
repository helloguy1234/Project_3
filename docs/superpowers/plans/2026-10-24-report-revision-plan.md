# Kế Hoạch Chỉnh Sửa & Hoàn Thiện Báo Cáo Luận Văn (Chương 2 & Chương 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hoàn thiện toàn diện nội dung học thuật của Báo cáo Luận văn tại `research/docs/DoAn_Report/`: cập nhật Chương 2 với lý thuyết BPA / Mô hình bộ nhớ khối, phân tích sâu mã nguồn Ghidra `jumptable.cc` và đưa luận điểm 3 mảnh ghép "Bức tranh thực tế" vào Mục 2.6; đồng thời biên soạn toàn bộ 8 mục của Chương 3 (Nền tảng Lý thuyết & Công nghệ) từ `CONTENT_BANK.md`.

**Architecture:** Tiếp cận theo phương pháp phân tầng: (1) Cập nhật kho trích dẫn BibTeX; (2) Tinh chỉnh Chương 2 (khảo sát & bài toán thực tế); (3) Biên soạn hoàn chỉnh Chương 3 (nền tảng công nghệ và toán học mô hình khối High P-code SSA); (4) Biên dịch nghiệm thu `DoAn.pdf` qua `latexmk` đạt chuẩn 0 lỗi.

**Tech Stack:** LaTeX (subfiles, biblatex/biber, hyperref, booktabs, amsmath), latexmk, TeX Live 2026.

**Spec:** [`research/docs/DoAn_Report/WRITING_BRIEF.md`](file:///d:/BT/Project_3/research/docs/DoAn_Report/WRITING_BRIEF.md), [`research/docs/DoAn_Report/CONTENT_BANK.md`](file:///d:/BT/Project_3/research/docs/DoAn_Report/CONTENT_BANK.md), và [`TASK.md`](file:///d:/BT/Project_3/TASK.md).

## Global Constraints

- Tuân thủ cấu trúc subfiles của template `DoAn.tex` (mỗi chương dùng `\documentclass[../DoAn.tex]{subfiles}`).
- Giữ nguyên toàn bộ macro, format và gói lệnh hiện có; không thêm gói lệnh ngoài gây xung đột.
- Mọi nhận định kỹ thuật phải thuộc các mức xác thực chuẩn: Source fact (mã nguồn Ghidra `input_2.txt`), Experiment fact (`baseline_results.json`), hoặc Literature fact (BPA NDSS 2021, CompCert JAR 2008).
- Không tự ý sinh số liệu benchmark giả mạo; giữ vững ground truth của 6 microbenchmark fixture RV32I.
- Biên dịch cuối cùng bằng `latexmk` phải đạt 0 error, 0 undefined citation, 0 undefined reference.

## Review Focus

1. Bảng trích dẫn BibTeX không có khóa trùng hoặc sai cú pháp khiến biber bị lỗi.
2. Mục 2.6 giải quyết trọn vẹn câu hỏi "Bức tranh thực tế" qua 3 mảnh ghép: nguồn gốc trong mã FSM/parser thực tế, thảm họa decompile hạ cấp `CALLIND`, và nguy cơ an ninh CFI/RPA đối với vi điều khiển RV32I.
3. Mục 3.7 xây dựng mô hình toán học rõ ràng cho Block Memory Model trên High P-code SSA (định nghĩa miền trừu tượng, phép hợp $\phi$, và truy xuất khối tĩnh không phụ thuộc numeric offset).
4. Các nhãn tham chiếu chéo (`\label`, `\ref`, `\cite`) phải nhất quán giữa Chương 2 và Chương 3.
5. Số trang và ngắt dòng trong PDF không bị lỗi tràn lề (`Overfull \hbox`).

---

## Danh Mục Công Việc Triển Khai

### Task 1: Cập nhật Tài liệu tham khảo BibTeX (`Danh_sach_tai_lieu_tham_khao.bib`)

**Files:**
- Modify: `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`

- [ ] **Step 1:** Mở file `Danh_sach_tai_lieu_tham_khao.bib`.
- [ ] **Step 2:** Thêm mục trích dẫn cho nghiên cứu BPA (NDSS 2021):
  ```bibtex
  @inproceedings{bpa2021ndss,
    author    = {Kim, Sun Hyoung and Lee, Hyoung Choon and Kim, Yonghwi and Kim, Heejo},
    title     = {Refining Indirect Call Targets at the Binary Level},
    booktitle = {Proceedings of the 28th Annual Network and Distributed System Security Symposium (NDSS 2021)},
    year      = {2021},
    month     = {feb},
    doi       = {10.14722/ndss.2021.24036}
  }
  ```
- [ ] **Step 3:** Thêm mục trích dẫn cho Mô hình bộ nhớ khối CompCert (Leroy & Blazy, JAR 2008):
  ```bibtex
  @article{leroy2008compcert,
    author    = {Leroy, Xavier and Blazy, Sandrine},
    title     = {Formal Verification of a C Compiler Front-End},
    journal   = {Journal of Automated Reasoning},
    volume    = {41},
    number    = {3--4},
    pages     = {231--275},
    year      = {2008},
    doi       = {10.1007/s10817-008-9106-1}
  }
  ```
- [ ] **Step 4:** Kiểm tra cú pháp bibtex bằng biber/python để đảm bảo không có lỗi parsing.

---

### Task 2: Cập nhật & Nâng cấp Chương 2 (`Chuong/2_Khao_sat.tex`)

**Files:**
- Modify: `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`

- [ ] **Step 1: Cập nhật Mục 2.2 (Nghiên cứu liên quan):**
  - Đưa phân tích phương pháp **Block-based Points-to Analysis (BPA - NDSS 2021)** vào văn bản: giải thích nguyên lý loại bỏ theo dõi *numeric offset* và gom nhóm con trỏ hàm theo memory block.
  - Phân tích nguyên nhân Value-Set Analysis (VSA) truyền thống thất bại: phép mở rộng (widening) trong vòng lặp làm bùng nổ khoảng giá trị thành $[-\infty, +\infty]$, gây ra *target explosion*.
  - Cập nhật Bảng~\ref{tab:related_work} (Bảng đối chuẩn): Bổ sung dòng đối sánh cho BPA (phạm vi, biểu diễn giá trị, tính an toàn, độ phức tạp) để làm nổi bật vị trí nghiên cứu của đồ án.

- [ ] **Step 2: Cập nhật Mục 2.3 & 2.5 (Phân tích mã nguồn Ghidra Decompiler):**
  - Trích xuất dữ liệu audit từ `research/analysis/evidence/input_2.txt` đưa vào Mục 2.3:
    - Phân tích hàm `JumpBasic2::recoverModel`: chỉ ra điều kiện cứng ép buộc nút $\phi$ chỉ được có tối đa 2 đầu vào (`numInput() == 2`).
    - Phân tích cơ chế `CircleRange`: khi gặp rẽ nhánh lồng nhau hoặc đa đường đi, miền khoảng bị xoay vòng và bùng nổ, decompiler phát sinh cảnh báo *"Too many branches"*.
  - Trong Mục 2.5: Đối chiếu trực tiếp nguyên nhân mã nguồn này với kết quả thực nghiệm thất bại trên fixture `T3_nested` (2/3 đích) và ca kiểm chứng `S3_nested_assembled` trong WSL.

- [ ] **Step 3: Soạn thảo toàn diện Mục 2.6 (Bức tranh thực tế & Giá trị của việc giải quyết gap):**
  - Cấu trúc Mục 2.6 thành 3 mảnh ghép thực tế hoàn chỉnh:
    1. *Mảnh ghép 1 (Mã nguồn thực tế):* Các máy trạng thái FSM (parser giao thức mạng, event loop RTOS trên vi điều khiển RV32I) với cấu trúc `switch-case` lồng nhau $\rightarrow$ Compiler tối ưu gom cụm tạo ra phi-node lồng nhau.
    2. *Mảnh ghép 2 (Thảm họa decompile trong mắt kỹ sư dịch ngược):* Ghidra hạ cấp `BRANCHIND` thành `CALLIND`, cắt đứt ranh giới hàm, biến các nhánh hợp lệ thành "hàm con mồ côi" (`sub_10060()`), phá hủy luồng biến cục bộ.
    3. *Mảnh ghép 3 (Hệ lụy đối với an ninh nhị phân & CFI):* Gãy đồ thị CFG làm sai lệch tập target kiểm tra của Control-Flow Integrity (gây báo động giả làm tê liệt hệ thống, hoặc bỏ lọt lỗ hổng bảo mật nằm sâu trong nhánh mã).
  - Trình bày bảng so sánh đối soát trực quan: *Trước khi giải quyết (Ghidra gốc)* vs *Sau khi giải quyết (BPA / Block Model)*.

---

### Task 3: Biên soạn Hoàn chỉnh Chương 3 (`Chuong/3_Cong_nghe.tex`)

**Files:**
- Modify: `research/docs/DoAn_Report/Chuong/3_Cong_nghe.tex`

- [ ] **Step 1: Biên soạn Mục 3.1 & 3.2 (Phân tích nhị phân, CFG & Indirect Control Flow):**
  - Mục 3.1: Định nghĩa hình thức đồ thị dòng điều khiển $\text{CFG} = (V, E)$, cấu trúc khối cơ bản (Basic Block), và tác động lan truyền khi CFG bị thiếu cạnh (unreachable code giả mạo, sai lệch thứ tự topo).
  - Mục 3.2: Phân loại dòng điều khiển gián tiếp (indirect call, indirect jump, return), cơ chế sinh mã bảng nhảy từ compiler (bảng địa chỉ tuyệt đối, bảng offset tương đối).

- [ ] **Step 2: Biên soạn Mục 3.3 & 3.4 (Kiến trúc RV32I & Định dạng ELF32):**
  - Kế thừa từ Bank D (Item D.1):
    - Mục 3.3: Tập 32 thanh ghi RV32I, định dạng lệnh I-type của `jalr rd, offset(rs1)`, trường hợp `rd = x0` (nhảy gián tiếp tuyệt đối không lưu vết), chuỗi lệnh nạp địa chỉ 32-bit (`lui`/`auipc` kết hợp `addi`).
    - Mục 3.4: Cấu trúc tệp ELF32 (ELF Header, Program/Section Header Tables, ánh xạ VMA, Symbol Table).

- [ ] **Step 3: Biên soạn Mục 3.5 & 3.6 (Ghidra P-code, High P-code SSA & MULTIEQUAL):**
  - Kế thừa từ Bank D (Item D.2):
    - Mục 3.5: Cấu trúc Varnode (`AddressSpace`, `offset`, `size`), nhóm toán tử `PcodeOp`, ngữ nghĩa toán tử `BRANCHIND`.
    - Mục 3.6: Dạng gán tĩnh đơn (SSA), vai trò của toán tử $\phi$ (`MULTIEQUAL`), đồ thị quan hệ định nghĩa -- sử dụng (def-use graph) trên High P-code.

- [ ] **Step 4: Biên soạn Mục 3.7 (Cơ sở toán học của Mô hình Bộ nhớ Khối & Phân tích Con trỏ theo Khối - BPA):**
  - Thiết lập cơ sở lý thuyết toán học:
    - Kế thừa Mô hình bộ nhớ khối (Block Memory Model của CompCert - Leroy & Blazy 2008): Bộ nhớ được chia thành các khối rời rạc $b \in \mathcal{B}$. Địa chỉ con trỏ được biểu diễn dưới dạng cặp $(b, \delta)$.
    - Ứng dụng nguyên lý BPA (NDSS 2021): Loại bỏ việc theo dõi numeric offset $\delta$ trong quá trình phân tích con trỏ mã hàm; mỗi block bộ nhớ chứa mã lệnh hoặc bảng nhảy tĩnh (`.rodata`) được trừu tượng hóa thành một tập hữu hạn các con trỏ hàm khả dĩ $P_b = \{t_1, t_2, \ldots, t_m\}$.
    - Ánh xạ lên High P-code SSA của Ghidra:
      - Tại điểm gán / hằng số: $\mathcal{V}(c) = \{c\}$.
      - Tại toán tử số học: $\mathcal{V}(v \oplus c) = \{x \oplus c \mid x \in \mathcal{V}(v)\}$.
      - Tại nút $\phi$ (`MULTIEQUAL`): $\mathcal{V}(\phi(v_1, \ldots, v_n)) = \bigcup_{i=1}^n \mathcal{V}(v_i)$ với điều kiện chặn kích thước $|\mathcal{V}| \le K$ ($K=8$).
      - Tại toán tử `LOAD` trên khối nhớ tĩnh `.rodata`: Truy xuất trực tiếp tập con trỏ hợp lệ từ block bộ nhớ đã xác định.
    - So sánh với miền khoảng `CircleRange` của Ghidra để khẳng định tính ưu việt về độ chính xác và khả năng chặn đứng bùng nổ trạng thái.

- [ ] **Step 5: Biên soạn Mục 3.8 (Kết chương):**
  - Tổng kết 4 trụ cột lý thuyết: RV32I, High P-code SSA, toán tử MULTIEQUAL, và Mô hình bộ nhớ khối BPA. Chuyển tiếp mạch văn sang Chương 4.

---

### Task 4: Kiểm Chứng Biên Dịch LaTeX & Nghiệm Thu PDF

**Files:**
- Test / Build: `research/docs/DoAn_Report/DoAn.tex`

- [ ] **Step 1:** Chạy `latexmk -pdf -interaction=nonstopmode DoAn.tex` trong thư mục `research/docs/DoAn_Report/`.
- [ ] **Step 2:** Kiểm tra output log đảm bảo:
  - 0 Errors.
  - 0 undefined citations.
  - 0 undefined references.
- [ ] **Step 3:** Kiểm tra tệp xuất bản `DoAn.pdf` (số trang, ngắt dòng, bảng biểu, công thức toán).

---

### Task 5: Đồng Bộ Hóa Hệ Thống Context Theo Quy Chuẩn `AGENTS.md`

**Files:**
- Modify: `TASK.md`, `CONTEXT.md`, `WORKLOG.md`

- [ ] **Step 1:** Cập nhật `TASK.md` phản ánh tiến độ hoàn thành các mục của Báo cáo trong Giai đoạn 1 và 2.
- [ ] **Step 2:** Ghi nhận milestone hoàn tất chỉnh sửa báo cáo vào `WORKLOG.md`.
