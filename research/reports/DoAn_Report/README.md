# Báo cáo Đồ án III (IT3943): Khảo sát và Cải thiện Phục hồi Đích Nhảy Gián tiếp Nội hàm trên RISC-V trong Ghidra

Thư mục này là **bản làm việc có thẩm quyền duy nhất** (`research/reports/DoAn_Report/`) chứa toàn bộ mã nguồn LaTeX của báo cáo Đồ án III (mã học phần **IT3943**, mã lớp **767776**), phát triển từ mẫu tài liệu chuẩn của Trường Công nghệ Thông tin và Truyền thông (SOICT), Đại học Bách khoa Hà Nội.

- **Sinh viên thực hiện:** Đinh Đức Mạnh (MSSV: `20235371`, Lớp: `IT2-04 K68`)
- **Giảng viên hướng dẫn:** TS. Đỗ Công Thuần
- **Chương trình đào tạo:** Kỹ thuật Máy tính, Khoa Kỹ thuật Máy tính

---

## 1. Cấu trúc thư mục

- `DoAn.tex`: Tệp nguồn chính cho toàn bộ quyển báo cáo (sử dụng `biblatex` với backend `biber` và `subfiles`).
- `Bia.tex`, `Bia_lot.tex`: Trang bìa chính và trang bìa lót kèm dòng ký xác nhận của giảng viên hướng dẫn.
- `Danh_sach_tai_lieu_tham_khao.bib`: Cơ sở dữ liệu BibTeX chuẩn IEEE (27 tài liệu tham khảo).
- `Tu_viet_tat.tex`: Danh mục thuật ngữ và từ viết tắt chuyên ngành.
- `lstlisting.tex`: Cấu hình hiển thị mã nguồn cho gói `listings`.
- `Hinhve/`: Thư mục chứa sơ đồ và hình minh họa của báo cáo.
- `Chuong/`: Chứa phần mở đầu, 6 chương nội dung và 4 phụ lục:
  - `0_2_Loi_cam_on.tex`: Lời cảm ơn.
  - `0_3_Tom_tat_noi_dung.tex`, `0_4_Tom_tat_noi_dung_English.tex`: Tóm tắt nội dung tiếng Việt và tiếng Anh (Abstract).
  - `1_Gioi_thieu.tex`: Chương 1: Giới thiệu đề tài (đặt vấn đề, mục tiêu, phạm vi, định hướng giải pháp và bố cục báo cáo).
  - `2_Khao_sat.tex`: Chương 2: Khảo sát và phân tích yêu cầu (công trình liên quan, giải phẫu Ghidra và công cụ tiền đề, kiểm chứng phản ví dụ có kiểm soát và 8 yêu cầu kỹ thuật `YC1`--`YC8`).
  - `3_Cong_nghe.tex`: Chương 3: Nền tảng lý thuyết và công nghệ sử dụng (P-code, High P-code SSA, RV32I/RV32IC, ELF32, diễn giải trừu tượng, VSA, mô hình bộ nhớ khối và miền tập giá trị hữu hạn).
  - `4_Ket_qua_thuc_nghiem.tex`: Chương 4: Phân tích thiết kế, triển khai và đánh giá hệ thống (kiến trúc kết hợp ba chặng, giải mã bù `.text`, bộ dò biên bảng ba tầng, kiểm chứng 12 ca kiểm soát, khảo sát 324 tệp ELF32 và thực nghiệm bóc tách hai tầng đối chiếu DWARF).
  - `5_Giai_phap_dong_gop.tex`: Chương 5: Các giải pháp và đóng góp nổi bật (bốn đóng góp chính Mục 5.1--5.4 kèm Thuật toán 5.1 và Thuật toán 5.2).
  - `6_Ket_luan.tex`: Chương 6: Kết luận và hướng phát triển.
  - `Phu_luc_A.tex`: Phụ lục A: Kiến thức bổ sung về RV32I, ELF32 và hàm chuyển P-code.
  - `Phu_luc_B.tex`: Phụ lục B: Đặc tả đầy đủ 12 ca kiểm thử có kiểm soát.
  - `Phu_luc_C.tex`: Phụ lục C: Ma trận 12 cấu hình biên dịch và hướng dẫn tái lập.
  - `Phu_luc_D.tex`: Phụ lục D: Cấu trúc mã nguồn và nhật ký kiểm thử tự động.

---

## 2. Hướng dẫn biên dịch

Thực thi lệnh biên dịch từ thư mục `research/reports/DoAn_Report`:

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

## 3. Tình trạng biên soạn

- Phần mở đầu, tài liệu tham khảo (27 mục chuẩn IEEE), Chương 1 và Chương 2 đã được chuẩn hóa theo cấu trúc Đồ án III (`IT3943`).
- Đã biên dịch sạch `biber` + `latexmk -pdf -interaction=nonstopmode DoAn.tex` ra [DoAn.pdf](DoAn.pdf): **109 trang** (`1.406.296` bytes), `0` lỗi LaTeX, `0` tham chiếu/trích dẫn thiếu, `0` nhãn trùng lặp, `0` cảnh báo `fancyhdr`.
