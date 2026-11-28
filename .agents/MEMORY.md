# Project Memory — RV32I / Ghidra Thesis Workspace

- **Strategic Decision (`2026-11-28`, Station S4):** User locked **Direction A (Level A2)** (`T-20261128-01`, ~4-week timeline): upgrade `project/src/` into a **3-Stage Hybrid (BPA `.rodata` block + Finite-Set code-offset) Evaluator** with **Compensatory Disassembly + Raw P-code Fallback**, targeting the `204/640` non-clean intraprocedural **Class `0+1`** jump-table sites from `full-v1` (preserving 12/12 controlled fixtures, sound refusals on `6b`, and keeping `lua_jumptable -fPIC` `295` Class `2b` sites out of mandatory scope).
- **Four Empirical Walls for Direction A (`full-v1` `sites.jsonl`):**
  1. **[RESOLVED -> `direction-a-four-walls-solutions.md`]** `168/204` (`82.35%`) Class `0+1` failures lack `HighFunction` (`100` `UNDISASSEMBLED`, `62` `MISSING_HIGH` without `Function` [`44` `PARTIAL_PDB` + `18` `DECOMPILER_FAILED`], `6` `MISSING_HIGH` with `Function`), while `204/204` have untruncated `raw_graph` and `Pass 1B` had `0/2,351` DWARF false-positive garbage sites -> Solution: `.text` compensatory disassembly + 4 FP barriers, Read-side `HighPcode`/`RawPcode` Adapters -> `Unified Def-Use Graph`, Write-side `DisassembleCommand` + `CreateFunctionCmd`/`fixupFunctionBody` + `JumpTable.writeOverride`, evaluated via 2-tier Ablation Study + 3 FP propagation metrics (`direction-a-ablation-study-design.md`).
  2. **[RESOLVED -> `direction-a-four-walls-solutions.md`]** `34/204` `HighFunction` refusals fail in Stage 1 (`CALL`: 12, `INDIRECT`: 10, `INPUT`: 8, etc.) -> Exact-First, Block-Fallback at `LOAD(.rodata)`: activates Stage-1 cut ONLY on Classes `0` & `1` (`C1=Yes ∧ C2=Yes`), lightweight SJA-style `table_base + index_expr` extraction + `local_guard` before BPA block fallback, plus `SUBPIECE` and ELF Section Header `.rodata` detection (resolving `DE-09`).
  3. **[PENDING]** `47.1%` (`557/1,182`) clean Class `0+1` tables have `> 8` targets (`p50=8, p90=14, max=85`) and use `1/2/4`-byte entries -> split `K_phi = 8` vs `K_table = 128` and support `1/2/4`-byte `.rodata` loads.
  4. **[PENDING]** Stripped `.rodata` table bounds require a 3-tier **Table Boundary Oracle** (local guard + `.rodata` xref/symbol + `.text` alignment/instruction/function-scope validity) for `0` cross-function false edges.

## Overflow Memory Topics
- Root durable state: [memory/CONTEXT.md](memory/CONTEXT.md)
- Active task (`T-20261128-01`): [memory/TASK.md](memory/TASK.md)
- Institutional traps (`DE-01`..`DE-11`): [memory/DEAD_ENDS.md](memory/DEAD_ENDS.md)
- Chronological milestone log: [memory/WORKLOG.md](memory/WORKLOG.md)
