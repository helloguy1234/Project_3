# Worklog — research/

## 2026-10-21 — T-20261021-01 — Bootstrap research context

Status at end: IN_PROGRESS
Task context: [../TASK.md](../TASK.md)

### What was done

Ghi lại ownership của evidence/report, mức hoàn thiện của thesis và các ràng buộc về truth discipline. Không sửa LaTeX hoặc primary evidence.

### Evidence / files

- `research/CONTEXT.md`
- `research/analysis/evidence/README.md`
- `research/validation/benchmark-manager-v1.1/README.md`
- `research/docs/DoAn_Report/Chuong/1_Gioi_thieu.tex`

### Validation

Preservation checker sẽ được chạy ở checkpoint hoàn tất. Không yêu cầu rebuild LaTeX vì task không sửa report source.

### Decisions / findings

Chưa tạo context con cho thesis vì hiện không có active thesis-writing task. Quy trình Gemini viết/Codex kiểm tra được giữ như một quyết định bền vững từ cuộc trao đổi.

### Why work stopped

Chờ validation chung của task root.

### Exact next step

Chạy preservation checker và cập nhật milestone khi task root hoàn tất.

## 2026-10-21 — T-20261021-01 — Research context validated

Status at end: DONE
Task context: [../TASK.md](../TASK.md)

### What was done

Nghiệm thu context của evidence, validation và thesis project; không sửa báo cáo hoặc primary evidence.

### Evidence / files

- `research/CONTEXT.md`
- `research/analysis/evidence/`
- `research/validation/`

### Validation

Preservation checker xác nhận report/template/evidence/fixtures unchanged. LaTeX không rebuild vì source không đổi.

### Decisions / findings

Research scope không có active task sau bootstrap; context con cho thesis chỉ tạo khi bắt đầu một task dài hạn thực sự.



## 2026-10-22 — T-20261021-02 — Hoàn tất refactor luận văn và Chương 2

Status at end: DONE
Task context: [docs/DoAn_Report/TASK.md](docs/DoAn_Report/TASK.md)

### What was done

- Hoàn thiện `Chuong/2_Khao_sat.tex` gồm 7 mục từ 2.1 đến 2.7, tích hợp 3 bảng đối chuẩn (related work, microbenchmark fixtures, Ghidra 12.0.4/12.1.4 baseline) và 8 yêu cầu kỹ thuật đối với giải pháp.
- Dọn dẹp `DoAn.tex` loại bỏ các phụ lục template mẫu, biên dịch thành công `DoAn.pdf` (30 trang) qua `latexmk` với 0 lỗi và 0 citation undefined.

### Evidence / files

- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/DoAn.pdf`
- `research/docs/DoAn_Report/TASK.md`

### Validation

- LaTeX build: 30 pages, 0 errors, 0 undefined citations.
- Project tests: 2/2 passed.
- Benchmark tests: 35/35 passed.

### Decisions / findings

- Đã khóa toàn bộ kiến trúc 6 chương theo đề cương nghiên cứu kỹ thuật. Không còn nội dung use case hay CSDL/UI của template.
