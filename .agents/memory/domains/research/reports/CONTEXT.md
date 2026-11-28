# Context — research/reports/

Last updated: 2026-11-25
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility

Sở hữu hai project LaTeX của đề tài: `DoAn_Report/` (luận văn chính thức của sinh viên) và `template/` (mẫu chuẩn SOICT). Scope này chịu trách nhiệm về cấu trúc chương, nội dung học thuật, trích dẫn học thuật và khả năng biên dịch sạch của luận văn.

## Out of scope

- Không sở hữu implementation/evaluator hoặc benchmark runtime.
- Không thay đổi ground truth hay kết quả thực nghiệm để phù hợp câu chữ.
- Không chứa các file ghi chú lập kế hoạch phát triển hay tệp build trung gian.

## Current durable state

- `template/` là bản sao lưu giữ nguyên bản mẫu SOICT chuẩn.
- Toàn bộ **6 chương** (`DoAn_Report/Chuong/1_Gioi_thieu.tex` .. `DoAn_Report/Chuong/6_Ket_luan.tex`) đã hoàn thiện, xóa sạch toàn bộ ghi chú `% TODO:` và rác template cũ.
- Đã hoàn tất khắc phục `CRIT-02` (commit `1fd91d5`): loại bỏ placeholder mẫu, cập nhật lời cảm ơn và bản tóm tắt học thuật tiếng Việt/tiếng Anh tại `Chuong/0_3_Tom_tat_noi_dung.tex`, `Chuong/0_4_Tom_tat_noi_dung_English.tex`. *(Lưu ý: các trường tác giả/GVHD trên bìa `DoAn.tex`/`Bia.tex` sẽ được cập nhật chính thức trước ngày nộp bảo vệ).*
- Đã đồng bộ `INFO-01` (commit `b6b5b25`) trong Chương 4 và Chương 6: mô tả chính xác `RV32IBPARecoveryPlugin` là standalone `GhidraScript` (GUI + `analyzeHeadless -postScript`), còn tích hợp `AutoAnalysisManager` (`AbstractAnalyzer`) là hướng phát triển do tranh chấp khóa `ProgramDB`.
- Build sạch bằng `latexmk` + `pdflatex` + `biber` thành tệp [DoAn_Report/DoAn.pdf](../../../../../research/reports/DoAn_Report/DoAn.pdf) (**106 trang**, 0 lỗi, cập nhật ở commit `89f1428`).

## Architecture / important concepts

Luận văn được tổ chức theo chuỗi lập luận: vấn đề và phạm vi → khảo sát hiện trạng/khoảng trống → nền tảng (BPA & Block Memory Model) → thiết kế & thực nghiệm 3 tầng → đóng góp → kết luận và hướng phát triển. Chương 2 thiết lập 8 yêu cầu kỹ thuật truy nguyên trực tiếp sang thiết kế ở Chương 4.

## Key decisions / invariants

- Chương 1 chỉ giới thiệu ở mức tổng quan; chi tiết thuật toán, tham số và kết quả nằm trong Chương 3–5.
- Chương 2 là khảo sát và phân tích bài toán, không trình bày đóng góp như kết quả hoàn tất.
- Chỉ dùng claim được primary source, source audit hoặc experiment artifact hỗ trợ.
- Mọi hình/bảng/citation phải được giải thích trong văn bản; không dùng lại trích dẫn Amme et al. (2000) (`DE-01`).

## Research-sensitive facts / hypotheses

- **Experiment fact:** `T3_nested` baseline phục hồi 2/3 đích trên Ghidra 12.0.4 và 12.1.4; prototype Python và `RV32IBPARecoveryPlugin.java` phục hồi 3/3 dưới mô hình $K \le 8$.
- **Source fact:** Ghidra có generic VSA và jump-table machinery chuyên biệt; không mô tả đề tài như việc bổ sung VSA đầu tiên cho Ghidra (`DE-02`).
- **Inference:** kết quả trên bộ 12 vi kiểm chuẩn đủ chứng minh một feasibility gap có kiểm soát.
- **Hypothesis:** gap có ý nghĩa trên compiler corpus lớn thực tế và tích hợp `AbstractAnalyzer` đa luồng sẽ cải thiện tự động trên diện rộng; được ghi nhận là hướng phát triển ở Chương 6.

## Important files / evidence / entry points

- [DoAn_Report/DoAn.tex](../../../../../research/reports/DoAn_Report/DoAn.tex) & [DoAn_Report/DoAn.pdf](../../../../../research/reports/DoAn_Report/DoAn.pdf)
- [DoAn_Report/Chuong/1_Gioi_thieu.tex](../../../../../research/reports/DoAn_Report/Chuong/1_Gioi_thieu.tex)
- [DoAn_Report/Chuong/2_Khao_sat.tex](../../../../../research/reports/DoAn_Report/Chuong/2_Khao_sat.tex)
- [DoAn_Report/Chuong/3_Cong_nghe.tex](../../../../../research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex)
- [DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex](../../../../../research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex)
- [DoAn_Report/Chuong/5_Giai_phap_dong_gop.tex](../../../../../research/reports/DoAn_Report/Chuong/5_Giai_phap_dong_gop.tex)
- [DoAn_Report/Chuong/6_Ket_luan.tex](../../../../../research/reports/DoAn_Report/Chuong/6_Ket_luan.tex)
- [DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib](../../../../../research/reports/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib)
- [DoAn_Report/README.md](../../../../../research/reports/DoAn_Report/README.md)
- [template/DoAn.tex](../../../../../research/reports/template/DoAn.tex)
- [../evidence/README.md](../../../../../research/evidence/README.md)
- [../evidence/evaluations/wsl-toolchain/README.md](../../../../../research/evidence/evaluations/wsl-toolchain/README.md)
- [../archive/superseded-notes/thesis-drafting-202610/CONTENT_BANK.md](../../../../../research/archive/superseded-notes/thesis-drafting-202610/CONTENT_BANK.md)

## Active work

- Task ID: none
- Status: none
- Authoritative task context: none

## Child scopes

Không tạo context riêng cho từng chương; task và context cấp project đủ bao phủ.

## Related scopes

- [../CONTEXT.md](../CONTEXT.md): research scope.
- [../../benchmark/CONTEXT.md](../../benchmark/CONTEXT.md): benchmark facts/results.
- [../../project/CONTEXT.md](../../project/CONTEXT.md): artifact scope and limitations.
- [../../../DEAD_ENDS.md](../../../DEAD_ENDS.md): trích dẫn bị bác bỏ và bẫy quy trình.
