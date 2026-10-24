# Context — research/docs/DoAn_Report/

Last updated: 2026-10-22
Parent context: [../../CONTEXT.md](../../CONTEXT.md)

## Scope responsibility

Project LaTeX có thẩm quyền của luận văn RV32I/Ghidra. Scope này sở hữu cấu trúc chương, nội dung học thuật, bibliography, acronym và khả năng biên dịch của báo cáo.

## Out of scope

- Không sở hữu implementation/evaluator hoặc benchmark runtime.
- Không thay đổi ground truth hay kết quả thực nghiệm để phù hợp câu chữ.
- Không coi nội dung template, content bank hoặc kế hoạch là bằng chứng nghiên cứu chính.

## Current durable state

- Template gốc nằm ở `../template/`; project này là bản làm việc độc lập.
- Chương 1 đã có nội dung đề tài chuẩn hóa theo kế hoạch sửa chữa ngày 2026-10-21.
- Chương 2 đã được viết hoàn chỉnh (Mục 2.1–2.7), thiết lập chuỗi lập luận chặt chẽ từ khảo sát lý thuyết, phân tích cơ chế Ghidra và công cụ tiền đề, đến kết quả thực nghiệm kiểm chứng T3 và danh mục 8 yêu cầu kỹ thuật.
- Khung Chương 3–6 đã khóa theo cấu trúc luận văn nghiên cứu kỹ thuật. Toàn bộ rác template (phụ lục hướng dẫn chung và use case quản lý thư viện sách) đã bị loại bỏ khỏi luồng build báo cáo.
- Build hoàn toàn sạch bằng `latexmk`, `pdflatex`, `biber` ra tệp `DoAn.pdf` (30 trang), không có cảnh báo undefined citation/reference nào.
- Thông tin hành chính trên bìa vẫn là placeholder cho đến khi người dùng cung cấp dữ liệu chính thức.

## Architecture / important concepts

Luận văn được tổ chức theo chuỗi lập luận: vấn đề và phạm vi → khảo sát hiện trạng/khoảng trống → nền tảng → thiết kế/thực nghiệm → đóng góp → kết luận. Chương 2 kết thúc bằng 8 yêu cầu kỹ thuật cụ thể có thể truy nguyên trực tiếp sang thiết kế ở Chương 4.

## Key decisions / invariants

- Chương 1 chỉ giới thiệu ở mức tổng quan; chi tiết thuật toán, tham số và kết quả nằm trong `CONTENT_BANK.md` để phân bổ cho Chương 2–5.
- Chương 2 là khảo sát và phân tích bài toán, không phải giáo trình nền tảng và không trình bày đóng góp như kết quả hoàn tất.
- Chỉ dùng claim được primary source, source audit hoặc experiment artifact hỗ trợ.
- Mọi hình/bảng/citation phải được giải thích trong văn bản.
- Gemini phụ trách bản thảo văn chương và sửa LaTeX; Codex quyết định cấu trúc, kiểm chứng claim/source và nghiệm thu build.

## Research-sensitive facts / hypotheses

- **Experiment fact:** `T3_nested` baseline phục hồi 2/3 đích trên Ghidra 12.0.4 và 12.1.4; prototype phục hồi 3/3 dưới mô hình hiện tại.
- **Source fact:** Ghidra có generic VSA và jump-table machinery chuyên biệt; không mô tả đề tài như việc bổ sung VSA đầu tiên cho Ghidra.
- **Inference:** kết quả T3 đủ chứng minh một feasibility gap có kiểm soát.
- **Hypothesis:** gap có ý nghĩa trên compiler corpus và extension tích hợp sẽ cải thiện thực tế; Chương 2 đã ghi nhận là vấn đề cần đánh giá.

## Important files / evidence / entry points

- [DoAn.tex](DoAn.tex)
- [Chuong/1_Gioi_thieu.tex](Chuong/1_Gioi_thieu.tex)
- [Chuong/2_Khao_sat.tex](Chuong/2_Khao_sat.tex)
- [Chuong/3_Cong_nghe.tex](Chuong/3_Cong_nghe.tex)
- [Chuong/4_Ket_qua_thuc_nghiem.tex](Chuong/4_Ket_qua_thuc_nghiem.tex)
- [Chuong/5_Giai_phap_dong_gop.tex](Chuong/5_Giai_phap_dong_gop.tex)
- [Chuong/6_Ket_luan.tex](Chuong/6_Ket_luan.tex)
- [Danh_sach_tai_lieu_tham_khao.bib](Danh_sach_tai_lieu_tham_khao.bib)
- [CONTENT_BANK.md](CONTENT_BANK.md)
- [WRITING_BRIEF.md](WRITING_BRIEF.md)
- [../../../analysis/evidence/README.md](../../../analysis/evidence/README.md)
- [../../../validation/benchmark-manager-v1.1/README.md](../../../validation/benchmark-manager-v1.1/README.md)
- [../../../validation/wsl-toolchain/README.md](../../../validation/wsl-toolchain/README.md)

## Active work

- Related task: T-20261024-01
- Status: IN_PROGRESS
- Authoritative task context: [../../../TASK.md](../../../TASK.md)

## Child scopes

Không tạo context riêng cho từng chương; task và context cấp project đủ bao phủ.

## Related scopes

- [../../../CONTEXT.md](../../../CONTEXT.md): research scope.
- [../../../../benchmark/CONTEXT.md](../../../../benchmark/CONTEXT.md): benchmark facts/results.
- [../../../../project/CONTEXT.md](../../../../project/CONTEXT.md): artifact scope and limitations.
