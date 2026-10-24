# RV32I benchmark result

Ghidra: 12.1.4; K=8; node budget=200.

| Case | Baseline | Baseline TP/FP/FN | Finite set | Finite-set status |
|---|---|---|---|---|
| T0_table | Correct | 3/0/0 | Empty | REFUSED: UNSUPPORTED_INPUT |
| T1_phi2 | Correct | 2/0/0 | Correct | FINITE_UNDER_MODEL:  |
| T2_phi3 | Correct | 3/0/0 | Correct | FINITE_UNDER_MODEL:  |
| T3_nested | Under | 2/0/1 | Correct | FINITE_UNDER_MODEL:  |
| T4_phi3_affine | Correct | 3/0/0 | Correct | FINITE_UNDER_MODEL:  |
| T7_unknown | NotScored | not scored | NotScored | REFUSED: UNSUPPORTED_INPUT |

Replay uses archived exports; only a fresh run executes Ghidra.
No reference override is written. Decompiler warnings are separate from target-set metrics.
T7 is unknown ground truth and is excluded from finite-set scoring.
