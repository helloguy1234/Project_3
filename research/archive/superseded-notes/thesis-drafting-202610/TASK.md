# Active Task — T-20261021-02 — Sửa luận văn và hoàn thiện Chương 2

Status: DONE
Owner scope: `research/docs/DoAn_Report/`
Started: 2026-10-21
Last updated: 2026-10-22

## Goal

Sửa project luận văn theo `Ke_hoach_sua_chua_DoAn_RISCV_Ghidra.docx`, sau đó nghiên cứu có kiểm chứng và hoàn thiện Chương 2 theo `Huong_dan_viet_bai_luan_luan_van_ky_thuat.docx`.

## Why this task exists

Chương 1 có xương sống tốt nhưng chứa nhiều chi tiết thuộc chương sau; Chương 2–6 vẫn mang skeleton phần mềm ứng dụng của template. Luận văn cần cấu trúc phù hợp với đề tài nghiên cứu binary analysis và một Chương 2 tạo được chuỗi lập luận từ related work đến khoảng trống/yêu cầu giải pháp.

## Acceptance criteria

- [x] Khóa cấu trúc Chương 2–6 theo kế hoạch, không còn skeleton use case/CSDL/UI không liên quan.
- [x] Chương 1 chỉ giữ problem, prior-work/gap, objectives/scope, high-level approach và bố cục; chi tiết bị rút được lưu trong content bank.
- [x] Tạo content bank có mapping rõ sang Chương 2–5.
- [x] Dọn bibliography mẫu không liên quan; mọi entry giữ lại phục vụ nội dung thực và metadata nghiên cứu chính được kiểm tra.
- [x] Danh mục viết tắt phản ánh đề tài thay vì acronym mẫu.
- [x] Chương 2 hoàn chỉnh các mục 2.1–2.7, có tổng quan/kết chương, so sánh theo tiêu chí nhất quán và dẫn đến yêu cầu giải pháp.
- [x] Claim trong Chương 2 phân biệt source fact, experiment fact, inference và hypothesis khi cần.
- [x] Toàn bộ project biên dịch thành công; không có citation/reference undefined.
- [x] Viết/sửa LaTeX và kiểm tra diff, nguồn, logic chương và build.
- [x] Context/worklog được cập nhật với trạng thái, bằng chứng và phần còn thiếu.

## Scope

Trong phạm vi: `Chuong/1_Gioi_thieu.tex`, `Chuong/2_Khao_sat.tex`, skeleton `Chuong/3_*`–`6_*`, `DoAn.tex`, bibliography, acronym, README, content bank và các file build cần thiết.

Ngoài phạm vi: viết hoàn chỉnh Chương 3–6, triển khai extension Ghidra, thay thuật toán/benchmark/ground truth, điền thông tin hành chính chưa được cung cấp.

## Current state

Task đã hoàn thành nghiệm thu.
- Chương 2 đã được viết hoàn chỉnh (Mục 2.1 đến 2.7), tích hợp đầy đủ bảng đối chuẩn related work, bảng thiết kế 6 fixture vi kiểm chuẩn, bảng kết quả baseline Ghidra 12.0.4/12.1.4 và danh mục 8 yêu cầu kỹ thuật truy nguyên sang Chương 4.
- Đã loại bỏ hoàn toàn các phụ lục template không liên quan (`7_Luu_y_tai_lieu_tham_khao`, `Phu_luc_A`, `Phu_luc_B`).
- Biên dịch thành công `DoAn.pdf` (30 trang) qua `latexmk` với 0 lỗi, 0 cảnh báo citation/reference undefined.
- Kiểm thử toàn bộ workspace: 2/2 project tests pass, 35/35 benchmark tests pass.

## Work completed

