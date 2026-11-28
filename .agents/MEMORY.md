# Project Memory — RV32I / Ghidra Thesis Workspace

- **Strategic Decision (`2026-11-28`, Station S4):** User locked **Direction A (Level A2)** (`T-20261128-01`, ~4-week timeline): upgrade `project/src/` into a **3-Stage Hybrid (BPA `.rodata` block + Finite-Set code-offset) Evaluator** with **Compensatory Disassembly + Raw P-code Fallback**, targeting the `204/640` non-clean intraprocedural **Class `0+1`** jump-table sites from `full-v1` (preserving 12/12 controlled fixtures, sound refusals on `6b`, and keeping `lua_jumptable -fPIC` `295` Class `2b` sites out of mandatory scope).
- **Four Empirical Walls for Direction A (`full-v1` `sites.jsonl`):**
  1. `168/204` (`82.35%`) Class `0+1` failures lack `HighFunction` (`100` `UNDISASSEMBLED`, `68` `MISSING_HIGH`), while `204/204` have untruncated `raw_graph` -> requires Disassemble + Raw P-code fallback.
  2. `34/204` `HighFunction` refusals fail in Stage 1 (`CALL`: 12, `INDIRECT`: 10, `INPUT`: 8, etc.) -> cut backward slice at `LOAD(.rodata)` (resolving `DE-09`).
  3. `47.1%` (`557/1,182`) clean Class `0+1` tables have `> 8` targets (`p50=8, p90=14, max=85`) and use `1/2/4`-byte entries -> split `K_phi = 8` vs `K_table = 128` and support `1/2/4`-byte `.rodata` loads.
  4. Stripped `.rodata` table bounds require a 3-tier **Table Boundary Oracle** (local guard + `.rodata` xref/symbol + `.text` alignment/instruction/function-scope validity) for `0` cross-function false edges.

## Overflow Memory Topics
- Root durable state: [memory/CONTEXT.md](memory/CONTEXT.md)
- Active task (`T-20261128-01`): [memory/TASK.md](memory/TASK.md)
- Institutional traps (`DE-01`..`DE-11`): [memory/DEAD_ENDS.md](memory/DEAD_ENDS.md)
- Chronological milestone log: [memory/WORKLOG.md](memory/WORKLOG.md)
