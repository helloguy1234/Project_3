# Context — research/reports/

Last updated: 2026-12-09
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility

Sở hữu hai project LaTeX của đề tài: `DoAn_Report/` (luận văn chính thức của sinh viên) và `template/` (mẫu chuẩn SOICT). Scope này chịu trách nhiệm về cấu trúc chương, nội dung học thuật, trích dẫn học thuật và khả năng biên dịch sạch của luận văn.

## Out of scope

- Không sở hữu implementation/evaluator hoặc benchmark runtime.
- Không thay đổi ground truth hay kết quả thực nghiệm để phù hợp câu chữ.
- Không chứa các file ghi chú lập kế hoạch phát triển hay tệp build trung gian.

## Current durable state

- `template/` là bản sao lưu giữ nguyên bản mẫu SOICT chuẩn.
- Toàn bộ **6 chương** (`DoAn_Report/Chuong/1_Gioi_thieu.tex` .. `DoAn_Report/Chuong/6_Ket_luan.tex`) và hai bản tóm tắt (`0_3`, `0_4`) đã hoàn thiện và đồng bộ trọn vẹn mốc **M5 (`2026-12-09`)**: cập nhật `\TITLE` (*"...mô hình phân tích kết hợp khối và tập giá trị hữu hạn"*), bổ sung giải nghĩa SSA, bảng ma trận 8 trường hợp, sơ đồ TikZ `3.8.1` theo tầng khái niệm, 2 khối mã giả đóng khung (`algorithm2e[boxed,vlined,linesnumbered]`), Bảng ánh xạ kiến trúc – mã nguồn ở Chương 4, kết quả khảo sát 324 ELF & bóc tách 2 tầng (`160/204 = 78,43%`, `96,83%`, `0` cạnh sai xuyên biên hàm, `0/294`), phân tích 44 ca tồn dư + ranh giới `computed goto` `-fPIC`, văn xuôi Lớp 2 theo giọng tác giả (`viet-nhu-nguoi`), `/tech-writing-proofread` và tuân thủ 100% quy chuẩn thuật ngữ `R01`–`R22` tại [docs/GLOSSARY.md](../../../../../docs/GLOSSARY.md) (`0` mã nội bộ, `0` trích dẫn `internal_verification_2026`). *(Lưu ý: các trường tác giả/GVHD trên bìa `DoAn.tex`/`Bia.tex` sẽ được cập nhật chính thức trước ngày nộp bảo vệ).*
- Build sạch bằng `biber` + `latexmk -pdf -interaction=nonstopmode DoAn.tex` thành tệp [DoAn_Report/DoAn.pdf](../../../../../research/reports/DoAn_Report/DoAn.pdf) (**108 trang**, `667,245` bytes, `0` lỗi LaTeX, `0` tham chiếu/nhãn thiếu hoặc trùng).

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
- **Experiment fact:** Trên tập mẫu 324 ELF32 (9 dự án C × 12 cấu hình GCC/Clang), phương pháp kết hợp ba chặng phục hồi đầy đủ `160/204` (`78,43%`) điểm nhảy bảng tĩnh mà Ghidra 12.1.4 mặc định chưa phục hồi đầy đủ (nâng tổng tỷ lệ lên `1.342/1.386 = 96,83%`, $\Delta = +27 / +13,23\text{ pp}$), `0` cạnh sai xuyên biên hàm khi đối chiếu DWARF, `0/294` nhận diện nhầm trên nhóm gọi qua con trỏ hàm, cùng `12/12` ca kiểm thử có kiểm soát (`T3_nested` 3/3).
- **Hypothesis:** Tích hợp `AbstractAnalyzer` đa luồng vào `AutoAnalysisManager`, mở rộng sang `computed goto` dưới `-fPIC` và phân tích liên thủ tục sẽ tiếp tục tăng độ phủ tự động; được ghi nhận là hướng phát triển ở Chương 6.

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
