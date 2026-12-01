# Context — research/

Last updated: 2026-12-01
Parent context: [../../CONTEXT.md](../../CONTEXT.md)

## Scope responsibility

Sở hữu hồ sơ nghiên cứu dành cho con người: dự án báo cáo luận văn LaTeX, bằng chứng kỹ thuật sống, tài liệu ghi chú phân tích theo chủ đề, tài liệu tham khảo gốc và kho lưu trữ lịch sử. Toàn bộ cấu trúc được định tuyến qua [layout.json](../../../../research/layout.json).

## Out of scope

- Không phải dependency runtime của `project/` hoặc `benchmark/`.
- Không sở hữu runner, fixture đang dùng hoặc evaluator source.
- Không dùng tài liệu lưu trữ trong `archive/` làm ground truth thay cho manifest/oracle hiện hành.

## Current durable state

- Đã tái cấu trúc toàn diện thư mục `research/` sang kiến trúc 5 nhánh thích ứng (`reports/`, `evidence/`, `notes/`, `references/`, `archive/`).
- `reports/` cô lập hoàn toàn hai project LaTeX: `reports/DoAn_Report/` là luận văn tốt nghiệp chính thức (**106 trang** `DoAn.pdf`, 0 lỗi `latexmk`, hoàn thiện cả 6 chương); `reports/template/` giữ nguyên bản mẫu chuẩn SOICT. Ngữ cảnh riêng cho scope báo cáo nằm tại [reports/CONTEXT.md](reports/CONTEXT.md).
- `evidence/` lưu trữ bằng chứng sống: `evidence/source-audits/` (audit Ghidra 12.0.4/12.1.4, legacy, prior-art, inputs.json, input_1..4); `evidence/evaluations/` (baseline results, microbench oracle, wsl-toolchain, bảng điểm, và bằng chứng khảo sát corpus `corpus-survey/pilot-b1/` + `corpus-survey/full-v1/`). **Lưu ý dọn dẹp tồn đọng:** 2 bảng điểm `BANG_DIEM_*` vẫn giữ số liệu thô kèm cảnh báo trạng thái đồng bộ văn phong sau khi chốt quyết định Hướng A/B từ khảo sát corpus RV32I (`DE-09`, `DE-10`).
- `notes/` tổ chức ghi chú đơn chủ đề sạch: [notes/architecture/project-synthesis.md](../../../../research/notes/architecture/project-synthesis.md) (tổng hợp mắt xích Ghidra, lý thuyết, giải phẫu code, ma trận 8 tổ hợp, kết quả khảo sát corpus RV32I, lộ trình Hướng A và bảng thuật ngữ), [notes/architecture/direction-a-four-walls-solutions.md](../../../../research/notes/architecture/direction-a-four-walls-solutions.md) (tập hợp lời giải kỹ thuật đã chốt trọn vẹn cả 4 bức tường Hướng A), [notes/architecture/direction-a-ablation-study-design.md](../../../../research/notes/architecture/direction-a-ablation-study-design.md) (thiết kế đo bóc tách 2 tầng và 3 chỉ số FP lan truyền); [notes/theory/finite-set-backward-analysis.md](../../../../research/notes/theory/finite-set-backward-analysis.md); [notes/theory/block-memory-and-bpa.md](../../../../research/notes/theory/block-memory-and-bpa.md) (kèm diễn giải trực quan 3 bước phân block BPA và Q&A đối chiếu `BRANCHIND`); [notes/theory/jump-table-and-sja-notes.md](../../../../research/notes/theory/jump-table-and-sja-notes.md); và [notes/defense/](../../../../research/notes/defense/) (2 báo cáo phản biện Viva Voce Theme 1 & Theme 2 ngày `2026-11-15`).
- `references/` lưu trữ tài liệu gốc: `references/papers/` (gồm `BPA_NDSS21.pdf` được trích dẫn trực tiếp và 2 bài báo tham khảo nền); `references/surveys-and-specs/` (4 tệp DOCX khảo sát đầu vào); `references/writing-guides/` (2 tệp DOCX hướng dẫn viết luận SoICT).
- `archive/` lưu trữ lịch sử có Git theo dõi: `archive/from-old-project/` (tài liệu mang sang từ repo cũ); `archive/superseded-notes/` (bản nháp cũ `mô.txt`, `Jump Table...`, handoff cũ và dự thảo luận văn 2026-10); `archive/validation-snapshots/` (các snapshot nghiệm thu 18/10 và 21/10).

