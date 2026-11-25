# Active Task — T-20261124-01 — Khảo sát thực nghiệm corpus RV32I/RV32IC và quyết định Hướng A/B (Trạm dừng S4)

Status: PAUSED
Owner scope: /
Started: 2026-11-22
Last updated: 2026-11-25

## Goal

Hoàn tất đường ống khảo sát thực nghiệm điểm nhảy gián tiếp (`BRANCHIND`) trên 8+1 mã nguồn C nhúng thực tế biên dịch sang RV32I/RV32IC, đối chiếu kết quả Ghidra baseline với `finite_set.py` và chốt quyết định chiến lược **Hướng A** (mở rộng bộ giải) hay **Hướng B** (khóa lõi, chuẩn hóa lý thuyết và cập nhật luận văn `DoAn_Report/`).

## Why this task exists

Kiểm toán lý thuyết (`project-synthesis.md`) chỉ ra 12 microbenchmark tự dựng không đủ để suy diễn tần suất thực tế (`DE-10`), trong khi `project/src/` là Finite-Set Backward Evaluator kèm `.rodata` guard chứ chưa có full BPA (`DE-09`). Cần dữ liệu định lượng có khoảng tin cậy Wilson 95% trên mã C thật trước khi chốt phạm vi chỉnh sửa code hoặc luận văn.

## Acceptance criteria

- [x] M1–M3 (`pilot-b1`): 126/126 ELF, 1,496 site (`734` corpus), Gate G0–G2 PASS, lưu hồ sơ tại `research/evidence/evaluations/corpus-survey/pilot-b1/`.
- [x] M4 (`full-v1`): 324/324 ELF qua 9 repo x 12 ô (`mbedtls` chuyển fallback `mongoose` qua Van S3), 16,124 site (`9,896` corpus, `0` rò rỉ newlib), Gate G3 PASS.
- [x] M5 (`SURVEY_REPORT.md`): xuất báo cáo định lượng, Wilson 95% CI, ma trận Hướng A vs B tại `research/evidence/evaluations/corpus-survey/full-v1/`, 83/83 tests + `check_context_md.py` PASS, Gate G4 PASS.
- [ ] Người dùng chốt **Hướng B** hay **Hướng A** tại **Trạm dừng S4**.
- [ ] Thực hiện hậu kiểm theo hướng đã chọn (cập nhật `DoAn_Report/` và `BANG_DIEM_*`, hoặc mở rộng thuật toán) và đặt trạng thái task về `DONE`.

## Scope

- **In scope:** Đường ống `benchmark/corpus_survey/`, `benchmark/ghidra_scripts/CorpusSurveyScan.java`, `research/evidence/evaluations/corpus-survey/{pilot-b1,full-v1}/`; và bước kế tiếp thuộc `DoAn_Report/` hoặc `project/src/` tùy chọn của người dùng tại S4.
- **Out of scope (đang khóa tại S4):** Chưa sửa `project/src/`, `DumpRecovery.java`, ground truth 12 testcase cũ, source gốc `.local/corpus/`, hay `research/reports/DoAn_Report/`. Bảo toàn 136 mục đã stage sẵn của đợt tái cấu trúc `research/`.

## Current state

Đã hoàn tất toàn bộ phần đo kiểm thực nghiệm `Tasks 1–9` (Gates G0–G4 PASS) qua 6 commit cô lập (`49a77d3`..`f56c78b`) và lưu trữ riêng báo cáo Đợt 1 (`pilot-b1/`) lẫn Đợt 2 (`full-v1/`). Công việc đang tạm dừng đúng quy trình tại **Trạm dừng quyết định S4** chờ người dùng chọn Hướng B hoặc Hướng A.

## Current working point

Dừng tại **Trạm dừng S4** sau commit `f56c78b`. Số liệu then chốt trong [SURVEY_REPORT.md](research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md):
- Tập nội hàm: `2,282` site (`640` Ghidra chưa sạch = `28.05%` micro / `47.37%` macro theo 9 repo), sau khi tách `7,396` Lớp `7` (`auipc+jr`) và `218` `6b_tailcall`.
- Lớp `0+1`: `204/640` (`31.87%` micro; `59.07%` ở non-PIC). Lớp `2a` (`T3_nested`): **`0/9,896`**.
- `finite_set.py` trên `640` ca chưa sạch: `0/640` phục hồi đầy đủ (`168/204` ca lỗi Lớp `0+1` thiếu đồ thị High P-code: `100` chưa disassemble + `68` thiếu `HighFunction`, chỉ `34` ca tới được `HighFunction` và bị `REFUSED`, `2` ca bị gấp 1 nhánh).
- Khuyến nghị từ báo cáo là **Hướng B** (vì Hướng A chỉ sửa High P-code có trần tối đa `34/640`; muốn vượt trần phải xử lý raw P-code và disassemble bù cho `168` ca).

