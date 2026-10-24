# Benchmark Manager migration — 2026-10-18

Status: implementation and validation complete; see research/validation/benchmark-manager-v1.1/README.md for tested scope and limitations. Specification:
`TASK_REORGANIZE_BENCHMARK_V1_1.md`. No Git commits exist at migration start;
all existing workspace files are untracked. Never use Git reset/clean here.

## Inspected flow and decisions

`scripts/benchmark.py -> benchmarks/harness/runner.py` builds six deterministic
ELFs, verifies their bytes, runs/replays Ghidra, calls `riscv_recovery.evaluate`,
and exports CFR. The evaluator imports only the standard library. The harness
currently reads `analysis/evidence/baseline_results.json` at runtime; copy this
comparison contract into benchmark ownership, retaining the original evidence.
Ten existing contract tests and the old 12.1.4 replay pass. A fresh old-pipeline
12.1.4 run is being captured under the existing `runs/` before any moves.

| Old path | New path | Classification | Reason | Known callers/importers | Action / uncertainty |
|---|---|---|---|---|---|
| src/riscv_recovery | project/src/riscv_recovery | PROJECT | Standalone finite-set implementation | harness, tests | Move byte-for-byte; preserve old src import with path shim |
| src/README.md | project/src/README.md | PROJECT | Evaluator documentation | Humans | Move; add project README |
| benchmarks/harness | benchmark/harness | BENCHMARK | Reusable verifier/CFR/Ghidra adapters | CLI, contract tests | Move; extract orchestration into core/BenchmarkRunner; compatibility import aliases |
| benchmarks/generators | benchmark/generators | BENCHMARK | Deterministic fixture builder | harness, tests | Move; preserve bytes and rebuild checks |
| benchmarks/rv32i-edgecases | benchmark/rv32i-edgecases | BENCHMARK | Pinned binary fixtures and ground truth | harness, CFR, tests | Move unchanged; per-case JSON manifests refer to pinned assets |
| tests | benchmark/tests | BENCHMARK (mixed tests) | Mostly benchmark contracts, some evaluator checks | unittest | Move; put new standalone evaluator tests in project/tests; old discovery wrapper |
| tools/ghidra | benchmark/ghidra_scripts | BENCHMARK | Experimental export adapter, no project recovery algorithm | Ghidra runner | Move; optional selected-site filter for new compiled cases; default behavior preserved |
| config | benchmark/configs | BENCHMARK | Tool configuration | doctor, runner | Move; accept old local config as fallback; layered defaults/local/run overrides |
| integrations | benchmark/integrations | BENCHMARK | CFR integration documentation and upstream metadata | package builder, humans | Move; no upstream changes |
| results/reference | benchmark/reference | BENCHMARK | Locked raw exports | replay, tests | Move export bytes unchanged; archive original manifest before updating directory pointers |
| analysis | research/analysis | RESEARCH | Evidence and analysis, no live implementation remains | old baseline comparison, preservation checker | Move unchanged; remove runtime dependency via comparison-contract copy |
| docs | research/docs | RESEARCH | Thesis/template/input documents, reproduction notes | humans, preservation checker | Move byte-for-byte; keep historical documents unchanged; new README is authoritative |
| results/validation | research/validation | RESEARCH | Historical acceptance record | humans | Move unchanged |
| tools/legacy | workspace/legacy-tools | WORKSPACE_SUPPORT | Audits a separate old Java repository | PowerShell launcher | Move; adapt workspace root and output paths only |
| maintenance/reorganize_workspace.py | workspace/legacy/reorganize_workspace.py | LEGACY | Completed, one-time prior migration | None in runtime | Archive unchanged; do not rerun |
| maintenance/verify_workspace.py | workspace/maintenance/verify_workspace.py | WORKSPACE_SUPPORT | Historical preservation audit | manual command | Move and resolve old paths through this migration map |
| scripts/package_benchmark.py | workspace/maintenance/package_benchmark.py | WORKSPACE_SUPPORT | Reproducibility ZIP packaging | manual command | Adapt inputs; keep thin old wrapper |
| runs | runs (retained legacy) | GENERATED / historical evidence | Large complete historical executions | historical research links | Leave in place; new runs exclusively benchmark/runs; no deletion |
| output | output (retained legacy) | RESEARCH exports / historical packages | Published reports and evidence ZIPs | historical links | Leave unchanged; new exports under benchmark/exports |
| archive, .local | unchanged | LEGACY / EXTERNAL | Existing clear support boundaries, potentially large | audit; Ghidra discovery | Do not relocate or modify external Ghidra |
| CHAT_CONTEXT.md, project_tree.txt | retained and refreshed after validation | WORKSPACE_SUPPORT | Handoff / navigation | IDE | Preserve historical context in research; append current pointers |

## Incremental verification

1. Capture old unit/replay/fresh results and hashes of every moved file.
2. Establish boundaries; fix imports/paths; rerun existing contracts/replay.
3. Reuse adapters behind typed RunConfig/RunResult and one BenchmarkRunner;
   add data-driven source testcases, structured failures and unique run storage.
4. Add CLI and Streamlit frontend over that core. No algorithm/ground-truth edits.
5. Test config, manifest editing, command construction, failures, metrics,
   serialization, replay, GUI workflow, and a fresh real Ghidra comparison.
6. Write completion record with exact commands, limits and legacy locations.

The current machine has Ghidra 12.1.4 and Java. GCC on PATH is MinGW host GCC,
not a verified RV32I compiler; Clang and Streamlit were absent at inventory.
Missing external dependencies must produce explicit diagnostic statuses.
Compiler-produced corpus results must not be claimed without real measurements.

## Final migration notes

Windows blocked removal of an open report PDF during the docs move. The complete research/docs copy passed all pre-move hashes; remaining originals are retained and documented. No application was closed. A stale older DOCX path was absent before this task; see validation.json. All six fresh 12.1.4 before/after target sets and evaluator statuses/reasons match. Model rejections now have null metrics/PARTIAL presentation, deliberately distinguished from successful empty answers.
