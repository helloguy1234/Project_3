# Báo cáo & Tài liệu Luận văn LaTeX (Reports)

Thư mục này cô lập hoàn toàn hai dự án LaTeX độc lập, tách biệt khỏi các tài liệu nghiên cứu đầu vào, bằng chứng kiểm chứng và ghi chú phát triển.

---

## Các dự án con

| Thư mục | Vai trò | Trạng thái | Điểm vào chính |
|---|---|---|---|
| `DoAn_Report/` | Dự án báo cáo đồ án tốt nghiệp chính thức của sinh viên | Hoàn thiện cả 6 chương (**106 trang** `DoAn.pdf`, 0 lỗi `latexmk`) | [DoAn_Report/DoAn.tex](DoAn_Report/DoAn.tex) |
| `template/` | Mẫu báo cáo đồ án tốt nghiệp nguyên bản của Trường CNTT&TT (SOICT), ĐHBK Hà Nội | Lưu trữ tham chiếu cấu hình font, lề, bìa và phụ lục chuẩn | [template/DoAn.tex](template/DoAn.tex) |

---

## Quản lý Ngữ cảnh Đồ án

- [CONTEXT.md](../../.agents/memory/domains/research/reports/CONTEXT.md): Ngữ cảnh bền vững, cấu trúc chương và các quyết định kỹ thuật của luận văn.
- [WORKLOG.md](../../.agents/memory/domains/research/reports/WORKLOG.md): Nhật ký các mốc hoàn thiện và chỉnh sửa của báo cáo.
- Tài liệu lập kế hoạch dự thảo cũ (`CONTENT_BANK.md`, `WRITING_BRIEF.md`, `TASK.md`) được lưu trữ tại [research/archive/superseded-notes/thesis-drafting-202610/](../archive/superseded-notes/thesis-drafting-202610/).

---

## Hướng dẫn Biên dịch

Tất cả các lệnh biên dịch phải được chạy từ bên trong thư mục của dự án tương ứng:

```powershell
# Biên dịch đồ án chính thức
Push-Location research/reports/DoAn_Report
latexmk -pdf -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
Pop-Location

# Biên dịch kiểm tra template mẫu
Push-Location research/reports/template
latexmk -pdf -interaction=nonstopmode -halt-on-error -no-shell-escape DoAn.tex
Pop-Location
```

Xem chi tiết hướng dẫn tại [DoAn_Report/README.md](DoAn_Report/README.md).
