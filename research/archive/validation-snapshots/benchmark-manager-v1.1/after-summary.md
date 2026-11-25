# Benchmark result

Measurement: FRESH_GHIDRA_ANALYSIS

Model rejections have null metrics and are not successful empty answers.

| Testcase | Baseline targets | Project targets | Project status / reason |
|---|---|---|---|
| T0_table | ['0x10060', '0x10080', '0x100a0'] | [] | REFUSED / UNSUPPORTED_INPUT |
| T1_phi2 | ['0x10060', '0x10080'] | ['0x10060', '0x10080'] | FINITE_UNDER_MODEL /  |
| T2_phi3 | ['0x10060', '0x10080', '0x100a0'] | ['0x10060', '0x10080', '0x100a0'] | FINITE_UNDER_MODEL /  |
| T3_nested | ['0x10080', '0x100a0'] | ['0x10060', '0x10080', '0x100a0'] | FINITE_UNDER_MODEL /  |
| T4_phi3_affine | ['0x10060', '0x10080', '0x100a0'] | ['0x10060', '0x10080', '0x100a0'] | FINITE_UNDER_MODEL /  |
| T7_unknown | [] | [] | REFUSED / UNSUPPORTED_INPUT |
