# Ghi chú Nghiên cứu & Tài liệu Phân tích Hệ thống

Thư mục này tổ chức toàn bộ các tài liệu ghi chú và phân tích kỹ thuật đang hoạt động theo nguyên tắc **mỗi tệp một chủ đề rõ ràng**, tách biệt hoàn toàn khỏi các bản nháp cũ hay tệp tạm.

---

## Cấu trúc các nhánh

| Nhánh | Mục đích & Trách nhiệm | Tài liệu chính |
|---|---|---|
| `architecture/` | Phân tích kiến trúc đề tài, mắt xích Ghidra decompiler, ma trận 8 tổ hợp thích ứng và kế hoạch khảo sát corpus thực nghiệm | [project-synthesis.md](architecture/project-synthesis.md), [corpus-survey-and-cleanup-plan.md](architecture/corpus-survey-and-cleanup-plan.md) |
| `theory/` | Nền tảng lý thuyết chuẩn hóa về mô hình bộ nhớ khối, thuật toán BPA và phân tích bảng nhảy SJA | [block-memory-and-bpa.md](theory/block-memory-and-bpa.md), [jump-table-and-sja-notes.md](theory/jump-table-and-sja-notes.md) |
| `defense/` | Báo cáo phản biện Viva Voce hiện hành (Theme 1: Kiểm thử & Đánh giá; Theme 2: Thiết kế & Kiến trúc) | [defense_audit_theme1_testing_report.md](defense/defense_audit_theme1_testing_report.md), [defense_audit_theme2_design_report.md](defense/defense_audit_theme2_design_report.md) |

---

## Lưu ý truy vết

- Các bản nháp hỗn hợp ban đầu (`mô.txt`, `Jump Table...`, `ghidra_vsa_context_handoff.md`, `defense_simulation_report.md`) đã được lưu trữ nguyên bản tại [research/archive/superseded-notes/](../archive/superseded-notes/).
- Bằng chứng kiểm chứng số liệu thực nghiệm gốc nằm tại [research/evidence/](../evidence/).
