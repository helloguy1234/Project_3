# Project Context — RV32I / Ghidra Thesis Workspace

Last updated: 2026-12-01

## Project objective

Nghiên cứu khả năng phục hồi đích nhảy gián tiếp nội hàm trên RV32I/RV32C trong Ghidra, tập trung vào `BRANCHIND`, High P-code SSA và phân tích tập giá trị hữu hạn kết hợp Mô hình bộ nhớ khối (BPA-Lite). Workspace đồng thời chứa artifact thử nghiệm, hạ tầng benchmark, hồ sơ nghiên cứu và công cụ hỗ trợ.

## Current overall state

- Đã hiện thực **Finite-Set Backward Evaluator** trên High P-code SSA (`K=8`, `budget=200`, `max_depth=100`, 19 opcode gồm `INT_NOTEQUAL`/`INT_EQUAL`, căn chỉnh động RV32C 2/4-byte `CRIT-01`) kèm chốt chặn bộ nhớ chỉ đọc `.rodata` (`BlockMemory`) trong cả hai bản: Python (`project/src/riscv_recovery/finite_set.py`, 270 dòng) và Ghidra Java Script độc lập (`RV32IBPARecoveryPlugin.java`, 462 dòng, kế thừa `GhidraScript` chạy qua GUI hoặc `analyzeHeadless -postScript` với `SwitchOverride` và `ReferenceManager`). **Lưu ý bản chất:** các phép toán offset số học vẫn được tính chính xác; thuật toán block-abstraction / bỏ offset toàn phần kiểu BPA (NDSS 2021) **chưa** được hiện thực (`DE-09`). Hai dọn dẹp nhỏ còn tồn: `RV32IBPARecoveryPlugin.java` chưa kiểm tra `hf.getJumpTables()` trước khi gọi solver, và `_discover_elf_memory()` trong `finite_set.py` còn tự dò thư mục `benchmark/`. Tích hợp ngầm vào `AutoAnalysisManager` (`AbstractAnalyzer`) được tách sang hướng phát triển tiếp theo do vấn đề đồng bộ đa luồng trên `ProgramDB` (`INFO-01`).
- Thuật toán BPA-Lite đạt 100% Goal Achievement Rate (12/12 ca) và 100% Target Recall (26/26 đích) trên bộ kiểm chuẩn có kiểm soát, khử cảnh báo *"Too many branches"* của decompiler.
- Benchmark Manager v1.1 hợp nhất CLI, Streamlit UI, matrix jobs và wrapper tương thích qua `BenchmarkRunner.run(RunConfig) -> RunResult`, hỗ trợ cờ ELF RV32C (`EF_RISCV_RVC = 0x0001`) và căn chỉnh 2-byte (`WARN-01`).
- Hệ thống kiểm chuẩn gồm 12 ca (7 micro-patterns, 3 safety refusals, 2 compiler/FSM drivers) đạt 12/12 valid manifests (`python -m benchmark.cli doctor`).
- Báo cáo đồ án tốt nghiệp (`research/reports/DoAn_Report/DoAn.pdf`) đã hoàn thiện cả 6 chương (**106 trang**, 0 lỗi biên dịch `latexmk`), thay thế toàn bộ placeholder hành chính (`CRIT-02`), căn chỉnh mô tả plugin (`INFO-01`) và kèm 3 báo cáo phản biện Viva Voce (`2026-11-15`).
- Hoàn tất đường ống khảo sát thực nghiệm corpus RV32I/RV32IC (`benchmark/corpus_survey/` và `CorpusSurveyScan.java`) qua 2 đợt trên ma trận `full` (9 repo dựng thành công, `mbedtls` kích hoạt Van S3 chuyển sang `mongoose`, 12 cấu hình biên dịch = 324/324 ELF quét sạch): thu `16,124` điểm nhảy thô, `9,896` site corpus (`0` rò rỉ newlib/CRT), `812` site trên cấu hình nền `rv32imac_gcc_O2`, `2,282` site nội hàm (`640` Ghidra chưa sạch, `204/640 = 31.87%` thuộc Lớp `0+1` micro / `46.31%` macro theo repo). Toàn bộ kết quả lưu tại [research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md](../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md). Ngày `2026-11-28`, tại Trạm dừng `S4`, người dùng đã chốt đi theo **Hướng A (Mức A2 — nâng cấp bộ giải ghép 3 chặng BPA + Finite-Set kèm Raw P-code / Disassemble bù cho Lớp `0+1`)**, theo dõi tại nhiệm vụ mới `T-20261128-01` (`PLANNED` trong [TASK.md](TASK.md); chưa sửa `project/src/` hay `DoAn_Report/`).
- Toàn bộ **83/83 tests** của hệ thống (**10/10** project unit tests, **35/35** legacy benchmark tests và **38/38** corpus survey tests) đạt trạng thái pass.

