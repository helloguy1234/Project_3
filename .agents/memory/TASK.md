# Active Task — T-20261128-01 — Hiện thực Hướng A: Bộ giải ghép 3 chặng (BPA + Finite-Set) & Raw P-code Fallback cho Lớp 0+1

Status: PLANNED
Owner scope: /
Started: 2026-11-28
Last updated: 2026-11-29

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
- [ ] **M2 (Core Evaluator & Unit Tests):** Nâng cấp `project/src/riscv_recovery/finite_set.py` (tách `k_phi=8` và `k_table=256`, đọc `.rodata` `1/2/4` byte, mô hình 3 chặng BPA-table + Finite-Set code-offset, Boundary Oracle 3 tầng, hỗ trợ `raw_graph` fallback, gỡ `_discover_elf_memory` phụ thuộc `benchmark/`). Toàn bộ unit tests cũ + mới pass, giữ 12/12 ca chuẩn cũ.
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

Đã chốt quyết định chiến lược **Hướng A (Mức A2)** tại Trạm dừng S4 ngày `2026-11-28`, hoàn tất commit chuẩn hóa `7d55c5f`, cập nhật [project-synthesis.md](../../research/notes/architecture/project-synthesis.md), và **đã phân tích & chốt trọn vẹn lời giải cho cả 4 bức tường (Tường 1, 2, 3, 4)** lưu tại [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md) cùng thiết kế đo bóc tách 2 tầng + 3 chỉ số FP lan truyền tại [direction-a-ablation-study-design.md](../../research/notes/architecture/direction-a-ablation-study-design.md). Chưa sửa `project/src/` hay `DoAn_Report/`.

## Current working point

Hoàn tất phân tích kỹ thuật cả 4 bức tường trong giai đoạn **M1**:
- **Bức tường 1:** ĐÃ CHỐT (quét giải mã bù `.text` + 4 hàng rào lọc FP [`0/2,351` rác trên `full-v1`]; tách lớp Adapter `HighPcode`/`RawPcode` -> `Unified Def-Use Graph`; chiều GHI `DisassembleCommand` + `CreateFunctionCmd`/`fixupFunctionBody` + `JumpTable.writeOverride`; đo bóc tách 2 tầng + 3 chỉ số FP).
- **Bức tường 2:** ĐÃ CHỐT (thuật toán 2 bước Exact-First / Block-Fallback tại `LOAD(.rodata)`, chỉ kích hoạt cắt Chặng 1 trên Mã `0` & `1` [`C1=Có ∧ C2=Có`], tách biểu thức nhẹ kiểu SJA `table_base + index_expr` + `local_guard` trước khi fallback sang khối BPA, bổ sung `SUBPIECE` & đọc ELF Section Headers `.rodata`).
- **Bức tường 3:** ĐÃ CHỐT (tách 2 tham số cấu hình được `k_phi = 8` [dẫn chứng Frama-C Eva 22.0 `-eva-ilevel=8`, rủi ro ghép chéo path-insensitive & $O(K_\phi^2)$, giữ `T9_set_limit`] và `k_table = 256` [cơ sở `full-v1` `max=85` + phủ FSM 256 nhánh] qua cờ `from_table`; nâng cấp `BlockMemory.read_entry(addr, size ∈ {1,2,4})` và tách căn chỉnh dữ liệu bảng với căn chỉnh đích nhảy `2/4` byte).
- **Bức tường 4:** ĐÃ CHỐT (hệ thống cắm cọc kép `F_stakes` `[prev_func_entry, next_func_entry)` trên `.text` + `R_stakes` `PAB`/xref/section-end trên `.rodata` kết hợp **Table Boundary Oracle 3 tầng**: `local_guard` `BLTU`/`BGEU` [`90.69%` trong 64B / `98.04%` trong 256B] -> cọc `.rodata` -> sàng `.text` + phân biệt lỗ trống `.L_unreachable` `target == next_func_entry` [`SKIP`/`continue`] với đọc tràn sang hàm khác [`STOP`/`break`]; xác minh `912/912 = 100%` ca Lớp `0` có `anchor == table_base ∈ .rodata` nên byte đệm `0x00` tự rụng ngoài `.text`).

## Exact next actions

1. Lập bản kế hoạch triển khai chi tiết **M1 (`writing-plans`)** bám sát [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md) và [direction-a-ablation-study-design.md](../../research/notes/architecture/direction-a-ablation-study-design.md), trình người dùng duyệt.
2. Sau khi được duyệt, chuyển `Status` sang `IN_PROGRESS` và bắt đầu triển khai **M2** (`project/src/riscv_recovery/finite_set.py` + `project/tests/`).

## Files currently involved

- [research/notes/architecture/direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md)
- [research/notes/architecture/direction-a-ablation-study-design.md](../../research/notes/architecture/direction-a-ablation-study-design.md)
- [research/notes/architecture/project-synthesis.md](../../research/notes/architecture/project-synthesis.md)
- [project/src/riscv_recovery/finite_set.py](../../project/src/riscv_recovery/finite_set.py)
- [project/src/riscv_recovery/RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java)
- [benchmark/ghidra_scripts/CorpusSurveyScan.java](../../benchmark/ghidra_scripts/CorpusSurveyScan.java)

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
