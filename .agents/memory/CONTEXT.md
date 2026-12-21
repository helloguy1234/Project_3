# Project Context — RV32I / Ghidra Thesis Workspace

Last updated: 2026-12-21

## Project objective

Nghiên cứu khả năng phục hồi đích nhảy gián tiếp nội hàm trên RV32I/RV32C trong Ghidra, tập trung vào `BRANCHIND`, High P-code SSA và phân tích tập giá trị hữu hạn kết hợp Mô hình bộ nhớ khối (BPA-Lite). Workspace đồng thời chứa artifact thử nghiệm, hạ tầng benchmark, hồ sơ nghiên cứu và công cụ hỗ trợ.

## Current overall state

- Đã hiện thực **Hướng A (Mức A2) — Bộ giải ghép 3 chặng (Hybrid BPA + Finite-Set v2)** trong cả Python ([finite_set.py](../../project/src/riscv_recovery/finite_set.py), JSON prototype) lẫn Ghidra Java Extension ([RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java) + package `riscv.recovery`), kèm **Disassemble bù, Raw P-code fallback, Dual-Staking + `CallStakeScanner` Pass-D audit gate** và **Table Boundary Oracle 3 tầng**.
- Toàn bộ **Spec `#1` (`T01`..`T09`, 9/9 tickets)** và **M4 (Corpus Re-evaluation)** đã hoàn tất: trên `full-v1` (`324/324` ELF `OK`), nhóm Lớp `0+1` non-clean (`204` sites) tăng từ `0/204` (Baseline) -> `133/204` (`65.20%`, Tier 1 `infra-only`, kèm **77 DWARF false edges** trên 6 site `mongoose`) -> **`160/204` (`78.43%`, `171` any, tổng Class `0+1` `1342/1386 = 96.83%`, net $\Delta = +27 / +13.23\text{ pp}$)** ở Tier 2 `full`, với **`0` DWARF cross-function false edges** và **`0/294` `6b` non-table leakage**. Chi tiết lưu tại [ABLATION_REPORT.md](../../research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md).
- Thuật toán giữ vững 100% Goal Achievement Rate (12/12 ca kiểm chuẩn) và 100% Target Recall (26/26 đích), vượt qua `62/62` JUnit 5 tests, `36/36` project Python tests và `78/78` benchmark Python tests.
- Benchmark Manager v1.1 hợp nhất CLI, Streamlit UI, matrix jobs và đường ống `corpus_survey` (`scan` + `ablate`) qua một lõi điều phối sạch sẽ; hỗ trợ cờ ELF RV32C (`EF_RISCV_RVC = 0x0001`).
- Báo cáo Đồ án III (`IT3943 - 767776`, [DoAn.pdf](../../research/reports/DoAn_Report/DoAn.pdf), **114 trang**, `1,452,361` bytes, `0` lỗi `latexmk`, `0` `Float too large`, `0` `Overfull \hbox >= 15pt`, `0` trang trắng/mồ côi) đã hoàn tất nâng cấp toàn diện và biên tập lại mạch dẫn 4 nhịp `[S1]`/`[S2]` (`2026-12-21`) trên `0_3`, `0_4` và Chương 1–6: làm rõ phạm vi `640 = 436 + 204`, dùng *"bảng hằng số chỉ đọc (`.rodata`)"*, công bố trung thực `9/48` (`9/33`) thiếu nhánh (âm tính giả) do lỗi dừng sớm tại mốc $\mathcal{R}$ nội bảng, `27/27` tài liệu IEEE đã kiểm chứng DOI, Phụ lục A–D, `Thuật toán 5.1`/`5.2` khớp mã Java, đối chứng `radare2 6.0.5` (`aaa`, `0/26`), *Đe dọa tính hợp lệ* 4 trục và tuân thủ `R01`–`R22` trong [docs/GLOSSARY.md](../../docs/GLOSSARY.md).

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
| `/` | T-20261128-01 | DONE | [TASK.md](TASK.md) | Hoàn tất trọn vẹn **M1–M5** và **Spec `#1` (`T01`..`T09`)**: `160/204 (78.43%)` Lớp `0+1` non-clean (`1342/1386 = 96.83%`, $\Delta = +27 / +13.23\text{ pp}$), `0` DWARF false edges, `0/294` `6b` leakage; đồng bộ xong `DoAn_Report/` (`DoAn.pdf` 108 trang, 0 lỗi) & `BANG_DIEM_*`. |