## Architecture / important concepts

Evidence gốc và validation artifact là nguồn truy nguyên. `CONTEXT.md` chỉ tóm tắt mức khẳng định và chỉ đến evidence; nó không thay thế JSON, log, source note hoặc report.

Khi viết báo cáo, phân biệt `Source fact`, `Experiment fact`, `Inference` và `Hypothesis`. Số liệu mới chỉ được đưa vào thesis sau khi có run mode, tool version/revision, hash, log và điều kiện đo rõ ràng.

## Key decisions / invariants

- Không nâng giả thuyết thành kết luận để làm văn bản mạnh hơn.
- Không tuyên bố finite set luôn tốt hơn `CircleRange` hoặc Ghidra không có VSA (`DE-02`).
- **Kiến trúc bộ giải bổ cứu (Complementary Fallback Pass):** BPA-Lite định hướng chỉ kích hoạt khi quy trình chuẩn của Ghidra Decompiler thất bại (`jmodel == null`); với bảng phẳng trong `.rodata` (`T0_table`), tôn trọng kết quả của `JumpBasic`.
- **Giới hạn độ phức tạp $K=8$:** Giới hạn kích thước tập giá trị tối đa $K=8$ nhằm ngăn chặn bùng nổ tích Descartes, giữ thời gian tương tác ~2–8 ms mỗi điểm nhảy.
- **Chính sách từ chối an toàn (Sound Refusals):** Khi gặp chu trình (`CYCLE`), đầu vào không ràng buộc (`UNSUPPORTED_INPUT`), bộ nhớ khả biến RAM (`UNSAFE_MEMORY_LOAD`), lệch căn chỉnh (`RV32_ALIGNMENT`) hoặc vượt ngưỡng $K > 8$ (`SET_LIMIT`), bộ giải từ chối an toàn thay vì phát sinh cạnh ma.

## Research-sensitive facts / hypotheses

- **Source fact:** Ghidra có VSA tổng quát và pipeline jump-table chuyên biệt; đề tài khảo sát khả năng tái sử dụng/mở rộng chúng.
- **Experiment fact:** Trên fixture `T3_nested`, Ghidra Baseline 12.1.4 thu hồi 2/3 đích còn prototype và plugin phục hồi trọn vẹn 3/3 đích (`0x10060`, `0x10080`, `0x100a0`).
- **Experiment fact:** Trên phép đo bóc tách 2 tầng Hướng A trên `full-v1` (`324/324` ELF `OK`), nhóm `204` site Lớp `0+1` non-clean đạt `0/204` (Baseline) -> `133/204` (`65.20%`, Tier 1 `infra-only`, nhưng Ghidra Stage 1 tự tạo `77` DWARF cross-function false edges trên `6` site `mongoose/modbus_ev_handler`) -> **`160/204` (`78.43%`, `171` any, tổng Lớp `0+1` `1342/1386 = 96.83%`, net $\Delta = +27 / +13.23\text{ pp}$)** ở Tier 2 `full`, với **`0` DWARF cross-function false edges**, **`0/294` `6b` leakage**, solver `p50=6.0 ms` (Lớp `0+1`). Ngoài ra `--audit-clean-tables` trên `2,315` bảng baseline-clean phát hiện `30` bảng cảnh báo `F_stakes` và DWARF xác nhận `24` bảng tràn hàm.
- **Experiment fact:** `pilot-b1` (`126/126` ELF `OK`) đạt `9/25` (`36.0%`, Tier 1) -> `14/25` (`56.0%`, Tier 2, $\Delta = +5 / +20.0\text{ pp}$), `0` DWARF false edges, `0` `6b` leakage. Toàn bộ `176/176` test đơn vị (`62/62` JUnit 5, `36/36` `project/tests`, `78/78` `benchmark/tests`) pass.
- **Experiment fact:** Trên `corpus-survey-full-v1` (`9` repo, `324` ELF, `9,896` site corpus, `0` rò rỉ), tập nội hàm sau khi tách Lớp `7` (`7,396`) và `6b_tailcall` (`218`) gồm `2,282` site (`640` Ghidra chưa sạch). Lớp `0+1` chiếm `204/640` (`31.87%` micro; `46.31%` macro theo repo; `59.07%` ở non-PIC), Lớp `2a` (`T3_nested`) là `0/9,896`, và `168/204` ca lỗi Lớp `0+1` thiếu đồ thị High P-code (`0/640` ca `finite_set` phục hồi hoàn chỉnh).
- **Inference:** Có một khoảng trống phục hồi cục bộ cụ thể trên `switch` Lớp `0+1`, nhưng nâng cấp Hướng A chỉ trên High P-code chạm tối đa `34/640` ca `REFUSED` nếu chưa kèm thu hồi từ raw P-code / disassemble cho `168` ca thiếu `HighFunction`. Chi tiết ma trận Hướng A vs Hướng B xem tại [SURVEY_REPORT.md](../../../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md).

