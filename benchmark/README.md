# RV32I Benchmark Manager

Requires Python 3.11+. Replay and core tests use the standard library. Fresh
analysis needs a compatible Java/Ghidra installation. The GUI additionally
needs Streamlit. Commands below run from the workspace root; the legacy script
can also be invoked by absolute path from another working directory.

```powershell
python -m benchmark.cli doctor
python -m benchmark.cli list
python -m benchmark.cli show T3_nested
python -m benchmark.cli replay T3_nested --version 12.1.4 --expect-reference
python -m benchmark.cli run T3_nested --ghidra-home .local/tools/ghidra_12.1.4_PUBLIC --expect-reference
python -m benchmark.cli replay --version 12.0.4 --expect-reference
python -m benchmark.cli verify
python -m benchmark.cli export-cfr
python -m benchmark.cli results
python -m benchmark.cli ui
```

`run`/`replay` without a testcase select the six pinned fixtures. `run-all`
expands every registered testcase's compiler/optimization choices into ordinary
jobs. For source cases: `run MyCase --compiler gcc --opt O2`; additional flags
use `--extra-flag=-g`. Flags are passed as argument vectors, without a shell.
Use `--timeout`, `--k`, `--budget`, `--analysis-mode baseline`, `--notes`,
`--profile`, or `--out` as needed. Output directories must be new and outside
protected inputs. Omit `--out` for automatic unique names.

## Architecture and ownership

```text
CLI / Streamlit / legacy CLI / matrix jobs
                    |
              BenchmarkRunner.run(RunConfig) -> RunResult
                    |
    config -> manifest -> preflight -> snapshot -> build/compile -> ELF
                    -> Ghidra or locked replay -> parser/evaluator -> storage
```

`core/` owns orchestration, typed run/failure models, configuration, compiler
commands, Ghidra invocation, persistence and result presentation. `harness/`
retains the established independent byte oracle, CFR exporter and measurement
parser. `generators/` and `rv32i-edgecases/` retain the deterministic six-fixture
suite unchanged. `ghidra_scripts/DumpRecovery.java` exports baseline data without
writing references or overrides. Its optional site argument selects one graph
for new source cases; the default export behavior is unchanged.

Only the core calls the project evaluator. The implementation under
`../project/src/` does not import this package. Research documents are never
runtime inputs. `reference/baseline_results.json` is an explicit copy of the
historical comparison contract; its original remains in research evidence.

## Configuration and environment

`configs/defaults.json` is portable. Machine paths go in ignored
`configs/benchmark.local.json`; see `configs/benchmark.example.json`. The older
`config/benchmark.local.json` is a fallback. `GHIDRA_HOME` is also supported.
Named JSON profiles live in `configs/profiles/`, or pass a profile path.
Defaults are merged with local settings, then a run profile/testcase choices,
then explicit CLI/GUI selections. Manifest compiler/optimization allowlists
still constrain selections. Extra flags from local/profile and the run combine.
Relative paths resolve against the discovered workspace, not process cwd.

Example local configuration:

```json
{
  "ghidra_home": ".local/tools/ghidra_12.1.4_PUBLIC",
  "ghidra_homes": {"12.1.4": ".local/tools/ghidra_12.1.4_PUBLIC"},
  "tools": {"gcc": "toolchains/riscv/bin/riscv64-unknown-elf-gcc", "clang": null,
            "objdump": "toolchains/riscv/bin/riscv64-unknown-elf-objdump", "readelf": null},
  "runs_dir": "benchmark/runs", "timeout": 600
}
```

The example toolchain path is illustrative. No toolchains are bundled. Doctor
shows executable versions, Ghidra versions, scripts, manifests and output write
access. A host GCC is not auto-selected for RV32I; a host objdump without RISC-V
support is reported as unsuitable. Ghidra invocation retains the established
Java headless launcher and analysis options; the launcher batch file and
Utility.jar are checked in preflight.

### Windows with a WSL toolchain

Compiler/binutils can run in WSL while Python, Streamlit and Ghidra stay on
Windows. Select `wsl` and a distribution in GUI Setup, or merge
`configs/benchmark.wsl.example.json` into local configuration. Linux executable
paths/names belong in `tools`; `toolchain.distribution` selects an installed
distro or null uses its default. This machine's local configuration selects
`kali-linux`. Native remains the repository default and existing native paths
remain supported.