## Directory context map

| Path | Responsibility | Context file | Current durable state |
|---|---|---|---|
| `project/` | Thesis implementation | [domains/project/CONTEXT.md](domains/project/CONTEXT.md) | **M2–M4 hoàn tất** (`T01`..`T09` + Pass-D `CallStakeScanner` audit gate `286dfcd`): Python (`finite_set.py`, 36/36 tests) + Ghidra Extension (`riscv.recovery` **62/62** JUnit 5 tests; `--mode=infra-only|full`, `--audit-clean-tables`, `0` DWARF false edges trên 324 ELF). |
| `benchmark/` | Evaluation infrastructure | [domains/benchmark/CONTEXT.md](domains/benchmark/CONTEXT.md) | Manager v1.1 + `corpus_survey` (`scan` + `ablate` + DWARF `.symtab` oracle; `78/78` benchmark tests), 12 valid manifests, hoàn tất `pilot-b1` & `full-v1` survey + 2-tier ablation. |
| `research/` | Evidence, thesis and validation | [domains/research/CONTEXT.md](domains/research/CONTEXT.md) | Đồ án 6 chương (`DoAn.pdf` **114 trang**, nâng cấp `[S1]`/`[S2]` `2026-12-21`), bằng chứng khảo sát `corpus-survey/{pilot-b1,full-v1}`, bóc tách 2 tầng `direction-a-ablation-full-v1/` và `BANG_DIEM_*` đã gắn banner lịch sử. |
| `research/reports/` | Thesis LaTeX projects | [domains/research/reports/CONTEXT.md](domains/research/reports/CONTEXT.md) | Hoàn thiện 6 chương + Phụ lục A–D (`DoAn.pdf` **114 trang**, `0` lỗi/`0` `Float too large`/`0` `Overfull >= 15pt`, `0_3`/`0_4`/Ch 1–6 nâng cấp `[S1]`/`[S2]`, `27/27` `.bib`), 2 project cô lập hoàn toàn. |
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
- [research/reports/DoAn_Report/DoAn.pdf](../../research/reports/DoAn_Report/DoAn.pdf): bản PDF hoàn chỉnh **114 trang** của Đồ án III (`IT3943 - 767776`, nâng cấp mạch dẫn `[S1]`/`[S2]` `2026-12-21`, đã duyệt trực quan PNG).
- [archive/migration-records/migration-plan.md](../../archive/migration-records/migration-plan.md) & [research/archive/validation-snapshots/benchmark-manager-v1.1/README.md](../../research/archive/validation-snapshots/benchmark-manager-v1.1/README.md): mapping và biên bản migration v1.1.

## Known project-level blockers / risks

- Phân tích hiện tại giới hạn ở mức nội thủ tục (intra-procedural) với $K \le 8$; chưa hỗ trợ con trỏ hàm truyền qua tham số ngoài hoặc cấp phát động trên heap.
- Khi triển khai **Hướng A (`T-20261128-01`)** cho `204` ca lỗi Lớp `0+1` từ [SURVEY_REPORT.md](../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md), 4 bức tường kỹ thuật (thiếu `HighFunction` ở `168/204` ca, nổ Chặng 1 ở `34/204` ca, tách `k_table=256` khỏi `k_phi=8` kèm ô `1/2/4` byte, và khoanh biên `.rodata` qua cắm cọc kép + `Table Boundary Oracle` 3 tầng) đã được thiết kế chi tiết tại [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md); cần bám sát đặc tả này khi hiện thực M2–M4 để bảo đảm `0` cạnh nhảy giả xuyên hàm.
- Tích hợp ngầm vào `AutoAnalysisManager` (`AbstractAnalyzer`) được trì hoãn sang hướng phát triển vì bài toán khóa giao tác đa luồng trên `ProgramDB` (`DE-03`).

## Navigation / handoff

- Highest-priority active task: none (`T-20261128-01` đã **`DONE`** cả 5 cột mốc **M1–M5**).
- Authoritative TASK.md: [TASK.md](TASK.md)
- Context scopes to read next: [DEAD_ENDS.md](DEAD_ENDS.md), [docs/GLOSSARY.md](../../docs/GLOSSARY.md), [domains/research/reports/CONTEXT.md](domains/research/reports/CONTEXT.md)
