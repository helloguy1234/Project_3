# Thesis artifact

`src/riscv_recovery/finite_set.py` is the finite-set BPA-Lite evaluator
prototype. It accepts an exported High P-code def-use graph and returns either
`FINITE_UNDER_MODEL` or `REFUSED` with a structured reason. It supports
`BlockMemory` (`LOAD` on read-only `.rodata` vs `UNSAFE_MEMORY_LOAD` on
writable `PF_W` segments), dynamic RV32I/RV32C 2-byte or 4-byte instruction
alignment (`RV32_ALIGNMENT`), and `INT_NOTEQUAL`/`INT_EQUAL` transfer
functions, using only the Python standard library with no dependency on
benchmark infrastructure or research documents.

`src/riscv_recovery/RV32IBPARecoveryPlugin.java` is the standalone Ghidra
Java script (`GhidraScript`) implementing the equivalent BPA-Lite logic for
Ghidra 12.1.4 (GUI or `analyzeHeadless -postScript`), adding `COMPUTED_JUMP`
references and `JumpTable.writeOverride` with `CreateFunctionCmd.fixupFunctionBody`.

From the workspace root:

```powershell
$env:PYTHONPATH = (Resolve-Path project/src).Path
python -c "from riscv_recovery.finite_set import evaluate; print(evaluate({'root': 0, 'nodes': [{'id': 0, 'size': 4, 'constant': '65536'}]}))"
python -m unittest discover -s project/tests -v
```

Main Python entry point: `evaluate(graph, k=8, budget=200, max_depth=100, memory=None, alignment=None)`.
All 10/10 unit tests pass in `tests/test_finite_set.py`.
Scope limits: intra-procedural analysis within $K=8$; integration as a
background `AutoAnalysisManager` (`AbstractAnalyzer`) is deferred future work
due to multi-threaded `ProgramDB` transaction lock contention; this artifact is
not a general whole-program soundness proof. Fixture generation, Ghidra export
scripts, ground truth and evaluation belong to `../benchmark/`. Put future
project build outputs in `build/`.
