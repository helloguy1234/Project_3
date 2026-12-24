#!/usr/bin/env bash
set -euo pipefail

tool="${RISCV_OBJDUMP:-}"

if [[ -z "$tool" ]]; then
  if command -v riscv64-unknown-elf-objdump >/dev/null 2>&1; then
    tool="riscv64-unknown-elf-objdump"
  elif command -v riscv64-linux-gnu-objdump >/dev/null 2>&1; then
    tool="riscv64-linux-gnu-objdump"
  else
    echo "[ERROR] Cannot find a RISC-V objdump tool in WSL." >&2
    exit 1
  fi
fi

if [[ $# -eq 0 ]]; then
  cat <<'EOF'
Usage:
  rv32i-baremetal-objdump.sh [objdump options] <file>

Examples:
  scripts/wsl/rv32i-baremetal-objdump.sh -d benchmark/rv32i-edgecases/T3_nested.elf
  scripts/wsl/rv32i-baremetal-objdump.sh -D -M no-aliases benchmark/rv32i-edgecases/T3_nested.elf
  scripts/wsl/rv32i-baremetal-objdump.sh -s -j .rodata benchmark/rv32i-edgecases/T3_nested.elf
EOF
  exit 1
fi

exec "$tool" "$@"