## Exact next actions

1. Hỏi người dùng xác nhận lựa chọn tại Trạm dừng S4 (**Hướng B** hay **Hướng A**) và phạm vi bước kế tiếp (`DoAn_Report/` + `BANG_DIEM_*`, hoặc thiết kế mở rộng `project/src/`).
2. Nếu chọn **Hướng B**: giữ khóa `project/src/`, lên kế hoạch cập nhật câu chữ `DoAn_Report/` (`DE-09`, `DE-10`, kết quả `full-v1`), đồng bộ 2 file `BANG_DIEM_*`, biên dịch lại `DoAn.pdf` và đóng task `DONE`.
3. Nếu chọn **Hướng A**: lập kế hoạch kỹ thuật tách riêng (chỉ rõ xử lý raw P-code / disassemble cho 168 ca hay chỉ tách `.rodata` cho 34 ca `REFUSED`), triển khai và chạy benchmark đánh giá độc lập.

## Files currently involved

- [research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md](research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md)
- [research/evidence/evaluations/corpus-survey/full-v1/spot_check_sample.md](research/evidence/evaluations/corpus-survey/full-v1/spot_check_sample.md)
- [research/evidence/evaluations/corpus-survey/pilot-b1/README.md](research/evidence/evaluations/corpus-survey/pilot-b1/README.md)
- `benchmark/corpus_survey/{registry,fetcher,builder,recipes,ghidra_runner,dwarf_mapper,classifier,aggregator,cli}.py`
- `benchmark/ghidra_scripts/CorpusSurveyScan.java`, `benchmark/tests/test_corpus_survey.py`

## Evidence / results

- Commits trên `main`: `49a77d3` (M1), `74da596` (M2), `22608f9` (M3), `ad58e73` (M4), `ea10adb` + `f56c78b` (M5).
- `python -m unittest discover -s project/tests`: `10/10 OK`.
- `python -m unittest discover -s benchmark/tests -q`: `73/73 OK` (`35` legacy + `38` `test_corpus_survey`).
- `python -m benchmark.cli doctor`: `10/10 ok: true`; `check_context_md.py`: Exit `0`; `check_research_layout.py`: Exit `0`.
- `benchmark/runs/corpus-survey-full-v1/`: `324/324` ELF (`16,124` site thô -> `9,896` corpus), `summary.json`, `tables.csv`, `SURVEY_REPORT.md`.

## Decisions made

- Tách riêng `is_direct_auipc_jr` (`7,396` site) thành Lớp `7` và `6b_tailcall` (`218` site) khỏi tập nội hàm (`2,282` site).
- Kích hoạt Van S3 chuyển `mbedtls` (thiếu submodule `tf-psa-crypto`) sang `cesanta/mongoose` trong `manifest.lock.json`.
- Tắt toàn bộ subagent/CRON định kỳ của phiên `/teamwork` cũ (`2afe1443` / `7c9ab0e6`) sau khi chốt Gate G4 để tránh hao quota.

## Open questions / Blockers

- **Chờ quyết định người dùng tại Trạm dừng S4:** Chọn **Hướng B** hay **Hướng A** (không có blocker kỹ thuật).

## Do not redo

- Không chạy lại `pilot-b1` hay `full-v1` (324 ELF đã build/scan/classify sạch trừ khi đổi thuật toán).
- Không ghi đè `research/evidence/evaluations/corpus-survey/pilot-b1/`.
- Không bỏ 136 mục staged của `research/` trong `.git/index` nếu chưa rà soát commit riêng.

## Related contexts & tasks

- Related contexts: [CONTEXT.md](CONTEXT.md), [DEAD_ENDS.md](DEAD_ENDS.md), [benchmark/CONTEXT.md](benchmark/CONTEXT.md), [research/CONTEXT.md](research/CONTEXT.md), [research/reports/CONTEXT.md](research/reports/CONTEXT.md)
- Related plan: [2026-11-22-rv32-corpus-survey-plan.md](docs/superpowers/plans/2026-11-22-rv32-corpus-survey-plan.md)
- Tiền nhiệm (`DONE`): `T-20261122-02` (xem [WORKLOG.md](WORKLOG.md)).

## Handoff note

Phiên trước đã hoàn tất toàn bộ khảo sát thực nghiệm RV32I/RV32IC (`pilot-b1` và `full-v1`) và dừng tại Trạm dừng S4. Khi bắt đầu phiên mới, hãy đọc nhanh `CONTEXT.md`, `DEAD_ENDS.md`, `TASK.md` và `SURVEY_REPORT.md`, sau đó nhận lựa chọn Hướng A hay Hướng B của người dùng (hoặc hỏi nếu người dùng chưa nêu) để triển khai bước tiếp theo. Lưu ý trong `.git/index` đang có 136 mục staged từ đợt tái cấu trúc `research/` chưa commit.
