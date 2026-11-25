# WSL RISC-V toolchain follow-up — 2026-10-18

The previous tool inventory checked Windows PATH and missed the existing WSL
installation. `kali-linux` contains RISC-V GCC 15.2.0, Clang 21.1.8, RISC-V
binutils 2.46 and readelf 2.46. GCC's multilib list explicitly includes
`rv32i/ilp32`. LLD was not found; Clang was tested with the installed RISC-V GNU
linker. These are observed tool/version facts, not assumptions about availability.

The benchmark now supports `toolchain.backend: native|wsl` and an optional
`toolchain.distribution`. Windows drive paths are converted by `wslpath`;
compiler, objdump and readelf execute through argument-vector WSL commands.
Python, Streamlit and Ghidra remain on Windows. Setup exposes the backend and
distribution; Auto Detect/Validate use that selection. Machine configuration
is saved only in ignored `benchmark/configs/benchmark.local.json`.
The portable example is `benchmark/configs/benchmark.wsl.example.json`.

Run with the current local configuration:

```powershell
python -m benchmark.cli doctor
python -m benchmark.cli run S3_nested_assembled --compiler gcc --opt O0
python -m benchmark.cli run S3_nested_assembled --compiler clang --opt O2 --extra-flag=--ld-path=/usr/bin/riscv64-unknown-elf-ld
```

Real compilation exposed a linker assumption missed by command-only tests:
this GCC's picolibc specs inject a board script with a `flash` region. Merely
passing `-Ttext=0x10000`, or `-Xlinker -T`, did not suppress that script. Source
compilation now passes a driver-level `-T` with the snapshotted benchmark-owned
`configs/rv32i.ld`. The code segment starts at 0x10000; read/write data is placed
in a separate segment. The installed compiler, picolibc and Ghidra trees were
not modified. Both failed attempts remain preserved under `benchmark/runs/`.

`S3_nested_assembled` is a **new, separately identified assembly-source case**;
the original T3 fixture and ground truth remain unchanged. Results:

| Measurement | GCC 15.2.0 / O0 | Clang 21.1.8 / O2 |
|---|---|---|
| Run | `20261018T145818Z-run-2915954e` | `20261018T145904Z-run-6b68c618` |
| Fresh Windows Ghidra | 12.1.4 | 12.1.4 |
| Baseline targets | 0x10080, 0x100a0 | 0x10080, 0x100a0 |
| Project targets | 0x10060, 0x10080, 0x100a0 | 0x10060, 0x10080, 0x100a0 |
| Independent byte-oracle partition | 25 input pairs, passed | 25 input pairs, passed |
| Witness for missing 0x10060 | a0=1, a1=0 | a0=1, a1=0 |
| Final status | PASS | PASS |

The oracle reads the emitted ELF bytes independently of compiler listings and
checks executable landing code. Both full run records have an added
`independent_validation` artifact/hash. `validation.json`, compiler-specific
run/result/command records and oracle results here preserve the measurement.

This validates the compiler-driver/assembler/linker/ELF/Ghidra path. `-O0` and
`-O2` are recorded command settings; this assembly source does not establish
anything about a C optimizer's pattern generation. No C optimizer corpus,
frequency of nested merges, broader soundness or new algorithm result is claimed.

Verification after this change: **35 benchmark tests and 2 standalone artifact
tests passed**, including native regression, six WSL adapter/doctor unit checks
with mocked tool processes, source integration and the two real Streamlit
AppTest cases. These local tests do not require WSL. Real GCC/Clang/Ghidra runs
above are separate external-tool validation. The preservation checker still
verifies 191 unchanged files, including the project algorithm, pinned ELF/ground
truth, reference exports, evidence, template and thesis source.
