# Active Task — T-20261128-01 — Hiện thực Hướng A: Bộ giải ghép 3 chặng (BPA + Finite-Set) & Raw P-code Fallback cho Lớp 0+1

Status: DONE
Owner scope: /
Started: 2026-11-28
Last updated: 2026-12-09

## Goal

Triển khai **Hướng A (Mức A2)** sau khi chốt tại Trạm dừng S4: nâng cấp `finite_set.py` và `RV32IBPARecoveryPlugin.java` thành **bộ giải ghép 3 chặng (Hybrid BPA + Finite-Set)** kèm **Disassemble bù + Raw P-code fallback** nhắm trọng tâm vào `204` ca bảng nhảy `switch` Lớp `0+1` đang lỗi trên corpus thực tế (`full-v1`), bảo toàn 12/12 testcase cũ, chứng minh độ thu hồi thực dương với `0` cạnh nhảy xuyên hàm, và đồng bộ lại luận văn `DoAn_Report/`.

## Why this task exists

Người dùng còn ~4 tuần trước hạn bảo vệ và đã chính thức chốt **Hướng A** ngày `2026-11-28` (đóng `T-20261124-01`). Phân tích sâu `sites.jsonl` của `full-v1` (`9,896` site corpus, `2,282` nội hàm, `640` Ghidra chưa sạch) chỉ ra:
- Lớp `2a` (`T3_nested`) = `0/9,896`; Lớp `6b_other` = `76/640` (con trỏ hàm, bắt buộc từ chối); Lớp `2b` = `360/640` nhưng `295/360` tập trung riêng ở `lua_jumptable -fPIC` (`vmbreak`).
- Mục tiêu hợp lệ và đúng trọng tâm nhất là **`204/640` ca Lớp `0+1`** (`51` vị trí hàm `switch` duy nhất; chiếm `59.07%` lỗi nội hàm ở non-PIC và `61.43%` khi tách `lua_jumptable`), nơi `finite_set.py` hiện đạt `0/204` do **4 bức tường kỹ thuật nối tiếp nhau**:
  1. **Tường 1 — Đứt trước `HighFunction` (`168/204 = 82.35%`):** `100` ca `UNDISASSEMBLED` + `68` ca `MISSING_HIGH` (`48` `PARTIAL_PDB`, `20` `DECOMPILER_FAILED`); chỉ `36` ca vào tới `HighFunction` (`34` `REFUSED`, `2` `folded_partial_slice`). Tuy nhiên **`204/204` ca đều có `raw_graph` đầy đủ (`raw_graph_truncated=False`)**.
  2. **Tường 2 — Nổ `REFUSED` ở Chặng 1 (`34` ca):** `UNSUPPORTED_CALL` (`12`), `UNSUPPORTED_INDIRECT` (`10`), `UNSUPPORTED_INPUT` (`8`), `RV32_ALIGNMENT` (`2`), `UNSUPPORTED_SUBPIECE` (`1`), `UNSAFE_MEMORY_LOAD` (`1`). Cần cắt đứt truy ngược `idx` động tại `LOAD(.rodata)` theo nguyên lý khối BPA (xóa bỏ độ vênh `DE-09`).
  3. **Tường 3 — Cỡ bảng & phần tử 1/2/4 byte:** `47.1%` (`557/1,182`) bảng sạch Lớp `0+1` và `28.6%` (`18/63`) ca `PARTIAL_PDB` có `> 8` đích (`p50=8, p90=14, max=85/56`); nhiều bảng Lớp `0` dùng offset `1` hoặc `2` byte thay vì word 4 byte.
  4. **Tường 4 — Ranh giới khối `.rodata`:** Khi cắt Chặng 1 trên ELF đã strip, phải chặn biên bảng chặt chẽ để không đọc tràn sang dữ liệu/bảng hàm kế bên gây cạnh CFG giả.

## Acceptance criteria

