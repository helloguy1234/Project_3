# Báo cáo Đồ án Tốt nghiệp LaTeX: Khảo sát và Cải thiện Phục hồi Đích Nhảy Gián tiếp Cục bộ trên RISC-V bằng Phân tích Tập Giá trị Hữu hạn

Thư mục này là **bản làm việc có thẩm quyền duy nhất** (`research/reports/DoAn_Report/`) chứa toàn bộ mã nguồn LaTeX của đồ án tốt nghiệp, được phát triển từ mẫu tài liệu chuẩn của SOICT (`research/reports/template/`), duy trì các cấu hình định dạng trang, phông chữ Times New Roman, cỡ chữ 13pt, lề và khoảng cách dòng chuẩn của template.

---

## 1. Cấu trúc thư mục

- `DoAn.tex`: Tệp nguồn chính cho toàn bộ quyển đồ án tốt nghiệp (sử dụng gói `biblatex` với backend `biber`).
- `DoAn.pdf`: Bản PDF xuất chính thức (**106 trang**, 0 lỗi biên dịch `latexmk`).
- `Chuong/`: Chứa các tệp chương nội dung và phần mở đầu:
  - `0_2_Loi_cam_on.tex`: Lời cảm ơn.
  - `0_3_Tom_tat_noi_dung.tex`, `0_4_Tom_tat_noi_dung_English.tex`: Bản tóm tắt học thuật tiếng Việt và tiếng Anh 4 phần chuẩn SoICT.
  - `1_Gioi_thieu.tex`: Chương 1 — Mở đầu (bài toán, khoảng trống, mục tiêu, phạm vi và bố cục).
  - `2_Khao_sat.tex`: Chương 2 — Khảo sát hiện trạng và phân tích bài toán (bảng đối chuẩn related work, 6 fixture vi kiểm chuẩn, baseline Ghidra và 8 yêu cầu kỹ thuật).
  - `3_Cong_nghe.tex`: Chương 3 — Cơ sở lý thuyết và công nghệ (VSA, BPA, High P-code SSA, finite set và phân vùng bộ nhớ).
  - `4_Ket_qua_thuc_nghiem.tex`: Chương 4 — Thiết kế và hiện thực giải pháp (Finite-Set Backward Evaluator trên Python và Ghidra Java Script).
  - `5_Giai_phap_dong_gop.tex`: Chương 5 — Đánh giá thực nghiệm và kết quả (kết quả 12 ca kiểm thử, 100% recall và 100% goal achievement).
  - `6_Ket_luan.tex`: Chương 6 — Kết luận và hướng phát triển (đóng góp, hạn chế, hướng tích hợp `AutoAnalysisManager` và khảo sát corpus).
- `Bia.tex`, `Bia_lot.tex`: Bìa chính và bìa lót của đồ án (duy trì cấu trúc trang bìa chuẩn; các trường thông tin cá nhân sẽ điền chính thức trước đợt bảo vệ).
- `Danh_sach_tai_lieu_tham_khao.bib`: Tệp cơ sở dữ liệu BibTeX đã được làm sạch, chứa các công bố khoa học thực sự được trích dẫn trong đề tài.
- `lstlisting.tex`: Cấu hình hiển thị mã nguồn cho gói `listings`.
- `Tu_viet_tat.tex`: Danh mục các thuật ngữ và từ viết tắt trọng tâm của đề tài (CFG, ISA, ELF, SSA, IR, VSA, RV32I, P-code).
- `Hinhve/`: Thư mục chứa hình ảnh minh họa cho báo cáo.

---

## 2. Hướng dẫn biên dịch (Build Instructions)

Tất cả các lệnh biên dịch phải được thực thi từ thư mục: `research/reports/DoAn_Report`.

### Yêu cầu môi trường
- Hệ thống TeX Live đã được cài đặt (`pdflatex`, `biber`, `latexmk`).
- Không yêu cầu tham số `-shell-escape`.

### Lệnh biên dịch chuẩn

Sử dụng `latexmk`:
```powershell
latexmk -pdf -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
```

Dọn tệp trung gian sau biên dịch:
```powershell
latexmk -c
```

Hoặc biên dịch thủ công tuần tự:
```powershell
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
biber DoAn
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
```

---

## 3. Tình trạng nội dung

- Toàn bộ **6 chương** đã hoàn thiện nội dung, biên dịch thành công ra tệp `DoAn.pdf` (106 trang).
- Đã giải quyết `CRIT-02` (xóa toàn bộ placeholder mẫu `[...]`, `<...>`, cập nhật tóm tắt và lời cảm ơn) và `INFO-01` (đồng bộ mô tả plugin `GhidraScript` độc lập).
- Ngữ cảnh quản lý và lịch sử biên soạn: xem [CONTEXT.md](../../../.agents/memory/domains/research/reports/CONTEXT.md) và [WORKLOG.md](../../../.agents/memory/domains/research/reports/WORKLOG.md).