## Project-wide decisions and invariants

- Giữ ranh giới sở hữu: `project/` là đóng góp của đồ án; `benchmark/` đánh giá artifact; `docs/` giữ tài liệu dự án tĩnh; `research/` giữ bằng chứng và báo cáo; `.agents/` là nguồn chân lý duy nhất cho AI harness & memory; `scripts/` giữ tiện ích bảo trì; `archive/` giữ lịch sử và legacy.
- Hướng phụ thuộc cho phép: `benchmark -> project`, `benchmark -> external tools`, `research -> exported benchmark results`, `project -> required external APIs/libraries`.
- `project` không phụ thuộc benchmark hoặc tài liệu nghiên cứu. Benchmark runtime không đọc thesis/report.
- Không thay ground truth, baseline semantics hoặc thuật toán chỉ để làm test vượt qua.
- Mỗi run mới có thư mục riêng dưới `benchmark/runs/` và lưu provenance; không ghi đè kết quả tham chiếu.
- `T7_unknown` là ground truth `UNKNOWN`, không phải tập rỗng để chấm điểm.
- Thay đổi repository, thuật toán, Ghidra internals và ground truth phải được tách thành nhiệm vụ riêng khi có thể.

## Research-sensitive facts / open hypotheses

- **Source fact:** Ghidra có hạ tầng VSA tổng quát như `ValueSetSolver` và `CircleRange`; jump-table recovery dùng các cơ chế chuyên biệt như `JumpBasic`, `JumpBasic2`, `PathMeld`, guard và emulation.
- **Experiment fact:** trên fixture `T3_nested`, Ghidra 12.0.4 và 12.1.4 phục hồi `{0x10080, 0x100a0}` trong khi ground truth và prototype/extension là `{0x10060, 0x10080, 0x100a0}`.
- **Experiment fact:** `RV32IBPARecoveryPlugin.java` (`GhidraScript`) chạy thành công trên Ghidra Headless 12.1.4 cho `T3_nested.elf`, `T6_dual_table.elf` và `C1_nested_switch.elf`, khử cảnh báo decompiler và tái tạo cấu trúc `switch`.
- **Experiment fact:** testcase assembly `S3_nested_assembled` đã chạy qua GCC 15.2.0 và Clang 21.1.8 trong WSL rồi được Ghidra 12.1.4 phân tích.
- **Experiment fact:** trên `corpus-survey-full-v1` (`324` ELF, `9,896` site corpus, `0` rò rỉ), sau khi tách Lớp `7` (`7,396` `auipc+jr`) và `6b_tailcall` (`218`), tập nội hàm gồm `2,282` site (`640` Ghidra chưa sạch). Trong `640` ca chưa sạch đó, Lớp `0+1` chiếm `204/640` (`31.87%` micro; `46.31%` macro theo repo; `59.07%` ở non-PIC; `61.43%` khi loại `lua_jumptable`), Lớp `2a` (`T3_nested`) xuất hiện `0/9,896` lần, và `finite_set.py` đạt `0/640` ca phục hồi đầy đủ (`2` ca `folded_partial_slice`, `168/204` ca Lớp `0+1` thiếu đồ thị High P-code).
- **Inference:** khoảng trống thực tế ở mã C biên dịch bằng GCC/Clang trên RV32 nằm tập trung ở bảng nhảy Lớp `0+1` và nhánh `2b` (`lua_jumptable` `vmbreak` dưới `-fPIC`), không phải ở mẫu `2a` (`T3_nested`). Mọi nâng cấp Hướng A chỉ thao tác trên High P-code chạm tối đa `34/640` ca `REFUSED` Lớp `0+1` nếu chưa kèm thu hồi từ raw P-code / disassemble cho `168` ca thiếu High P-code.
- **Hypothesis:** tích hợp thành `AbstractAnalyzer` chạy ngầm trong `AutoAnalysisManager` (hoặc `JumpModel` trong C++) sẽ tối ưu trải nghiệm tự động; hiện chưa giải quyết đồng bộ khóa giao tác `ProgramDB`.

