# Direction A 2-Tier Ablation & DWARF Audit Report

- **Evaluated artifacts**: `324`
- **Class 0+1 non-clean target gap denominator**: `204` (excluded baseline-clean: `1182`)
- **Net algorithmic delta (`Delta = Tier2 - Tier1`)**: `+27` sites (`+13.23` percentage points)

## 1. 3-Column Comparison (Class 0+1 & Safety)

| Metric | Baseline Ghidra 12.1.4 | Tier 1: infra-only | Tier 2: full Direction A |
|---|---:|---:|---:|
| Class 0+1 non-clean recovery (`/204`) | 0 / 204 (0.0%) | 133 / 204 (65.20%) | 160 / 204 (78.43%) |
| Overall Class 0+1 clean (`/1386`) | 1182 / 1386 (85.28%) | 1315 / 1386 (94.88%) | 1342 / 1386 (96.83%) |
| DWARF Cross-Function False Edges (target: `0`) | see `--audit-clean-tables` | 77 | 0 |
| 6b Non-Table Leakage (`/294`: 218 tailcall + 76 other) | 0 / 294 | 0 / 294 | 0 / 294 |
| Per-ELF duration (`p50 / p95`) | n/a | p50=18.049 s / p95=41.874 s (n=324) | p50=17.684 s / p95=39.683 s (n=324) |
| Per-site solver `elapsed_ms` (`p50 / p95`, Class 0+1) | n/a | n/a | p50=6.0 ms / p95=35.8 ms (n=73) |

- **Tier 2 composition on Class 0+1 non-clean**: `CLEANED_BY_INFRA=127`, `RECOVERED_BY_SOLVER (clean)=33`, `recovered_any=171`.
- **Tier 2 per-site solver `elapsed_ms` (all solver-evaluated sites)**: p50=1.0 ms / p95=26.0 ms (n=2034).

## 2. Tier 2 Graph Source Breakdown (`high_pcode` vs `raw_pcode` on Class 0+1 non-clean)

| Graph Source / Stage | Attempted | Recovered Clean | Recovered Any | Refused / Unresolved |
|---|---:|---:|---:|---:|
| `cleaned_by_infra` | 127 | 127 | 127 | 0 |
| `high_pcode` | 53 | 17 | 24 | 29 |
| `raw_pcode` | 20 | 16 | 20 | 0 |
| `no_graph` | 4 | 0 | 0 | 4 |
| `runner_failed` | 0 | 0 | 0 | 0 |

## 3. Breakdown by Baseline `ghidra_status` (Class 0+1 non-clean)

| Baseline `ghidra_status` | Total | Tier 1: infra-only | Tier 2: full | Delta |
|---|---:|---:|---:|---:|
| `DECOMPILER_FAILED` | 141 | 93 (65.96%) | 116 (82.27%) | +23 (+16.31 pp) |
| `PARTIAL_PDB` | 63 | 40 (63.49%) | 44 (69.84%) | +4 (+6.35 pp) |

## 4. Breakdown by Baseline `high_opcode` & Residual Refusals (Class 0+1 non-clean)

| Baseline `high_opcode` | Total | Tier 1: infra-only | Tier 2: full | Delta |
|---|---:|---:|---:|---:|
| `BRANCHIND` | 8 | 0 (0.00%) | 0 (0.00%) | +0 (+0.00 pp) |
| `CALLIND` | 28 | 0 (0.00%) | 18 (64.29%) | +18 (+64.29 pp) |
| `MISSING_HIGH` | 68 | 41 (60.29%) | 48 (70.59%) | +7 (+10.30 pp) |
| `UNDISASSEMBLED` | 100 | 92 (92.00%) | 94 (94.00%) | +2 (+2.00 pp) |

### Residual Non-Recovered Reasons (Tier 2, Class 0+1)

- `CROSS_FUNCTION_TARGET`: `4`
- `EMPTY_OR_DEGENERATE_TABLE`: `3`
- `RECOVERED_BY_SOLVER`: `11`
- `SKIPPED_BASELINE_CLEAN`: `4`
- `UNSAFE_MEMORY_LOAD`: `7`
- `UNSUPPORTED_INPUT`: `15`

## 5. Separate `--audit-clean-tables` Summary (Baseline-Clean Jump Tables)

> Strictly excluded from the Class 0+1 non-clean denominator above.

- **Plugin `F_stakes` audit**: `clean_tables_audited=2315`, `clean_tables_with_cross_function_edges=30`
- **DWARF `.symtab` cross-check**: `clean_tables_audited=2315`, `clean_tables_with_cross_function_edges=24`

Sample DWARF cross-function edges on baseline-clean tables (up to 20):

| Artifact | Cell | Site | Site Func | Target | Target Func |
|---|---|---|---|---|---|
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x800164d4` | `reallymarkobject` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x8001651c` | `reallymarkobject` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x800165ec` | `luaC_fix` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80016cc0` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80016cd0` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80016d1c` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80016d5c` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80016d7c` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80016e20` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80016e44` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80016e68` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x800170f8` | `singlestep` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x800179f4` | `objsize` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80017a00` | `objsize` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80017a08` | `objsize` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80017a10` | `objsize` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80017a18` | `objsize` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80017a28` | `objsize` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80017a38` | `objsize` |
| `lua_switch` | `rv32i_clang_O2` | `0x800165a4` | `luaC_barrierback_` | `0x80017a48` | `objsize` |

## 6. Runner Health & Structured Failures

- **Tier 1 (`infra-only`) statuses**: `{"OK": 324}`
- **Tier 2 (`full`) statuses**: `{"OK": 324}`
- **Failed artifact passes**: `0`
