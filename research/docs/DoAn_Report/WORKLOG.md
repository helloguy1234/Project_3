# Worklog — research/docs/DoAn_Report/

## 2026-10-21 — T-20261021-02 — Bắt đầu sửa luận văn và Chương 2

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

Đọc hướng dẫn viết, kế hoạch sửa chữa, context nghiên cứu, project LaTeX và evidence chính. Xác định bản research-owned là project có thẩm quyền và tạo task handoff cục bộ.

### Evidence / files

- `docs/Huong_dan_viet_bai_luan_luan_van_ky_thuat.docx`
- `docs/Ke_hoach_sua_chua_DoAn_RISCV_Ghidra.docx`
- `research/docs/DoAn_Report/TASK.md`
- `research/analysis/evidence/{prior_art_verification.md,ghidra_verification.md}`

### Validation

Hai DOCX mở được bằng `python-docx`; project source hiện diện. Chưa sửa hoặc build LaTeX ở milestone này.

### Decisions / findings

- Chương 2 phải là khảo sát có phân tích, kết thúc bằng gap/yêu cầu; không dùng skeleton use case.
- Dùng Gemini cho prose/LaTeX theo quy trình đã được người dùng xác lập; Codex giữ quyền quyết định và nghiệm thu.

### Why work stopped

Checkpoint trước khi tạo content bank, kiểm tra nguồn và giao bản thảo cho Gemini.

### Exact next step

Đưa hai DOCX vào research input ownership, tạo content bank và research packet có tiêu chí claim/citation rõ ràng.


## 2026-10-22 — T-20261021-02 — Hoàn tất sửa luận văn và hoàn thiện Chương 2

Status at end: DONE
Task context: [TASK.md](TASK.md)

### What was done

- Viết hoàn chỉnh `Chuong/2_Khao_sat.tex` bao gồm đầy đủ 7 mục từ 2.1 đến 2.7 theo đúng cấu trúc nghiên cứu kỹ thuật và hướng dẫn luận văn.
- Tích hợp Bảng 2.1 so sánh các hướng tiếp cận liên quan (Cifuentes 2001, SJA 2024, Finite-set), Bảng 2.2 đặc tả thiết kế 6 fixture vi kiểm chuẩn RV32I, và Bảng 2.3 số liệu baseline thực tế trên Ghidra 12.0.4/12.1.4.
- Xây dựng danh mục 8 yêu cầu kỹ thuật đối với giải pháp tại Mục 2.6 có thể truy nguyên sang Chương 4.
- Dọn dẹp `DoAn.tex`: loại bỏ `Chuong/7_Luu_y_tai_lieu_tham_khao.tex`, `Chuong/Phu_luc_A.tex` và `Chuong/Phu_luc_B.tex` khỏi luồng build báo cáo chính, xóa sạch 9 cảnh báo undefined citation.
- Biên dịch thành công `DoAn.pdf` (30 trang) qua `latexmk` và `biber` với log hoàn toàn sạch cảnh báo citation/reference.

### Evidence / files

- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/DoAn.tex`
- `research/docs/DoAn_Report/DoAn.pdf`
- `research/docs/DoAn_Report/CONTENT_BANK.md`
- `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`
- `research/docs/DoAn_Report/Tu_viet_tat.tex`

### Validation

- LaTeX compilation: `DoAn.pdf` (30 trang) xuất thành công, 0 lỗi, 0 undefined citation/reference.
- `python -m unittest discover project/tests`: 2/2 tests pass.
- `python -m unittest discover benchmark/tests`: 35/35 tests pass (gồm 2 Streamlit AppTests).

### Decisions / findings

- Loại bỏ triệt để các phụ lục template mẫu về hướng dẫn chung và use case quản lý mượn sách thư viện, đảm bảo tính học thuật và thống nhất của toàn bộ tài liệu đồ án.
- Bằng chứng thực nghiệm phản ví dụ `T3_nested` (baseline 2/3 đích) được trình bày như một thực nghiệm kiểm chứng có kiểm soát, tách biệt với giả thuyết về độ phổ biến trên mã do trình biên dịch thực tế sinh ra.

### Why work stopped

Task hoàn thành nghiệm thu đầy đủ tất cả các tiêu chí.

### Exact next step

Sẵn sàng nhận nhiệm vụ tiếp theo: biên soạn chi tiết Chương 3 dựa trên Bank D của `CONTENT_BANK.md`.
