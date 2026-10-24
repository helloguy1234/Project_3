# Thesis artifact

`src/riscv_recovery/finite_set.py` is the existing finite-set feasibility
prototype. Its algorithm was moved without changing its bytes. It accepts an
exported def-use graph and returns either `FINITE_UNDER_MODEL` or `REFUSED` with
a reason. It uses only the Python standard library and has no dependency on
benchmark infrastructure or research documents.

From the workspace root:

```powershell
$env:PYTHONPATH = (Resolve-Path project/src).Path
python -c "from riscv_recovery.finite_set import evaluate; print(evaluate({'root': 0, 'nodes': [{'id': 0, 'size': 4, 'constant': '65536'}]}))"
python -m unittest discover -s project/tests -v
```

The default experimental bounds remain K=8, budget=200, max_depth=100.
This artifact does not write Ghidra references/overrides and is not a complete
Ghidra extension, a general memory analysis or a whole-program soundness proof.
Fixture generation, Ghidra export scripts, ground truth and evaluation belong to
`../benchmark/`. Put future project build outputs in `build/`.
