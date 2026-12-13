# Context — research/reports/

Last updated: 2026-12-13
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility

Sở hữu hai project LaTeX của đề tài: `DoAn_Report/` (luận văn chính thức của sinh viên) và `template/` (mẫu chuẩn SOICT). Scope này chịu trách nhiệm về cấu trúc chương, nội dung học thuật, trích dẫn học thuật và khả năng biên dịch sạch của luận văn.

## Out of scope

- Không sở hữu implementation/evaluator hoặc benchmark runtime.
- Không thay đổi ground truth hay kết quả thực nghiệm để phù hợp câu chữ.
- Không chứa các file ghi chú lập kế hoạch phát triển hay tệp build trung gian.

## Current durable state

- `template/` là bản sao lưu giữ nguyên bản mẫu SOICT chuẩn.
- Toàn bộ **6 chương** (`DoAn_Report/Chuong/1_Gioi_thieu.tex` .. `DoAn_Report/Chuong/6_Ket_luan.tex`), hai bản tóm tắt (`0_3`, `0_4`), danh mục viết tắt (`Tu_viet_tat.tex`), bìa (`Bia.tex`/`Bia_lot.tex`, đồng bộ `\TITLE`; trường tác giả/GVHD giữ chỗ để cập nhật trước ngày nộp) và tài liệu tham khảo (`Danh_sach_tai_lieu_tham_khao.bib`, bổ sung đầy đủ `neat_sas_2026` LNCS 16977) đã vượt qua kiểm định độ rõ ràng & đồng bộ mã nguồn (`2026-12-13`, xử lý **29/29** phát hiện trong [docs/plans/2026-12-13-thesis-clarity-audit.md](../../../../../docs/plans/2026-12-13-thesis-clarity-audit.md)): bổ sung 2 sơ đồ TikZ mới ở Chương 4 (luồng 5 lượt Pass A--E và kiến trúc Hexagonal 9 gói khớp commit `a5a9096`), cập nhật Bảng ánh xạ kiến trúc--mã nguồn 9 gói (`Table 4.2`), thêm vết thực thi C thực tế (`mongoose / rv32i_gcc_O2 @ 0x80010ca0`), sửa toàn bộ lỗi số học/IR/thuật ngữ (`T3_nested`, `T1_phi2` ProgramDB vs Decompiler, `PTRSUB`, `INDIRECT`, `alg:hybrid_3stage` 3 chặng xuôi vs 2 pha ngược, `fStakes` vs `callFStakes`, `no_graph = 4`, thống nhất dấu `.`/`,` chuẩn tiếng Việt và `R01`--`R22`).
- Build sạch qua `biber` + `latexmk -pdf -interaction=nonstopmode DoAn.tex` (đã xác minh QA 2 vòng: **115 trang**, `700,241` bytes, `0` lỗi LaTeX, `0` tham chiếu/trích dẫn thiếu, `0` nhãn trùng, `0` cảnh báo `Float too large` hay `Overfull \hbox` ở hình TikZ/bảng biểu). *(Lưu ý: tệp [DoAn_Report/DoAn.pdf](../../../../../research/reports/DoAn_Report/DoAn.pdf) tại chỗ chưa ghi đè được khi đang mở bằng trình đọc PDF; chạy lại `latexmk` sau khi đóng trình đọc để cập nhật tại chỗ).*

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
