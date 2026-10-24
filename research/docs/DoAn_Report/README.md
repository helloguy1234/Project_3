# Báo cáo Đồ án Tốt nghiệp LaTeX: Khảo sát và Cải thiện Phục hồi Đích Nhảy Gián tiếp Cục bộ trên RISC-V bằng Phân tích Tập Giá trị Hữu hạn

Thư mục này là **bản làm việc có thẩm quyền duy nhất** (`research/docs/DoAn_Report/`) chứa toàn bộ mã nguồn LaTeX của đồ án tốt nghiệp, được phát triển từ mẫu tài liệu chuẩn của SOICT (`research/docs/template/`), duy trì các cấu hình định dạng trang, phông chữ Times New Roman, cỡ chữ 13pt, lề và khoảng cách dòng chuẩn của template.

---

## 1. Cấu trúc thư mục

- `DoAn.tex`: Tệp nguồn chính cho toàn bộ quyển đồ án tốt nghiệp (sử dụng gói `biblatex` với backend `biber`).
- `Chuong_1.tex`: Tệp nguồn xem trước độc lập cho Chương 1.
- `CONTENT_BANK.md`: Kho lưu trữ nội bộ (Banks A--F) chứa toàn bộ các đoạn văn kỹ thuật, dữ liệu thực nghiệm và chỉ dẫn nguồn được rút ra từ Chương 1 để tái sử dụng ở các chương tiếp theo.
- `Chuong/`: Chứa các tệp chương nội dung, phần đầu và phụ lục:
  - `1_Gioi_thieu.tex`: Nội dung Chương 1 đã được tái cấu trúc theo đúng vai trò chương mở đầu (bài toán, khoảng trống, mục tiêu, phạm vi, định hướng tổng quan và bố cục mới).
  - `2_Khao_sat.tex`: Khung giàn giáo (scaffold) các mục 2.1--2.7 với lời dẫn mở/kết chương và các chú thích định hướng chi tiết, chờ triển khai ở Phase 2.
  - `3_Cong_nghe.tex` đến `6_Ket_luan.tex`: Các khung dàn ý nghiên cứu kỹ thuật chuẩn hóa (thay thế hoàn toàn khung use case/phần mềm ứng dụng cũ), kèm lời dẫn mở/kết chương và các mục TODO truy nguyên sang thiết kế.
  - `0_2_Loi_cam_on.tex`, `0_3_Tom_tat_noi_dung.tex`, `0_4_Tom_tat_noi_dung_English.tex`: Các phần đầu mẫu từ template (giữ nguyên cho đến khi kết quả kỹ thuật ổn định).
  - `Phu_luc_A.tex`, `Phu_luc_B.tex`: Các phụ lục hướng dẫn và mẫu của template.
- `Bia.tex`, `Bia_lot.tex`: Bìa chính và bìa lót của đồ án (duy trì các trường giữ chỗ minh bạch).
- `Danh_sach_tai_lieu_tham_khao.bib`: Tệp cơ sở dữ liệu BibTeX đã được làm sạch, chỉ giữ lại các tài liệu nghiên cứu thực sự được trích dẫn trong đề tài.
- `lstlisting.tex`: Cấu hình hiển thị mã nguồn cho gói `listings`.
- `Tu_viet_tat.tex`: Danh mục các thuật ngữ và từ viết tắt liên quan trực tiếp đến đề tài (CFG, ISA, ELF, SSA, IR, VSA, RV32I, P-code).
- `Hinhve/`: Thư mục chứa hình ảnh minh họa.

---

## 2. Hướng dẫn biên dịch (Build Instructions)

Tất cả các lệnh biên dịch phải được thực thi từ thư mục làm việc có thẩm quyền: `research/docs/DoAn_Report`.

### Yêu cầu môi trường
- Hệ thống TeX Live đã được cài đặt (bao gồm `pdflatex`, `biber`, `latexmk`).
- Không yêu cầu tham số `-shell-escape` và không cần cài đặt thêm gói ngoài TeX Live chuẩn.

### Biên dịch bản xem trước Chương 1 (`Chuong_1.pdf`)

Sử dụng `latexmk`:
```powershell
latexmk -pdf -interaction=nonstopmode -halt-on-error -no-shell-escape Chuong_1.tex
```

Hoặc biên dịch thủ công tuần tự:
```powershell
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape Chuong_1.tex
biber Chuong_1
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape Chuong_1.tex
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape Chuong_1.tex
```

### Biên dịch toàn bộ đồ án (`DoAn.pdf`)

Sử dụng `latexmk`:
```powershell
latexmk -pdf -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
```

Hoặc biên dịch thủ công tuần tự:
```powershell
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
biber DoAn
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
```

---

## 3. Các chỉnh sửa kỹ thuật so với template gốc

1. **Chuyển backend sang `biber`**: Cả `DoAn.tex` và `Chuong_1.tex` sử dụng `backend=biber` cho gói `biblatex`.
2. **Bổ sung tệp `lstlisting.tex`**: Tệp cấu hình listings được đưa vào để đảm bảo `\input{lstlisting}` biên dịch trơn tru.
3. **Thêm gói `outlines`**: Hỗ trợ môi trường phân cấp trong các phụ lục hướng dẫn.
4. **Điều chỉnh `\headheight`**: Tăng lên `18pt` theo khuyến nghị của gói `fancyhdr` cho font chữ 13pt.
5. **Dọn sạch BibTeX**: Loại bỏ hoàn toàn các mục tham khảo mẫu không liên quan (WordNet, HTTP, IoT, SDN, giáo trình mạng) và chuẩn hóa thông tin các công bố học thuật chính của đề tài.
6. **Chuẩn hóa danh mục viết tắt**: Thay thế các từ viết tắt ví dụ bằng 8 thuật ngữ trọng tâm của đề tài.

---

## 4. Tình trạng nội dung và các giai đoạn tiếp theo

- **Chương 1 (Đã tái cấu trúc - Phase 1)**: Đã hoàn thiện theo đúng vai trò giới thiệu tổng quan; các nội dung phân tích sâu về thuật toán, thông số kỹ thuật ($K=8$, node budget), và số liệu đối chứng chi tiết (2/3 so với 3/3 trên `T3_nested`) đã được chuyển giao an toàn vào `CONTENT_BANK.md`.
- **Chương 2 (Khung giàn giáo - Scaffold)**: Đã thiết lập tiêu đề các mục 2.1--2.7 và các khối chú thích định hướng; sẵn sàng để thực hiện biên soạn toàn diện trong Phase 2.
- **Chương 3--6 (Dàn ý chuẩn hóa - Outlines)**: Đã loại bỏ hoàn toàn khung use case/phần mềm ứng dụng của template, thay thế bằng khung mục lục nghiên cứu kỹ thuật theo kế hoạch sửa chữa, có đoạn mở/kết chương và các mục TODO có tính truy nguyên.
- **Phần đầu và thông tin hành chính (Chưa hoàn thiện)**: Các phần tóm tắt, lời cảm ơn và thông tin tác giả/GVHD trên trang bìa tiếp tục giữ placeholder minh bạch cho đến khi có dữ liệu chính thức từ Nhà trường.
