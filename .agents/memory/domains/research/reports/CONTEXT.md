# Context — research/reports/

Last updated: 2026-12-21
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility

Sở hữu hai project LaTeX của đề tài: `DoAn_Report/` (luận văn chính thức của sinh viên) và `template/` (mẫu chuẩn SOICT). Scope này chịu trách nhiệm về cấu trúc chương, nội dung học thuật, trích dẫn học thuật và khả năng biên dịch sạch của luận văn.

## Out of scope

- Không sở hữu implementation/evaluator hoặc benchmark runtime.
- Không thay đổi ground truth hay kết quả thực nghiệm để phù hợp câu chữ.
- Không chứa các file ghi chú lập kế hoạch phát triển hay tệp build trung gian.

## Current durable state

- `template/` là bản sao lưu giữ nguyên bản mẫu SOICT chuẩn.
- Toàn bộ **6 chương** (`1_Gioi_thieu.tex` .. `6_Ket_luan.tex`), **4 phụ lục** (`Phu_luc_A.tex` .. `Phu_luc_D.tex`), hai bản tóm tắt 1 trang (`0_3`, `0_4`), danh mục viết tắt (`Tu_viet_tat.tex` — đã bỏ 9 mục không dùng), bìa (`Bia.tex`/`Bia_lot.tex` điền đầy đủ **Đồ án III -- IT3943 -- Mã lớp 767776**, **Đinh Đức Mạnh**, **20235371**, **IT2-04 K68**, **TS. Đỗ Công Thuần**, **`Chữ ký GVHD`**, **`12/2026`**) và tài liệu tham khảo (`Danh_sach_tai_lieu_tham_khao.bib`, **27/27** tài liệu IEEE đã kiểm chứng DOI/tiêu đề/trang) đã hoàn thiện toàn diện (`2026-12-20`): 4 biểu đồ 300 DPI (`Hinhve/fig_{ablation_overview,corpus_per_repo,solver_latency_cdf,12cell_heatmap}.png`), đối chứng `radare2 6.0.5` (`aaa`, `0/26` trên 12 ca kiểm soát), kiểm chứng mẫu Target Recall (`48/48` hợp lệ biên/căn chỉnh; `39/48 = 81,25%` không dừng sớm — `15/15` hạ tầng gồm `10` khớp tuyệt đối + `4` kèm `default` + `1` `picojpeg`, `24/33` bộ giải; `9/33` dừng sớm tại mốc $\mathcal{R}$ nội bảng), `Thuật toán 5.1`/`5.2` bản địa hóa tiếng Việt khớp `FiniteSetEvaluator.java`, *Đe dọa tính hợp lệ* 4 trục và tuân thủ `R01`–`R22`.
- Build sạch tại chỗ qua `biber` + `latexmk -pdf -interaction=nonstopmode DoAn.tex`: [DoAn_Report/DoAn.pdf](../../../../../research/reports/DoAn_Report/DoAn.pdf) (**114 trang PDF**, `100` trang đánh số chính văn + phụ lục, `1,452,361` bytes, `0` lỗi LaTeX, `0` tham chiếu/nhãn thiếu hay trùng, `0` `Float too large`, `0` `Empty glossary`, `0` `Overfull \hbox >= 15pt`, `0` trang trắng/mồ côi, `PHỤ LỤC` `88`/p.102 & `DANH MỤC THUẬT NGỮ` `viii`/p.13 khớp TOC). Bản `2026-12-21` đã viết lại `0_3`/`0_4` (`640 = 436 + 204`, *"bảng hằng số chỉ đọc (`.rodata`)"*, `9/48` âm tính giả do lỗi dừng sớm tại mốc $\mathcal{R}$) và nâng cấp `[S1]`/`[S2]` (mạch dẫn 4 nhịp + nhắc ngữ cảnh cục bộ) toàn bộ Chương 1–6 qua `/swarm`, duyệt trực quan **25 PNG** (`pdf_audit_v6/`).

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
- **Experiment fact:** Trên tập mẫu 324 ELF32 (9 đối tượng biên dịch từ 8 dự án C × 12 cấu hình GCC/Clang), phương pháp kết hợp ba chặng phục hồi đầy đủ `160/204` (`78,43%`) điểm nhảy bảng tĩnh mà Ghidra 12.1.4 mặc định chưa phục hồi đầy đủ (nâng tổng tỷ lệ lên `1.342/1.386 = 96,83%`, $\Delta = +27 / +13,23\text{ pp}$), `0` cạnh sai xuyên biên hàm **mới phát sinh trên các điểm Tầng 2 phục hồi/giải lại** (ngoài `24/2.315` bảng tràn sẵn ở Ghidra mặc định), `0/294` nhận diện nhầm trên nhóm gọi qua con trỏ hàm, `12/12` ca kiểm thử có kiểm soát (`T3_nested` 3/3; `radare2 6.0.5` đạt `0/26`). Kiểm chứng mẫu Target Recall (`48` điểm): `48/48` hợp lệ biên/căn chỉnh, **`39/48` (`81,25%`) khớp đủ `.rodata`** (`15/15` hạ tầng, `24/33` bộ giải; `9/33` cắt sớm tại mốc $\mathcal{R}$ nội bảng).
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