The adapter uses WSL `--exec` argument vectors and `wslpath` to translate drive
paths, including paths with spaces, without building shell command strings.
Every external stage records the actual WSL command and compiler version;
compiler metadata also records backend/distribution. Ghidra still uses its
existing Windows launcher. See [Microsoft's WSL commands](https://learn.microsoft.com/en-us/windows/wsl/basic-commands).

```powershell
python -m benchmark.cli doctor
python -m benchmark.cli run S3_nested_assembled --compiler gcc --opt O0
python -m benchmark.cli run S3_nested_assembled --compiler clang --opt O2 --extra-flag=--ld-path=/usr/bin/riscv64-unknown-elf-ld
```

The installed WSL GCC 15.2.0 supports RV32I/ILP32; Clang 21.1.8 was tested using
the existing RISC-V GNU linker because LLD is absent. Compiler-source runs now
use the snapshotted `configs/rv32i.ld` layout at 0x10000. Its driver-level `-T`
option suppresses the installed GCC/picolibc board script; `-Ttext` alone did
not. This changes source compilation setup only, leaving pinned fixture bytes,
replay and Ghidra analysis semantics intact.

`S3_nested_assembled` is a separate assembly-source smoke case. Both real
compiler-driver/Ghidra runs passed, and their binaries were checked by the
independent RV32I byte oracle. This is not a C optimizer corpus or evidence
that nested merges are prevalent in compiler-generated code. Full evidence:
`../research/evidence/evaluations/wsl-toolchain/`.

## Testcases

Each registered testcase has `testcases/<ID>/testcase.json` and a local source
file. JSON uses the standard library; YAML was optional in the specification.
Use the GUI editor to create, validate, save, clone and delete source testcases
without writing orchestration code. Deletion requires confirmation and archives
the directory under `testcases/.archive/`; it never deletes historical runs.
Ground-truth edits require explicit confirmation. Runs never update manifests.

Example source manifest:

```json
{
  "schema_version": 1, "id": "MyCase", "name": "Local indirect branch",
  "kind": "source", "source": "source.S", "description": "Controlled RV32I case",
  "site_type": "label", "site": "jump_site",
  "ground_truth": {"kind": "FINITE", "type": "labels", "targets": ["target_0", "target_1"],
                   "provenance": "Describe independent verification here"},
  "compilers": ["gcc", "clang"], "optimizations": ["O0", "O2"],
  "tags": ["rv32i"], "notes": "One selected BRANCHIND site per testcase"
}
```

Source supports `.c`, `.s`, `.S`, a freestanding `_start` entry point and local
assets. Compiler defaults specify `-march=rv32i -mabi=ilp32`, no standard library,
and a text base of `0x10000`. Clang additionally selects `riscv32-unknown-elf`.
Use globally exported symbols for label-based site/targets. `readelf -sW` resolves
labels from the produced binary. Absolute definitions use `site_type: address`
and `ground_truth.type: addresses`; values are hexadecimal **virtual addresses**.
Ground truth must be `FINITE` with a nonempty set, or `UNKNOWN` with no targets.
Symbol resolution and executable file mappings are checked; for arbitrary source
cases they do not constitute an independent reachability proof. Compiler
optimization can remove or transform the selected site, producing a parser
failure which must be investigated rather than changing ground truth.

The six existing fixtures use `kind: fixture`, `fixture_id` and a binary SHA-256;
their per-case listings are source descriptions, not compiler inputs. Every run
rebuilds/verifies the original suite against the pinned manifest. These cases
are read-only in the manager. `fixture`/`O0` are selection placeholders; no
compiler or optimization is applied. New source experiments use separate IDs.
No T5/T6 binaries have been invented. Unknown T7 ground truth remains unscored.

Replay is restricted to pinned fixture binaries; arbitrary compiled cases need
fresh analysis. The historical CFR exporter remains scoped to the independently
verified fixture suite. Compiler testcase CFR export is not claimed as validated.

## GUI

Install and start:

```powershell
python -m pip install -r benchmark/requirements-ui.txt
python -m benchmark.cli ui
```

The current workspace also supports packages installed privately in
`.local/python`; the CLI adds that path automatically for GUI launch. A clean
Python virtual environment is recommended for a separate installation.

Setup supports Auto Detect, Validate and Save. Test Cases provides filtering,
viewing and source editing. Configure Run provides testcase, compiler, opt,
Ghidra version, extra flags, baseline/project mode, timeout and notes. Matrix
selection expands valid combinations into the same RunConfig jobs. Execution
is synchronous; progress updates between jobs. Results show ground truth,
baseline/project targets, missed/false targets, TP/FP/FN, precision/recall/F1,
runtime, failures and artifact downloads. Compare exports CSV/JSON. JSON is the
canonical storage. The local server binds to 127.0.0.1.

## Runs, results and failures

```text
runs/<UTC timestamp>-<mode>-<unique suffix>/
  run.json                     schema 2, status, config, provenance, duration
  commands.json                argv, cwd, timeout, stdout/stderr, exit codes
  testcases/<ID>/               manifest/source/assets snapshots
  implementation/              Python/Java implementation snapshots + hashes
  source/                      compiler input snapshot (source cases)
  fixtures/                    generated/compiled ELF and resolved manifest
  binary/                      selected ELF inputs
  disassembly/                 fixture listings or actual objdump output
  raw/                         instruction, raw/High P-code dump + target graph
  ground-truth.json             resolved snapshot + SHA-256
  results.json, summary.md      target-level results
  logs/                        separate stdout/stderr and exception diagnostics
  ghidra/                      isolated project/settings/cache/temp (fresh only)
  neat/                        verified historical fixture CFR export
```

Not every stage exists on failures or verify/export-only jobs. `run.json`
persists even when a stage fails; existing/unsafe output destinations are
rejected before writing. Compiler executable/version/flags and Ghidra
version/revision/command are captured when those stages execute. Fixture runs
explicitly record that no compiler was used. Archived replay is labelled
`ARCHIVED_EXPORT_REPLAY`; it is never presented as fresh Ghidra execution.
The raw dump includes Ghidra's instruction disassembly; the fixture listing is
the deterministic generator listing, not a separate objdump measurement.

`PASS` means all requested analyses returned supported results; `PARTIAL`
means the pipeline completed with one or more project-model rejections;
`FAIL` means execution/configuration/parsing failed. CLI exits nonzero for FAIL.
Each rejected case has `ANALYSIS_REJECTED` and its actual evaluator reason;
metrics are null. This presentation differs deliberately from the historical
harness, which scored refused target arrays as empty. The underlying evaluator
status/targets and all baseline sets remain unchanged. T0 and T7 cause the
six-case default run to be PARTIAL. Baseline-only skips the project evaluator.
Unknown ground truth is never a valid empty target set.

Failures preserve category, message, command/log paths when relevant. Categories
include MISSING_COMPILER, MISSING_GHIDRA, MISSING_TOOL, INVALID_CONFIG,
INVALID_TESTCASE, COMPILE_FAILED, INVALID_ELF, GHIDRA_FAILED, PARSER_FAILED,
GROUND_TRUTH_INVALID, ANALYSIS_REJECTED, TIMEOUT and INTERNAL_ERROR.
`results.json` keeps the existing measurement layout with additive ground truth,
F1 and set differences. Metrics use precision=null for no predicted targets,
recall=null for unknown truth, and F1=2TP/(2TP+FP+FN) when the denominator exists.

## Validation and compatibility

```powershell
python -m unittest discover -s project/tests -v
python -m unittest discover -s benchmark/tests -v
python scripts/verify_workspace.py
python scripts/package_benchmark.py
```

Core unit/integration tests do not need Ghidra; Streamlit AppTest tests are
skipped if the optional dependency is absent. Real-tool smoke measurements and
before/after comparisons are recorded in `../research/archive/validation-snapshots/benchmark-manager-v1.1/`.
The preservation checker requires the full workspace, including historical
files omitted from the minimal reproduction ZIP; run replay/tests in that ZIP.
`scripts/benchmark.py`, old `src/riscv_recovery` imports and the `benchmarks`
package name are compatibility delegates, not independent pipelines. Old
`tests/` discovery runs the original contract tests. Historical commands and
paths in research/archive documents are preserved as evidence; this README is
the active operator guide.
