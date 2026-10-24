# Benchmark Manager v1.1 — completion record, 2026-10-18

The requested ownership and manager implementation is in place. Source facts
below describe inspected code; experiment facts are recorded in
`validation.json`, `tests.log`, and the saved before/after run/result documents.
No compiler-corpus finding or new recovery algorithm is claimed.

1. **Final relevant tree.** Root `README.md` and `project_tree.txt` describe the
   current tree. The primary owners are `project/src/riscv_recovery/`, `benchmark/{core,harness,testcases,
   generators,rv32i-edgecases,ghidra_scripts,configs,reference,ui,tests,runs,
   exports,integrations}`, `research/{analysis,docs,validation}` and
   `workspace/{maintenance,legacy-tools,legacy}`. Large `.local/`, historical
   `archive/`, `runs/` and `output/` stay at their original locations.

2. **Migration summary.** Classified responsibilities before moving. Captured
   old tests, replay and fresh Ghidra results first; wrote `migration-plan.md`.
   Fourteen moves/copies were recorded in `workspace/ownership-migration.json`.
   Its pre-move inventory covered 207 files including Python caches. The final
   checker verifies 191 unchanged files; eight active adapters/support files
   were intentionally adapted and eight cache files are excluded from checks.

3. **Moved paths.** `src -> project/src`; `benchmarks -> benchmark`;
   `tests -> benchmark/tests`; `tools/ghidra -> benchmark/ghidra_scripts`;
   `config -> benchmark/configs`; `integrations -> benchmark/integrations`;
   `results/reference -> benchmark/reference`;
   `results/validation -> research/validation`;
   `analysis -> research/analysis`; `docs -> research/docs`;
   `tools/legacy -> workspace/legacy-tools`;
   the previous one-time migration helper moved to `workspace/legacy/`;
   preservation/package helpers moved to `workspace/maintenance/`.
   `docs/` was fully copied and verified, but some originals remain because
   Windows blocked moving an open PDF. No document viewer was closed.

4. **Responsibility splits.** The old harness's `execute(args)` orchestration
   was replaced by `core/runner.py`. Models, configuration, compiler commands,
   Ghidra command construction, process logging, storage and presentation now
   have small core modules. The established byte oracle, measurement parser and
   CFR code remain in `harness/`. The baseline comparison contract was copied
   into benchmark reference ownership; runtime no longer reads research notes.
   Standalone evaluator tests were added under project ownership. The evaluator
   implementation itself is byte-identical to the pre-migration input.

5. **Runner architecture.** CLI, GUI, compatibility CLI and matrix jobs call
   `BenchmarkRunner.run(RunConfig) -> RunResult`. One Ghidra invocation helper
   serves fresh runs. Every job gets a unique run directory, source/manifest
   and implementation snapshots/hashes, effective configuration, binary,
   ground-truth snapshot, commands, logs, results and structured failures.

6. **Testcase schema.** `benchmark/testcases/<ID>/testcase.json` plus local
   source/assets. Schema version 1 supports source `.c/.s/.S`, fixture IDs,
   address/label site definitions, FINITE/UNKNOWN ground truth, address/label
   targets, compiler/optimization allowlists, description/tags/notes/provenance.
   Six fixture manifests retain the original bytes/site/ground-truth contracts.
   They remain read-only in the GUI. Arbitrary source ground truth is explicitly
   user-declared; symbol/file-mapping checks are not a reachability proof.

7. **CLI.** `python -m benchmark.cli doctor|list|show|run|run-all|replay|verify|
   export-cfr|results|ui`. `show` takes a testcase ID; `run`/`replay` take an
   optional ID. `run MyCase --compiler gcc --opt O2 --version 12.1.4` selects
   source-run parameters. No ID selects the pinned suite; `run-all` expands
   ordinary jobs. See `benchmark/README.md` for the full options.

8. **GUI startup.** `python -m benchmark.cli ui`, after installing
   `benchmark/requirements-ui.txt`. In this workspace Streamlit 1.66.0 is
   installed privately under `.local/python`. Setup has auto-detect/validate/
   save; testcase management includes source editing/clone/confirmed archive;
   run configuration has single/matrix jobs; results include metrics, failures,
   source/command/log/binary/P-code downloads and CSV/JSON comparisons. A test
   server started at 127.0.0.1:8513 and returned HTTP 200. It is stopped after
   verification; use the startup command for normal work.

