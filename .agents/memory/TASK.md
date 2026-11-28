# Active Task — T-20261128-01 — Hiện thực Hướng A: Bộ giải ghép 3 chặng (BPA + Finite-Set) & Raw P-code Fallback cho Lớp 0+1

Status: PLANNED
Owner scope: /
Started: 2026-11-28
Last updated: 2026-11-28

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

- [ ] **M1 (Spec & Plan):** Thiết kế chi tiết mô hình 3 chặng, định dạng đồ thị chung (`high_graph`/`raw_graph`), thuật toán **Table Boundary Oracle** và lộ trình kiểm thử được người dùng duyệt trước khi sửa `project/src/`.
- [ ] **M2 (Core Evaluator & Unit Tests):** Nâng cấp `project/src/riscv_recovery/finite_set.py` (tách `K_phi=8` và `K_table=128`, đọc `.rodata` `1/2/4` byte, mô hình 3 chặng BPA-table + Finite-Set code-offset, Boundary Oracle, hỗ trợ `raw_graph` fallback, gỡ `_discover_elf_memory` phụ thuộc `benchmark/`). Toàn bộ unit tests cũ + mới pass, giữ 12/12 ca chuẩn cũ.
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

Đã chốt quyết định chiến lược **Hướng A (Mức A2)** tại Trạm dừng S4 ngày `2026-11-28`, hoàn tất commit chuẩn hóa cấu trúc `.agents/` + `research/` và lưu đầy đủ chẩn đoán 4 bức tường kỹ thuật. Chưa chạm vào `project/src/` hay `DoAn_Report/` (bảo toàn nguyên trạng 83/83 tests).

## Current working point

Bắt đầu **M1 (Thiết kế kỹ thuật & Kế hoạch triển khai Hướng A)** theo lộ trình 4 tuần:
- Tuần 1: Spec + nâng cấp lõi `finite_set.py` + đo thử offline trên `benchmark/runs/corpus-survey-full-v1/sites.jsonl`.
- Tuần 2: Đồng bộ `RV32IBPARecoveryPlugin.java` + khép vòng Disassemble bù / Raw P-code / Re-decompile trên Ghidra 12.1.4.
- Tuần 3: Chạy đánh giá lại trên corpus (`pilot-b1` -> `full-v1`) và kiểm định Precision qua DWARF.
- Tuần 4: Đồng bộ luận văn `DoAn_Report/`, `BANG_DIEM_*` và biên dịch `DoAn.pdf`.

## Exact next actions

1. Thực hiện bước Brainstorming & lập bản thiết kế kỹ thuật (`docs/superpowers/specs/` + `docs/superpowers/plans/`) cho **M1**, giải quyết cụ thể: (a) luật nhận diện `LOAD(.rodata)` 1/2/4 byte trên cả `high_graph` và `raw_graph`, (b) 3 tầng chặn của **Table Boundary Oracle** (local guard + `.rodata` xref/symbol + `.text` function/instruction validity), và (c) biểu thức Chặng 3 (`SEXT`/`ZEXT`, cộng `anchor` PC-relative, hợp nhánh `MULTIEQUAL`).
2. Sau khi người dùng duyệt kế hoạch M1, chuyển `Status` sang `IN_PROGRESS` và triển khai TDD cho M2.

## Files currently involved

- [project/src/riscv_recovery/finite_set.py](../../project/src/riscv_recovery/finite_set.py)
- [project/src/riscv_recovery/RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java)
- [research/notes/architecture/project-synthesis.md](../../research/notes/architecture/project-synthesis.md)
- [research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md](../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md)
- [benchmark/corpus_survey/classifier.py](../../benchmark/corpus_survey/classifier.py) & [benchmark/ghidra_scripts/CorpusSurveyScan.java](../../benchmark/ghidra_scripts/CorpusSurveyScan.java)

## Open questions / Blockers

- Chưa có blocker kỹ thuật; bước kế tiếp là thống nhất bản thiết kế M1 (đặc biệt là quy tắc dừng của Table Boundary Oracle) trước khi sửa code.

## Do not redo

- Không chạy lại từ đầu bước build/scan gốc của `pilot-b1` và `full-v1` (`324` ELF và `sites.jsonl` nền đã có sẵn để test offline ở M2).
- Không tối ưu xoay quanh mẫu `2a` (`T3_nested` = `0/9,896` trên mã C thật) hoặc chỉ sửa trên `HighFunction` bỏ quên `168/204` ca thiếu `HighFunction`.
- Không ghi đè hồ sơ gốc `research/evidence/evaluations/corpus-survey/{pilot-b1,full-v1}/` (kết quả hậu kiểm Hướng A phải xuất sang run/thư mục đối chứng mới).

## Related contexts & tasks

- Related contexts: [CONTEXT.md](CONTEXT.md), [DEAD_ENDS.md](DEAD_ENDS.md), [domains/project/CONTEXT.md](domains/project/CONTEXT.md), [domains/benchmark/CONTEXT.md](domains/benchmark/CONTEXT.md), [domains/research/CONTEXT.md](domains/research/CONTEXT.md)
- Tiền nhiệm (`DONE`): `T-20261124-01` (khảo sát corpus `full-v1` & chốt Hướng A tại Trạm dừng S4; xem [WORKLOG.md](WORKLOG.md)).

## Handoff note

Người dùng đã chốt chọn **Hướng A (Mức A2 — giải Lớp `0+1` bằng mô hình 3 chặng BPA + Finite-Set kèm Raw P-code / Disassemble bù)** trong quỹ thời gian ~1 tháng. Khi mở phiên tiếp theo, đọc `CONTEXT.md`, `DEAD_ENDS.md`, `TASK.md` và Phần 3 của `project-synthesis.md`, sau đó bắt đầu ngay từ `Exact next actions` mục 1–2 (thiết kế đặc tả M1 cho Table Boundary Oracle và Raw P-code fallback).