## Major components / ownership

| Scope | Responsibility | Detailed context |
|---|---|---|
| `project/` | Artifact/evaluator finite-set và Ghidra script của đồ án | [domains/project/CONTEXT.md](domains/project/CONTEXT.md) |
| `benchmark/` | Runner, CLI/UI, testcase, compiler/Ghidra adapter, result storage | [domains/benchmark/CONTEXT.md](domains/benchmark/CONTEXT.md) |
| `docs/` | Tài liệu kiến trúc và kế hoạch tĩnh của dự án | — |
| `research/` | Bằng chứng, validation, báo cáo phản biện và luận văn LaTeX | [domains/research/CONTEXT.md](domains/research/CONTEXT.md) |
| `.agents/` | AI harness (`skills/`, `plugins/`) và bộ nhớ tập trung (`memory/`) | [CONTEXT.md](CONTEXT.md) |
| `scripts/` | Tiện ích bảo trì đang dùng (`package_benchmark.py`, `check_research_layout.py`, `verify_workspace.py`) | — |
| `archive/` | Kho lưu trữ lịch sử (`legacy-runs/`, `legacy-output/`, `legacy-workspace/`, `migration-records/`) | [archive/README.md](../../archive/README.md) |

## Active work index

| Scope | Task ID | Status | Task context | Short summary |
|---|---|---|---|---|
| `/` | T-20261128-01 | IN_PROGRESS | [TASK.md](TASK.md) | Đang thực hiện **Hướng A (Mức A2)**: đã xong **M1**, **`#2` (`T01`)**, **`#8` (`T06`)**, **`#9` (`T07`)**, **`#4` (`T02`)**, **`#5` (`T03`)** và **`#6` (`T04`)** (**Stage-3 Projection** 1 biến cho Lớp 0 và gộp đa bảng `MULTIEQUAL`); sẵn sàng sang `#7` (`T05`). |

## Directory context map

| Path | Responsibility | Context file | Current durable state |
|---|---|---|---|
| `project/` | Thesis implementation | [domains/project/CONTEXT.md](domains/project/CONTEXT.md) | `T01` (`#2`), `T06` (`#8`), `T07` (`#9`), `T02` (`#4`), `T03` (`#5`) & `T04` (`#6`) hoàn tất: Python (`finite_set.py`, 32/32 tests) + Java Extension (`riscv.recovery`, 48/48 JUnit 5 tests; Exact-First Block-Fallback + Stage-3 Projection Lớp 0/1 & đa bảng, Dual Staking, High/Raw P-code). |
| `benchmark/` | Evaluation infrastructure | [domains/benchmark/CONTEXT.md](domains/benchmark/CONTEXT.md) | Manager v1.1 + đường ống `corpus_survey` (`35` legacy + `38` corpus_survey tests = `73/73`), 12 valid manifests, hoàn tất `pilot-b1` & `full-v1`. |
| `research/` | Evidence, thesis and validation | [domains/research/CONTEXT.md](domains/research/CONTEXT.md) | Đồ án 6 chương (`DoAn.pdf` 106 trang), 3 báo cáo phản biện Viva Voce, bằng chứng khảo sát corpus `pilot-b1` & `full-v1`. |
| `research/reports/` | Thesis LaTeX projects | [domains/research/reports/CONTEXT.md](domains/research/reports/CONTEXT.md) | Hoàn thiện 6 chương (`DoAn.pdf` 106 trang), 2 project cô lập hoàn toàn. |
| `.agents/` | AI harness & memory | [CONTEXT.md](CONTEXT.md) | Toàn bộ skills (`../skills/`), plugins (`../plugins/`) và memory tập trung tại `.agents/memory/`. |
| `scripts/` | Active maintenance scripts | — | `package_benchmark.py`, `check_research_layout.py`, `verify_workspace.py` (snapshot 2026-10-18, xem `DE-05`). |
| `archive/` | Historical archive | [archive/README.md](../../archive/README.md) | Lưu trữ `legacy-runs/`, `legacy-output/`, `legacy-workspace/`, `migration-records/`. |

