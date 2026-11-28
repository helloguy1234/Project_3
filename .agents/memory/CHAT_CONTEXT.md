# Historical workspace handoff — 2026-10-18

> Snapshot này được giữ để truy nguyên lần bàn giao trước. Từ ngày 2026-10-21, hãy bắt đầu bằng `AGENTS.md` và `CONTEXT.md`; trạng thái task hiện tại nằm trong `TASK.md` của scope có thẩm quyền.

The Benchmark Manager v1.1 migration is implemented and validated within the limits recorded below.
The previous handoff is preserved at research/validation/benchmark-manager-v1.1/CHAT_CONTEXT.before.md.

- project/src/riscv_recovery: unchanged finite-set thesis prototype; no benchmark dependency.
- benchmark/core: BenchmarkRunner.run(RunConfig) -> RunResult, shared by CLI/Streamlit/matrix/legacy CLI.
- benchmark/testcases: per-case JSON manifests and source; existing binary fixtures remain pinned.
- benchmark/runs: unique, self-contained new runs. Old root runs/output/archive are retained.
- research/analysis/evidence, research/docs, research/validation: human-facing research record.
- workspace: support utilities, migration mapping and legacy audit tools. External Ghidra stays in .local/tools.

Commands from the workspace root:

```powershell
python -m benchmark.cli doctor
python -m benchmark.cli replay T3_nested --version 12.1.4 --expect-reference
python -m benchmark.cli run T3_nested --expect-reference
python -m benchmark.cli ui
python -m unittest discover -s benchmark/tests -v
python -m unittest discover -s project/tests -v
python workspace/maintenance/verify_workspace.py
```

Streamlit is installed privately in .local/python and the UI launcher loads it automatically.
29 benchmark tests and 2 artifact tests passed, including 2 real Streamlit AppTest tests.
Fresh Ghidra 12.1.4 before/after matched all six binary hashes, baseline/project target sets,
evaluator statuses and refusal reasons. Replay was also checked for 12.0.4.
T3 baseline remains 2/3 and prototype 3/3. T0/T7 model refusals now produce null project metrics
and PARTIAL run presentation; no algorithm or ground truth was changed. UNKNOWN is never empty truth.

WSL kali-linux has GCC 15.2.0, Clang 21.1.8 and RISC-V binutils 2.46. The benchmark now supports
native/wsl compiler backends, translates Windows paths with wslpath, and records the actual WSL argv.
Real GCC and Clang -> RV32I ELF -> Windows Ghidra 12.1.4 smoke runs passed for the separate
S3_nested_assembled assembly testcase; independent byte-oracle checks passed on both binaries.
Clang uses --extra-flag=--ld-path=/usr/bin/riscv64-unknown-elf-ld because LLD is absent.
Source builds use the snapshotted benchmark/configs/rv32i.ld layout via driver-level -T.
Local machine configuration selects WSL; repo defaults remain native. No C optimizer corpus results are claimed.
See research/validation/wsl-toolchain/README.md. Tests: 35 benchmark + 2 artifact tests.
 Java legacy audit, official SUNBench25 container and LaTeX
rebuild were not rerun. Report/template/evidence bytes were preserved. Some original docs/ files
remain because an open PDF prevented a complete move; research/docs is the full verified copy.
One older manifest's DOCX path was already absent before this task.

Read AGENTS.md, root README.md and benchmark/README.md before making changes. Full completion
record: research/validation/benchmark-manager-v1.1/README.md and validation.json.
Keep research interpretation, algorithm changes and benchmark refactors separate. Do not change
verified ground truth or external Ghidra source as part of maintenance.
