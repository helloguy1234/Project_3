# Active Task — T-20261128-01 — Hiện thực Hướng A: Bộ giải ghép 3 chặng (BPA + Finite-Set) & Raw P-code Fallback cho Lớp 0+1

Status: IN_PROGRESS
Owner scope: /
Started: 2026-11-28
Last updated: 2026-12-01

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
- [ ] **M3 (Ghidra Plugin Integration):** Đồng bộ sang `RV32IBPARecoveryPlugin.java` (kiểm tra `hf.getJumpTables()` trước khi giải, `DisassembleCommand` bù cho vùng mồ côi, trích `raw_graph` khi thiếu `HighFunction`, ghi `JumpTable.writeOverride` + disassemble đích mới + `fixupFunctionBody` + re-decompile lượt 2).
- [ ] **M4 (Corpus Re-evaluation):** Đo kiểm lại trên `pilot-b1` -> `full-v1`, nâng kết quả Lớp `0+1` từ `0/204` lên số lượng phục hồi thực dương rõ rệt với **0 cạnh giả nhảy xuyên hàm** (đối chiếu DWARF), giữ từ chối an toàn trên `6b`.
- [ ] **M5 (Thesis & Scorecards Sync):** Cập nhật `DoAn_Report/` (Chương 3, 4, 5, 6) và `BANG_DIEM_*` theo kiến trúc 3 chặng + kết quả Before/After, biên dịch `DoAn.pdf` sạch lỗi.

## Scope

- **In scope:** `project/src/riscv_recovery/{finite_set.py,RV32IBPARecoveryPlugin.java}`, `project/tests/`, adapter đánh giá lại trong `benchmark/corpus_survey/`, bằng chứng hậu kiểm `research/evidence/evaluations/`, và cập nhật `research/reports/DoAn_Report/` ở M5.
- **Out of scope (kiểm soát rủi ro tiến độ 4 tuần):**
  - Không sửa ground truth của 6 pinned fixtures hay 12 testcase cũ.
  - Không tích hợp ngầm vào `AutoAnalysisManager` (`DE-03`).
  - Không nới lỏng đọc phân đoạn khả ghi `.data`/`.bss` (`DE-04`).
  - Không đặt nhóm `lua_jumptable -fPIC` (`295` ca Lớp `2b` `vmbreak` liên khối/relocation) làm mục tiêu bắt buộc của M2–M4; chỉ xét mở rộng nếu hoàn tất Lớp `0+1` sớm.

## Current state

Đã hoàn thành trọn vẹn **M1** và **M2** (7/9 ticket: `#2` `T01`, `#4` `T02`, `#5` `T03`, `#6` `T04`, `#7` `T05`, `#8` `T06`, `#9` `T07`): cả bản mẫu Python (`finite_set.py`) lẫn lõi Java (`riscv.recovery`) đã tích hợp đầy đủ Hybrid 3-Stage Evaluator v2, gồm đọc `.rodata` 1/2/4 byte & `-fPIC`, Exact-First Block-Fallback, Stage-3 Projection một biến, bộ dò biên bảng 3 tầng không guard (chống tràn lùi `disp_offset < 0`, dừng cọc `.rodata` + padding `0x00`, `SKIP` cho `next_func_entry` vs `STOP`, `EMPTY_OR_DEGENERATE_TABLE`) và cổng kiểm định tràn hàm (`audit_jump_table_targets` / `JumpTableAuditor`). Chưa triển khai `T08`, `T09`, chưa sửa `DoAn_Report/`.

## Current working point

Sau khi đóng `#7` (`[T05]`) và hoàn tất **M2**, biên không bị chặn duy nhất sẵn sàng cho bước tiếp theo là:
- **`[T08]` (`#10`):** Ghép hoàn chỉnh Hybrid 3-Stage Evaluator (v2) vào [RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java) (ghi đè `JumpTable.writeOverride` + disassemble đích mới + `fixupFunctionBody` + re-decompile lượt 2 + cờ `--audit-clean-tables`), khép lại **M3**.

## Exact next actions

1. Triển khai **`#10` (`[T08]`)** theo chu trình Red-Green TDD và kiểm chứng Ghidra 12.1.4 Headless trên cả 12 fixture lẫn Stripped ELF thực tế (`picojpeg`, `lua_switch` `propagatemark`), hoàn tất **M3**.
2. Chạy đo kiểm lại corpus ở **`#11` (`[T09]`, M4)** rồi đồng bộ `DoAn_Report/` (**M5**).

## Files currently involved

- [research/notes/architecture/direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md)
- [research/notes/architecture/direction-a-ablation-study-design.md](../../research/notes/architecture/direction-a-ablation-study-design.md)
- [research/notes/architecture/project-synthesis.md](../../research/notes/architecture/project-synthesis.md)
- [project/src/riscv_recovery/finite_set.py](../../project/src/riscv_recovery/finite_set.py)
- [project/src/riscv_recovery/RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java)
- [benchmark/ghidra_scripts/CorpusSurveyScan.java](../../benchmark/ghidra_scripts/CorpusSurveyScan.java)

## Open questions / Blockers

- Không còn blocker nào; `#10` (`T08`) đã thông đường chạy ngay.

## Do not redo

- Không chạy lại từ đầu bước build/scan gốc của `pilot-b1` và `full-v1` (`324` ELF và `sites.jsonl` nền đã có sẵn để test offline ở M2).
- Không tối ưu xoay quanh mẫu `2a` (`T3_nested` = `0/9,896` trên mã C thật) hoặc chỉ sửa trên `HighFunction` bỏ quên `168/204` ca thiếu `HighFunction`.
- Không ghi đè hồ sơ gốc `research/evidence/evaluations/corpus-survey/{pilot-b1,full-v1}/` (kết quả hậu kiểm Hướng A phải xuất sang run/thư mục đối chứng mới).

## Related contexts & tasks

- Related contexts: [CONTEXT.md](CONTEXT.md), [DEAD_ENDS.md](DEAD_ENDS.md), [domains/project/CONTEXT.md](domains/project/CONTEXT.md), [domains/benchmark/CONTEXT.md](domains/benchmark/CONTEXT.md), [domains/research/CONTEXT.md](domains/research/CONTEXT.md)
- Tiền nhiệm (`DONE`): `T-20261124-01` (khảo sát corpus `full-v1` & chốt Hướng A tại Trạm dừng S4; xem [WORKLOG.md](WORKLOG.md)).

## Handoff note

Người dùng đã chốt chọn **Hướng A (Mức A2 — giải Lớp `0+1` bằng mô hình 3 chặng BPA + Finite-Set kèm Raw P-code / Disassemble bù)** trong quỹ thời gian ~1 tháng. Khi mở phiên tiếp theo, đọc `CONTEXT.md`, `DEAD_ENDS.md`, `TASK.md` và Phần 3 của `project-synthesis.md`, sau đó bắt đầu ngay từ `Exact next actions` mục 1–2 (thiết kế đặc tả M1 cho Table Boundary Oracle và Raw P-code fallback).
