# Báo cáo Đồ án Tốt nghiệp LaTeX: Khảo sát và Cải thiện Phục hồi Đích Nhảy Gián tiếp Cục bộ trên RISC-V bằng Phân tích Tập Giá trị Hữu hạn

Thư mục này chứa mã nguồn LaTeX của đồ án tốt nghiệp, được sao chép và phát triển từ mẫu tài liệu của Nhà trường (`docs/template/`), duy trì các cấu hình định dạng trang, phông chữ, cỡ chữ (13pt), lề và khoảng cách dòng của template gốc.

---

## 1. Cấu trúc thư mục

- `DoAn.tex`: Tệp nguồn chính cho toàn bộ quyển đồ án tốt nghiệp (sử dụng gói `biblatex` với backend `biber`).
- `Chuong_1.tex`: Tệp nguồn xem trước độc lập cho Chương 1 (gồm nội dung Chương 1 và danh mục tài liệu tham khảo được trích dẫn).
- `Chuong/1_Gioi_thieu.tex`: Nội dung hoàn chỉnh của Chương 1 được viết mới theo đúng dữ kiện và phạm vi của đề tài.
- `Chuong/`: Chứa các tệp chương 2--6, tóm tắt, lời cảm ơn và phụ lục:
  - `0_2_Loi_cam_on.tex`, `0_3_Tom_tat_noi_dung.tex`, `0_4_Tom_tat_noi_dung_English.tex`: Các phần mở đầu mẫu từ template.
  - `2_Khao_sat.tex` đến `6_Ket_luan.tex`: Các chương nội dung mẫu chưa biên soạn (chỉ sửa các lỗi tham chiếu kỹ thuật của template).
  - `Phu_luc_A.tex`, `Phu_luc_B.tex`: Các phụ lục hướng dẫn và mẫu use case từ template.
- `Bia.tex`, `Bia_lot.tex`: Bìa chính và bìa lót của đồ án (đã cập nhật tên đề tài định hướng và các trường giữ chỗ minh bạch).
- `Danh_sach_tai_lieu_tham_khao.bib`: Tệp cơ sở dữ liệu BibTeX chứa các nguồn trích dẫn học thuật của Chương 1 và các mục mẫu của template.
- `lstlisting.tex`: Tệp cấu hình định dạng hiển thị mã nguồn cho gói `listings`.
- `Tu_viet_tat.tex`: Khai báo danh mục thuật ngữ và từ viết tắt.
- `Hinhve/`: Thư mục chứa hình ảnh minh họa của báo cáo và phụ lục.

---

## 2. Hướng dẫn biên dịch (Build Instructions)

Tất cả các lệnh biên dịch phải được thực thi từ thư mục làm việc: `docs/DoAn_Report`.

### Yêu cầu môi trường
- Hệ thống TeX Live đã được cài đặt (bao gồm `pdflatex`, `biber`, `latexmk`).
- Không yêu cầu tham số `-shell-escape` và không cần cài đặt thêm gói ngoài TeX Live.

### Biên dịch bản xem trước Chương 1 (`Chuong_1.pdf`)

Sử dụng `latexmk` (tự động gọi `biber` và xử lý cross-references):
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

Kết quả: Tệp `Chuong_1.pdf` gồm 6 trang (5 trang thân nội dung Chương 1 và 1 trang tài liệu tham khảo).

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

Các chỉnh sửa kỹ thuật được thực hiện tối thiểu trong bản sao để đảm bảo dự án biên dịch thành công mà không làm thay đổi định dạng trường:
1. **Chuyển backend sang `biber`**: Cả `DoAn.tex` và `Chuong_1.tex` sử dụng `backend=biber` cho gói `biblatex`, giải quyết triệt để cảnh báo rerun cite-order của backend cũ.
2. **Bổ sung tệp `lstlisting.tex`**: Template gốc include `lstlisting` trong preamble nhưng thiếu tệp này trong thư mục; tệp đã được tạo và chuyển thành `\input{lstlisting}`.
3. **Thêm gói `outlines`**: `Phu_luc_A.tex` sử dụng môi trường `\begin{outline} ... \end{outline}` nhưng preamble gốc chưa nạp gói; đã thêm `\usepackage{outlines}` vào `DoAn.tex` và `Chuong_1.tex`.
4. **Điều chỉnh `\headheight`**: Tăng từ `10pt` lên `18pt` theo khuyến nghị của gói `fancyhdr` đối với cỡ chữ `13pt`.
5. **Sửa lỗi tham chiếu mẫu trong template**:
   - `Chuong/4_Ket_qua_thuc_nghiem.tex`: Đồng bộ nhãn `\label{table:my_label}` với lời gọi `\ref{table:my_label}` (gốc dùng sai `fig:my_label`).
   - `Chuong/Phu_luc_A.tex`: Đổi nhãn trùng `fig:Bia` của hình ảnh gáy bìa thành `\label{fig:GayBia}` và cập nhật tham chiếu `Hình~\ref{fig:GayBia}`.
6. **Cập nhật BibTeX**:
   - Bổ sung các mục trích dẫn chính xác của Chương 1: Cifuentes (2001), SJA ISSTA (2024, tác giả Huan Nguyen, Soumyakant Priyadarshan, R. Sekar, trang 541--552), chuẩn RISC-V RV32I (2024), Ghidra (NSA), Eva manual (2020), NEAT SAS (2026), báo cáo kiểm chứng nội bộ (2026).
   - Sử dụng ngoặc nhọn `{...}` trong tiêu đề BibTeX để bảo vệ viết hoa tên riêng và từ viết tắt (`{RISC-V}`, `{NEAT}`, `{Frama-C}`, `{Eva}`, `{Ghidra}`, v.v.).
   - Hai entry bổ trợ cho ví dụ phụ lục (`ashton2009internet`, `scott2013sdn`) đã được đối chiếu với các nguồn chính thức (bài viết tác giả trên RFID Journal và hồ sơ nghiên cứu chính thức của trường tác giả) để đảm bảo không bịa thông tin xuất bản.

---

## 4. Tình trạng nội dung và thông tin còn thiếu

- **Nội dung đã hoàn thiện**: Duy nhất Chương 1 (`Chuong/1_Gioi_thieu.tex`) đã được biên soạn hoàn chỉnh theo đúng dữ kiện kỹ thuật và các kết quả kiểm chứng thực nghiệm của đề tài.
- **Nội dung mẫu chưa biên soạn**: Các phần mở đầu (lời cảm ơn, tóm tắt tiếng Việt và tiếng Anh), các chương 2--6, và các phụ lục hiện vẫn giữ nguyên nội dung hướng dẫn của template trường. Việc sửa các nhãn kỹ thuật nêu trên hoàn toàn phục vụ biên dịch sạch, không đồng nghĩa với việc các chương đó đã được hoàn thiện nội dung.
- **Thông tin hành chính còn thiếu**: Đồ án hiện sử dụng các placeholder minh bạch (như `[Họ và tên sinh viên]`, `[Email sinh viên]`, `[Chương trình đào tạo]`, `[Họ và tên GVHD]`, `[Khoa / Bộ môn chuyên môn]`, `[Năm nộp]`). Cần cập nhật các thông tin chính thức này khi có quyết định giao đề tài và thông tin hành chính chính thức từ Nhà trường.