9. **Tests performed.** Before migration: 10 original contracts, 12.1.4 replay
   and fresh 12.1.4 Ghidra. After migration: 29 benchmark tests passed, including
   two real Streamlit AppTest checks; two standalone project tests passed.
   Covered manifest/config precedence, command construction, tool discovery,
   ELF validation, metrics, run storage, serialization, stdout/stderr, timeout,
   missing tools, parser failure, source-case integration with explicitly mocked
   compiler/Ghidra, baseline-only behavior and ground-truth preservation.
   Both pinned versions replayed. The UI replay test used the actual core and
   actual archived exports. The preservation checker passed. A reproduction ZIP
   was extracted to another directory and invoked from a different working
   directory: replay passed; 29 tests ran, with the two optional GUI tests
   correctly skipped because Streamlit was not bundled there. No test result
   was substituted for real Ghidra execution.

10. **Before/after smoke result.** Fresh Ghidra 12.1.4:
    `runs/20261018T100849Z-run-9372df` before versus
    `benchmark/runs/20261018T144608Z-run-a3163d83` after. All six binary hashes,
    baseline target sets, evaluator targets, statuses and refusal reasons
    matched. T3 remains baseline `{0x10080,0x100a0}`, project/ground truth
    `{0x10060,0x10080,0x100a0}`. An additional fresh post-move run also passed
    reference comparison. Runtime is recorded but these few runs are not a
    performance benchmark. The presentation now labels model rejection with
    `ANALYSIS_REJECTED`, null metrics and PARTIAL overall status, replacing the
    old harness's empty-array scoring/PASS presentation. Baseline semantics and
    evaluator behavior were not changed. Unknown truth remains unscored.

11. **Compatibility wrappers.** `scripts/benchmark.py` delegates to the new CLI;
    `scripts/package_benchmark.py` delegates to the relocated packaging helper;
    `src/riscv_recovery/__init__.py` redirects the old source import path;
    `benchmarks/__init__.py` aliases the new package; old `tests/` discovery
    delegates to the original ten contracts. These do not implement a second
    execution pipeline. Historical documents retain old commands/paths as
    evidence; root and benchmark READMEs are authoritative for operation.

12. **Archives / retained items.** Previous completed migration helper archived
    under `workspace/legacy/`; the current one-time helper is retained there
    too. Original handoff text is `CHAT_CONTEXT.before.md`. Deleted source
    testcases are archived with unique names and their old runs are untouched.
    Existing runs, output packages, report history, Ghidra caches and old
    experiment archives were not deleted. Partial original `docs/` remains
    explicitly documented. No external Ghidra files were modified.

13. **Unverified / existing limitations.** No real RV32I GCC/Clang compile was
    possible: a cross compiler and compatible objdump are absent. Host MinGW
    tools are rejected or flagged, rather than used to claim an RV32I run.
    Source command/integration/failure tests are distinct from real compiler
    validation. Only Ghidra 12.1.4 is installed, so 12.0.4 was replayed, not run
    fresh here. Legacy Java audit, official SUNBench25 container and LaTeX
    rebuild were not rerun; related sources/evidence were hash-preserved.
    An older migration manifest references one DOCX which was already absent
    from this task's initial inventory; it was neither deleted nor restored.

14. **Deliberate deviations.** JSON manifests avoid a YAML dependency. Existing
    harness/generator/fixture substructures were preserved. Large legacy runs,
    archive and exports remain at their historical root paths; new runs go
    under benchmark ownership. Pinned fixtures are locked in the GUI; normal
    source cases support editing and confirmed deletion. Matrix execution is
    synchronous and updates progress between jobs. One selected indirect-jump
    site is supported per source testcase. Compiler testcase replay/CFR export
    is deliberately not presented as validated; historical fixture replay/CFR
    remains supported. Open-document locks prevented removal of every old
    `docs/` original, but the full research copy was verified. These choices
    preserve research evidence and keep the implementation thesis-sized.