- [x] **M1 (Spec & Plan):** Thiết kế chi tiết mô hình 3 chặng, định dạng đồ thị chung (`high_graph`/`raw_graph`), thuật toán **Table Boundary Oracle** và lộ trình kiểm thử được người dùng duyệt trước khi sửa `project/src/` (`docs/GLOSSARY.md`, `docs/architecture-decisions/`, Spec Issue `#1`, và 9 Scrum sub-issues `#2`, `#4..#11` trên GitHub).
- [x] **M2 (Core Evaluator & Unit Tests):** Nâng cấp `project/src/riscv_recovery/finite_set.py` (tách `k_phi=8` và `k_table=256`, đọc `.rodata` `1/2/4` byte, mô hình 3 chặng BPA-table + Finite-Set code-offset, Boundary Oracle 3 tầng, hỗ trợ `raw_graph` fallback, gỡ `_discover_elf_memory` phụ thuộc `benchmark/`). Toàn bộ unit tests cũ + mới pass, giữ 12/12 ca chuẩn cũ (`T01`..`T05`: `36/36` Python, `57/57` JUnit 5, `73/73` benchmark).
- [x] **M3 (Ghidra Plugin Integration):** Đồng bộ sang `RV32IBPARecoveryPlugin.java` (kiểm tra `hf.getJumpTables()` trước khi giải, `DisassembleCommand` bù cho vùng mồ côi, trích `raw_graph` khi thiếu `HighFunction`, ghi `JumpTable.writeOverride` + disassemble đích mới + `fixupFunctionBody` + re-decompile lượt 2 + `--audit-clean-tables`; `T06`..`T08` hoàn tất với `59/59` JUnit 5 và 12/12 fixture + stripped corpus ELF Headless).
- [x] **M4 (Corpus Re-evaluation):** Đo kiểm lại trên `pilot-b1` (`126/126 OK`, `9/25 -> 14/25`, `0` false edge) -> `full-v1` (`324/324 OK`, nâng Lớp `0+1` non-clean từ `0/204` lên **`160/204` (`78.43%`)** clean / `171` any, tổng Class `0+1` `1342/1386` = `96.83%`, $\Delta = +27$ / `+13.23 pp` so với `infra-only` `133/204`, DWARF false edges `77 -> 0` nhờ cổng Pass-D `CallStakeScanner`, và `0/294` rò rỉ nhóm `6b`; xuất sang `research/evidence/evaluations/direction-a-ablation-full-v1/`).
- [x] **M5 (Thesis & Scorecards Sync):** Cập nhật toàn bộ `DoAn_Report/` (`DoAn.tex`, `.bib`, `0_3`, `0_4`, Chương 1–6) và `BANG_DIEM_*` theo kiến trúc kết hợp 3 chặng + kết quả khảo sát `324` ELF & bóc tách 2 tầng, khóa quy chuẩn thuật ngữ học thuật `R01`–`R22` tại `docs/GLOSSARY.md`, viết văn xuôi Lớp 2 theo giọng tác giả (`viet-nhu-nguoi`), kiểm duyệt `/tech-writing-proofread` và biên dịch `DoAn.pdf` sạch 0 lỗi (`108` trang, `667,245` bytes).

## Scope

- **In scope:** `project/src/riscv_recovery/{finite_set.py,RV32IBPARecoveryPlugin.java}`, `project/tests/`, adapter đánh giá lại trong `benchmark/corpus_survey/`, bằng chứng hậu kiểm `research/evidence/evaluations/`, và cập nhật `research/reports/DoAn_Report/` ở M5.
- **Out of scope (kiểm soát rủi ro tiến độ 4 tuần):**
  - Không sửa ground truth của 6 pinned fixtures hay 12 testcase cũ.
  - Không tích hợp ngầm vào `AutoAnalysisManager` (`DE-03`).
  - Không nới lỏng đọc phân đoạn khả ghi `.data`/`.bss` (`DE-04`).
  - Không đặt nhóm `lua_jumptable -fPIC` (`295` ca Lớp `2b` `vmbreak` liên khối/relocation) làm mục tiêu bắt buộc của M2–M4; chỉ xét mở rộng nếu hoàn tất Lớp `0+1` sớm.

## Current state

Đã hoàn thành trọn vẹn toàn bộ **5/5 cột mốc (M1–M5)** và **9/9 ticket Spec `#1` (`T01`..`T09`)**:
- Thuật toán & Ghidra plugin ([RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java), [finite_set.py](../../project/src/riscv_recovery/finite_set.py)): Hybrid 3-Stage Evaluator v2 + Pass-D `CallStakeScanner` audit gate (`176/176` tests: `62` JUnit 5, `36` project Python, `78` benchmark Python).
- Thực nghiệm bóc tách 2 tầng (`full-v1`, `324/324` ELF `OK`): `160/204` (`78.43%`) Lớp `0+1` non-clean, tổng Lớp `0+1` `1342/1386` (`96.83%`), $\Delta = +27 / +13.23\text{ pp}$, `0` DWARF false edges, `0/294` `6b` leakage ([ABLATION_REPORT.md](../../research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md)).
- Luận văn & hồ sơ ([DoAn.pdf](../../research/reports/DoAn_Report/DoAn.pdf), **108 trang**, `0` lỗi `latexmk`): cập nhật đầy đủ `0_3`, `0_4`, Chương 1–6, đồ thị AST `/graphify`, quy chuẩn học thuật `R01`–`R22` trong [docs/GLOSSARY.md](../../docs/GLOSSARY.md), văn xuôi Lớp 2 theo giọng tác giả (`viet-nhu-nguoi`), `/tech-writing-proofread` và banner lịch sử trên `BANG_DIEM_*.md`.

