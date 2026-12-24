#!/usr/bin/env bash
set -euo pipefail

tool="${RISCV_READELF:-}"

if [[ -z "$tool" ]]; then
  if command -v riscv64-unknown-elf-readelf >/dev/null 2>&1; then
    tool="riscv64-unknown-elf-readelf"
  elif command -v riscv64-linux-gnu-readelf >/dev/null 2>&1; then
    tool="riscv64-linux-gnu-readelf"
  else
    echo "[ERROR] Cannot find a RISC-V readelf tool in WSL." >&2
    exit 1
  fi
fi

if [[ $# -eq 0 ]]; then
  cat <<'EOF'
Usage:
  rv32i-baremetal-readelf.sh [readelf options] <file>

Examples:
  scripts/wsl/rv32i-baremetal-readelf.sh -h -S benchmark/rv32i-edgecases/T3_nested.elf
  scripts/wsl/rv32i-baremetal-readelf.sh -s benchmark/rv32i-edgecases/T3_nested.elf
EOF
  exit 1
fi

exec "$tool" "$@"