## Important project entry points

- [AGENTS.md](../../AGENTS.md): quy tắc làm việc và protocol context (`<= 20 KB`).
- [DEAD_ENDS.md](DEAD_ENDS.md): danh sách bẫy kỹ thuật và hướng bị bác bỏ (`DE-01`..`DE-11`).
- [research/notes/architecture/project-synthesis.md](../../research/notes/architecture/project-synthesis.md): tổng hợp chẩn đoán lý thuyết–mã nguồn, ma trận thích ứng 3 chặng 8 tổ hợp và kế hoạch khảo sát corpus RV32I.
- [.agents/skills/project-context-analysis/SKILL.md](../skills/project-context-analysis/SKILL.md): quy trình đọc và xác minh context đầu phiên.
- [.agents/skills/session-handoff/SKILL.md](../skills/session-handoff/SKILL.md): quy trình ghi nhận và kiểm chuẩn context cuối phiên.
- [README.md](../../README.md): quickstart toàn workspace.
- [benchmark/README.md](../../benchmark/README.md): CLI, GUI, testcase schema, run artifacts và lỗi.
- [project/README.md](../../project/README.md): phạm vi artifact finite-set và Ghidra script.
- [research/README.md](../../research/README.md): bản đồ bằng chứng và báo cáo.
- [research/reports/DoAn_Report/DoAn.pdf](../../research/reports/DoAn_Report/DoAn.pdf): bản PDF hoàn chỉnh 106 trang của đồ án tốt nghiệp.
- [archive/migration-records/migration-plan.md](../../archive/migration-records/migration-plan.md) & [research/archive/validation-snapshots/benchmark-manager-v1.1/README.md](../../research/archive/validation-snapshots/benchmark-manager-v1.1/README.md): mapping và biên bản migration v1.1.

## Known project-level blockers / risks

- Phân tích hiện tại giới hạn ở mức nội thủ tục (intra-procedural) với $K \le 8$; chưa hỗ trợ con trỏ hàm truyền qua tham số ngoài hoặc cấp phát động trên heap.
- Khi triển khai **Hướng A (`T-20261128-01`)** cho `204` ca lỗi Lớp `0+1` từ [SURVEY_REPORT.md](../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md), 4 bức tường kỹ thuật (thiếu `HighFunction` ở `168/204` ca, nổ Chặng 1 ở `34/204` ca, tách `k_table=256` khỏi `k_phi=8` kèm ô `1/2/4` byte, và khoanh biên `.rodata` qua cắm cọc kép + `Table Boundary Oracle` 3 tầng) đã được thiết kế chi tiết tại [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md); cần bám sát đặc tả này khi hiện thực M2–M4 để bảo đảm `0` cạnh nhảy giả xuyên hàm.
- Tích hợp ngầm vào `AutoAnalysisManager` (`AbstractAnalyzer`) được trì hoãn sang hướng phát triển vì bài toán khóa giao tác đa luồng trên `ProgramDB` (`DE-03`).

## Navigation / handoff

- Highest-priority active task: `T-20261128-01` (`IN_PROGRESS` — đã đóng `#2` `T01`, `#8` `T06`, `#9` `T07`, `#4` `T02`, `#5` `T03` và `#6` `T04`, sẵn sàng triển khai `#7` `T05`).
- Authoritative TASK.md: [TASK.md](TASK.md)
- Context scopes to read next: [DEAD_ENDS.md](DEAD_ENDS.md), [domains/project/CONTEXT.md](domains/project/CONTEXT.md), [research/notes/architecture/project-synthesis.md](../../research/notes/architecture/project-synthesis.md), [research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md](../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md)