- Xác định khung mục lục và tiêu chí nghiệm thu từ `Ke_hoach_sua_chua_DoAn_RISCV_Ghidra.docx`.
- Tạo `CONTENT_BANK.md` phân loại tư liệu thành 6 ngân hàng dữ liệu (Bank A–F) có mapping sang Chương 2–5.
- Chuẩn hóa `Danh_sach_tai_lieu_tham_khao.bib` (7 entries nghiên cứu chính) và `Tu_viet_tat.tex` (thuật ngữ RV32I/phân tích tĩnh).
- Viết mới hoàn chỉnh `Chuong/2_Khao_sat.tex` theo hướng dẫn luận văn kỹ thuật, phân tách rõ source fact, experiment fact và hypothesis.
- Tinh chỉnh `DoAn.tex` loại bỏ rác template và các phụ lục use case mặc định.
- Biên dịch thành công PDF toàn bộ luận văn và kiểm tra log sạch.
- Xác nhận các testsuite `project/tests` (2/2) và `benchmark/tests` (35/35) đều pass.

## Current working point

Task T-20261021-02 đã hoàn tất. Trạng thái chuyển sang `DONE`.

## Exact next actions

1. Chờ yêu cầu mới cho task tiếp theo (ví dụ: T-20261022-01: Soạn thảo nội dung Chương 3 Nền tảng lý thuyết và công nghệ dựa trên Bank D của `CONTENT_BANK.md`).

## Files currently involved

- `research/docs/DoAn_Report/DoAn.tex`
- `research/docs/DoAn_Report/Chuong/1_Gioi_thieu.tex`
- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/Chuong/3_Cong_nghe.tex`
- `research/docs/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex`
- `research/docs/DoAn_Report/Chuong/5_Giai_phap_dong_gop.tex`
- `research/docs/DoAn_Report/Chuong/6_Ket_luan.tex`
- `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`
- `research/docs/DoAn_Report/Tu_viet_tat.tex`
- `research/docs/DoAn_Report/CONTENT_BANK.md`
- `research/docs/DoAn_Report/WRITING_BRIEF.md`

## Evidence / results

- `research/docs/DoAn_Report/DoAn.pdf` (30 pages, clean build)
- `research/analysis/evidence/prior_art_verification.md`
- `research/analysis/evidence/ghidra_verification.md`
- `research/analysis/evidence/legacy_verification.md`
- `benchmark/reference/baseline_results.json`
- Project tests: 2/2 passed
- Benchmark tests: 35/35 passed

## Decisions made

- Cắt bỏ hoàn toàn `Chuong/7_Luu_y_tai_lieu_tham_khao.tex`, `Chuong/Phu_luc_A.tex` và `Chuong/Phu_luc_B.tex` khỏi `DoAn.tex` để dọn sạch citation lỗi và use case thư viện sách không liên quan.
- Bảng so sánh related work được chuẩn hóa theo 4 tiêu chí nhất quán: phạm vi phân tích, biểu diễn giá trị, tính an toàn và độ phụ thuộc mẫu cấu trúc.
- 8 yêu cầu kỹ thuật tại Mục 2.6 được đánh số rõ ràng để làm cơ sở truy nguyên thiết kế ở Chương 4.

## Open questions

- Tiếp tục biên soạn Chương 3 dựa trên Bank D và các đặc tả RV32I / P-code SSA.

## Blockers

Không có.

## Do not redo

- Không viết lại Chương 1 và Chương 2.
- Không đưa lại các phụ lục template đã bị gỡ bỏ.

## Related contexts

- [CONTEXT.md](CONTEXT.md)
- [../../CONTEXT.md](../../CONTEXT.md)
- [../../../benchmark/CONTEXT.md](../../../benchmark/CONTEXT.md)
- [../../../project/CONTEXT.md](../../../project/CONTEXT.md)

## Related tasks

- T-20261021-01 — bootstrap persistent context system — DONE.
- T-20261021-02 — Sửa luận văn và hoàn thiện Chương 2 — DONE.
- Hậu nhiệm: `T-20261024-01` & `T-20261115-01` (hoàn thiện Chương 3–6, khắc phục `CRIT-02`/`INFO-01`, `DoAn.pdf` 106 trang) — DONE, xem [WORKLOG.md](WORKLOG.md).

## Handoff note

Task T-20261021-02 đã hoàn tất toàn bộ tiêu chí nghiệm thu. Cuộc trò chuyện hoặc lượt làm việc tiếp theo có thể bắt đầu với việc biên soạn nội dung chi tiết cho Chương 3 dựa trên `CONTENT_BANK.md` (Bank D) và khung sườn đã được khóa tại `Chuong/3_Cong_nghe.tex`.