## Important files / evidence / entry points

- [layout.json](../../../../research/layout.json)
- [README.md](../../../../research/README.md)
- [notes/architecture/project-synthesis.md](../../../../research/notes/architecture/project-synthesis.md)
- [notes/defense/defense_audit_theme1_testing_report.md](../../../../research/notes/defense/defense_audit_theme1_testing_report.md)
- [notes/defense/defense_audit_theme2_design_report.md](../../../../research/notes/defense/defense_audit_theme2_design_report.md)
- [reports/DoAn_Report/DoAn.pdf](../../../../research/reports/DoAn_Report/DoAn.pdf)
- [reports/CONTEXT.md](reports/CONTEXT.md)
- [evidence/README.md](../../../../research/evidence/README.md)
- [evidence/evaluations/wsl-toolchain/README.md](../../../../research/evidence/evaluations/wsl-toolchain/README.md)
- [evidence/evaluations/neat-cfr-validation.json](../../../../research/evidence/evaluations/neat-cfr-validation.json)
- [evidence/evaluations/corpus-survey/pilot-b1/RESULTS_AND_FINDINGS.md](../../../../research/evidence/evaluations/corpus-survey/pilot-b1/RESULTS_AND_FINDINGS.md)
- [evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md](../../../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md)
- [evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md](../../../../research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md)
- [evidence/evaluations/direction-a-ablation-full-v1/ablation_summary.json](../../../../research/evidence/evaluations/direction-a-ablation-full-v1/ablation_summary.json)
- [references/README.md](../../../../research/references/README.md)
- [archive/README.md](../../../../research/archive/README.md)

## Active work

- Task ID: T-20261128-01
- Status: IN_PROGRESS
- Authoritative task context: [../../TASK.md](../../TASK.md) (**M4 hoàn tất**; đã xuất báo cáo bóc tách 2 tầng `full-v1` tại `direction-a-ablation-full-v1/`, chuyển sang cập nhật `DoAn_Report/` và `BANG_DIEM_*` tại **M5**)

## Child scopes

| Path | Responsibility | Context file | State |
|---|---|---|---|
| `reports/` | Thesis LaTeX projects & documentation | [reports/CONTEXT.md](reports/CONTEXT.md) | Hoàn thiện 6 chương (`DoAn.pdf` 106 trang), 2 project cô lập hoàn toàn. |

## Related scopes

- [../../DEAD_ENDS.md](../../DEAD_ENDS.md): Hướng tiếp cận và trích dẫn bị bác bỏ (`DE-01`, `DE-02`, `DE-09`, `DE-10`).
- [../project/CONTEXT.md](../project/CONTEXT.md): Artifact được diễn giải.
- [../benchmark/CONTEXT.md](../benchmark/CONTEXT.md): Nguồn run/result mới.