## Current working point

`T-20261128-01` đã hoàn tất (`DONE`). Toàn bộ thay đổi M5 đang ở working tree sạch lỗi (sẵn sàng để người dùng commit hoặc chuẩn bị slide bảo vệ / điền thông tin bìa trước ngày nộp).

## Exact next actions

1. (Tùy chọn) Commit gọn các thay đổi M5 (`docs/GLOSSARY.md`, `research/reports/DoAn_Report/`, `research/evidence/evaluations/BANG_DIEM_*.md`, `.agents/memory/`).
2. Điền thông tin tác giả/GVHD chính thức vào `DoAn.tex`/`Bia.tex` trước ngày nộp bảo vệ và chuẩn bị slide/kịch bản bảo vệ nếu cần (dùng quy chuẩn thuật ngữ `R01`–`R22` trong `docs/GLOSSARY.md`).

## Files currently involved

- [research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md](../../research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md)
- [research/evidence/evaluations/direction-a-ablation-full-v1/ablation_summary.json](../../research/evidence/evaluations/direction-a-ablation-full-v1/ablation_summary.json)
- [research/notes/architecture/direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md)
- [research/notes/architecture/direction-a-ablation-study-design.md](../../research/notes/architecture/direction-a-ablation-study-design.md)
- [research/notes/architecture/project-synthesis.md](../../research/notes/architecture/project-synthesis.md)
- [project/src/riscv_recovery/finite_set.py](../../project/src/riscv_recovery/finite_set.py)
- [project/src/riscv_recovery/RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java)
- [benchmark/corpus_survey/ablation_eval.py](../../benchmark/corpus_survey/ablation_eval.py)

## Open questions / Blockers

- Không còn blocker; Spec `#1` (`M1`–`M4`) đã hoàn tất và sẵn sàng sang **M5** (`DoAn_Report/`).

## Do not redo

- Không chạy lại từ đầu bước build/scan gốc của `pilot-b1` và `full-v1` (`324` ELF và `sites.jsonl` nền đã có sẵn).
- Không chạy lại phép đo bóc tách 2 tầng `pilot-b1-v3` hay `full-v2` (đã xác minh và xuất chuẩn tại [direction-a-ablation-full-v1/](../../research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md)).
- Không tối ưu xoay quanh mẫu `2a` (`T3_nested` = `0/9,896` trên mã C thật) hoặc chỉ sửa trên `HighFunction` bỏ quên `168/204` ca thiếu `HighFunction`.
- Không ghi đè hồ sơ gốc `research/evidence/evaluations/corpus-survey/{pilot-b1,full-v1}/`.

## Related contexts & tasks

- Related contexts: [CONTEXT.md](CONTEXT.md), [DEAD_ENDS.md](DEAD_ENDS.md), [domains/project/CONTEXT.md](domains/project/CONTEXT.md), [domains/benchmark/CONTEXT.md](domains/benchmark/CONTEXT.md), [domains/research/CONTEXT.md](domains/research/CONTEXT.md), [domains/research/reports/CONTEXT.md](domains/research/reports/CONTEXT.md)
- Tiền nhiệm (`DONE`): `T-20261124-01` (khảo sát corpus `full-v1` & chốt Hướng A tại Trạm dừng S4; xem [WORKLOG.md](WORKLOG.md)).

## Handoff note

Task `T-20261128-01` đã hoàn tất trọn vẹn cả 5 cột mốc **M1–M5** (`DONE`, `2026-12-09`). Luận văn [DoAn.pdf](../../research/reports/DoAn_Report/DoAn.pdf) (`108` trang, `0` lỗi `latexmk`) đã đồng bộ hoàn toàn với mã nguồn, số liệu `full-v1` và quy chuẩn thuật ngữ học thuật `R01`–`R22` tại [docs/GLOSSARY.md](../../docs/GLOSSARY.md). Phiên sau có thể mở task mới cho slide/kịch bản bảo vệ hoặc commit/chỉnh bìa trước khi nộp.
