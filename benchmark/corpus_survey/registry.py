"""Corpus repository registry, RV32 build matrix, and live environment preflight."""
from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import subprocess

from benchmark.core.config import ghidra_home, load_config, resolve_path, tool_path
from benchmark.core.models import BenchmarkError
from benchmark.core.toolchain import backend, find_wsl_tool, probe

SYSROOT_DIR = "/usr/riscv64-unknown-elf"
SYSROOT_INCLUDE_DIR = "/usr/riscv64-unknown-elf/include"
SYSROOT_STRING_H = "/usr/riscv64-unknown-elf/include/string.h"


@dataclass(frozen=True)
class RepoSpec:
    id: str
    group: str
    batch: int
    url: str
    variant: str = "default"
    fallback_for: str | None = None
    clone_subdir: str | None = None

    @property
    def repo_dir_name(self) -> str:
        return self.clone_subdir or self.id

    def repo_dir(self, corpus_root: Path) -> Path:
        return Path(corpus_root) / self.repo_dir_name


@dataclass(frozen=True)
class BuildCell:
    arch: str
    compiler: str
    opt: str
    pic: bool

    @property
    def cell_id(self) -> str:
        suffix = "_pic" if self.pic else ""
        return f"{self.arch}_{self.compiler}_{self.opt}{suffix}"


_DEFAULT_REPOS: tuple[RepoSpec, ...] = (
    # Batch 1 (pilot)
    RepoSpec("embench-iot", "embedded_rtos", 1, "https://github.com/embench/embench-iot"),
    RepoSpec("coremark", "embedded_rtos", 1, "https://github.com/eembc/coremark"),
    RepoSpec("coremqtt", "callback_security", 1, "https://github.com/FreeRTOS/coreMQTT"),
    # Batch 2 (full corpus)
    RepoSpec("zlib", "parser_compression", 2, "https://github.com/madler/zlib"),
    RepoSpec("picohttpparser", "parser_compression", 2, "https://github.com/h2o/picohttpparser"),
    RepoSpec(
        "lua_switch",
        "vm_interpreter",
        2,
        "https://github.com/lua/lua",
        variant="switch",
        clone_subdir="lua",
    ),
    RepoSpec(
        "lua_jumptable",
        "vm_interpreter",
        2,
        "https://github.com/lua/lua",
        variant="jumptable",
        clone_subdir="lua",
    ),
    RepoSpec("freertos_kernel", "embedded_rtos", 2, "https://github.com/FreeRTOS/FreeRTOS-Kernel"),
    RepoSpec("mbedtls", "callback_security", 2, "https://github.com/Mbed-TLS/mbedtls"),
    # Approved fallback
    RepoSpec(
        "mongoose",
        "callback_security",
        2,
        "https://github.com/cesanta/mongoose",
        fallback_for="mbedtls",
    ),
)


def default_repos(batch: int | None = None, include_fallbacks: bool = False) -> list[RepoSpec]:
    if batch is not None and (isinstance(batch, bool) or not isinstance(batch, int) or batch not in {1, 2}):
        raise ValueError(f"batch must be 1, 2, or None; got {batch!r}")
    repos = []
    for spec in _DEFAULT_REPOS:
        if not include_fallbacks and spec.fallback_for is not None:
            continue
        if batch is not None and spec.batch != batch:
            continue
        repos.append(spec)
    return repos


def default_build_matrix(mode: str = "full") -> list[BuildCell]:
    if mode == "pilot":
        arches = ("rv32imac",)
    elif mode == "full":
        arches = ("rv32i", "rv32imac")
    else:
        raise ValueError(f"mode must be 'pilot' or 'full'; got {mode!r}")

    cells: list[BuildCell] = []
    for arch in arches:
        for compiler in ("gcc", "clang"):
            for opt, pic in (("O2", False), ("Os", False), ("O2", True)):
                cells.append(BuildCell(arch=arch, compiler=compiler, opt=opt, pic=pic))
    return cells


def resolve_tool(config: dict, name: str, candidates: list[str] | None = None) -> str | None:
    """Resolve toolchain binary without hitting tool_path() KeyError for extra tools."""
    if name in {"gcc", "clang", "objdump", "readelf"}:
        return tool_path(config, name)

    configured = (config.get("tools") or {}).get(name)
    lookup = [configured] if configured else list(candidates or [name])
    current_backend = backend(config)
    for candidate in lookup:
        if current_backend == "wsl":
            found = find_wsl_tool(config, candidate)
            if found:
                return found
            continue
        found = shutil.which(str(candidate))
        if not found and (Path(str(candidate)).is_absolute() or len(Path(str(candidate)).parts) > 1):
            path = resolve_path(candidate)
            found = str(path) if path.is_file() else None
        if found:
            return found
    return None


def _probe_ok(config: dict, cmd: list[str]) -> tuple[bool, str]:
    try:
        proc = probe(config, cmd)
    except (OSError, subprocess.SubprocessError, BenchmarkError) as exc:
        return False, str(exc)
    output = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode == 0, output


def run_preflight(config: dict | None = None) -> dict:
    """Verify Gate G0 prerequisites: git, gcc, clang + sysroot <string.h>, addr2line, readelf, objdump, Ghidra."""
    cfg = config if config is not None else load_config()
    current_backend = backend(cfg)
    checks: list[dict] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})

    # 1. git
    git_path = resolve_tool(cfg, "git", ["git"])
    if not git_path:
        add("git", False, f"git unavailable under {current_backend} backend")
    else:
        ok, output = _probe_ok(cfg, [git_path, "--version"])
        add("git", ok, f"{git_path}: {output}".strip())

    # 2. gcc
    gcc_path = tool_path(cfg, "gcc")
    if not gcc_path:
        add("gcc", False, f"tools.gcc unavailable under {current_backend} backend")
    else:
        ok, output = _probe_ok(cfg, [gcc_path, "-dumpmachine"])
        is_riscv = ok and "riscv" in output.lower()
        detail = f"{gcc_path}: {output}" if is_riscv else f"{gcc_path}: expected RISC-V target, got: {output}"
        add("gcc", is_riscv, detail)

    # 3. clang + sysroot <string.h>
    clang_path = tool_path(cfg, "clang")
    if not clang_path:
        add("clang", False, f"tools.clang unavailable under {current_backend} backend")
        add("clang_sysroot", False, "clang unavailable; cannot check sysroot <string.h>")
    else:
        ok, output = _probe_ok(cfg, [clang_path, "--version"])
        first_line = output.splitlines()[0] if output else ""
        add("clang", ok, f"{clang_path}: {first_line}".strip())

        null_dev = "nul" if current_backend == "native" and os.name == "nt" else "/dev/null"
        sysroot_cmd = [
            clang_path,
            "--target=riscv32-unknown-elf",
            f"--sysroot={SYSROOT_DIR}",
            "-isystem",
            SYSROOT_INCLUDE_DIR,
            "-include",
            "string.h",
            "-E",
            "-x",
            "c",
            null_dev,
        ]
        s_ok, s_output = _probe_ok(cfg, sysroot_cmd)
        header_found = s_ok and SYSROOT_STRING_H in s_output
        if header_found:
            add("clang_sysroot", True, f"Resolved {SYSROOT_STRING_H}")
        else:
            add("clang_sysroot", False, f"Failed resolving {SYSROOT_STRING_H}: {s_output}")

    # 4. addr2line (never via tool_path to avoid KeyError)
    addr2line_candidates = ["riscv32-unknown-elf-addr2line", "riscv64-unknown-elf-addr2line", "llvm-addr2line", "addr2line"]
    if gcc_path and gcc_path.endswith("-gcc"):
        addr2line_candidates.insert(0, gcc_path[:-4] + "-addr2line")
    addr2line_path = resolve_tool(cfg, "addr2line", addr2line_candidates)
    if not addr2line_path:
        add("addr2line", False, f"addr2line unavailable under {current_backend} backend")
    else:
        ok, output = _probe_ok(cfg, [addr2line_path, "--version"])
        first_line = output.splitlines()[0] if output else ""
        add("addr2line", ok, f"{addr2line_path}: {first_line}".strip())

    # 5. readelf
    readelf_path = tool_path(cfg, "readelf")
    if not readelf_path:
        add("readelf", False, f"tools.readelf unavailable under {current_backend} backend")
    else:
        ok, output = _probe_ok(cfg, [readelf_path, "--version"])
        first_line = output.splitlines()[0] if output else ""
        add("readelf", ok, f"{readelf_path}: {first_line}".strip())

    # 6. objdump
    objdump_path = tool_path(cfg, "objdump")
    if not objdump_path:
        add("objdump", False, f"tools.objdump unavailable under {current_backend} backend")
    else:
        opt = "--version" if "llvm" in Path(objdump_path).name.lower() else "-i"
        ok, output = _probe_ok(cfg, [objdump_path, opt])
        is_riscv = ok and "riscv" in output.lower()
        detail = f"{objdump_path}: RISC-V supported" if is_riscv else f"{objdump_path}: RISC-V missing in {output}"
        add("objdump", is_riscv, detail)

    # 7. Ghidra 12.1.4
    target_version = cfg.get("ghidra_version", "12.1.4")
    try:
        home = ghidra_home(cfg, version=target_version)
        add("ghidra", True, f"{target_version} at {home}")
    except (BenchmarkError, ValueError, OSError) as exc:
        add("ghidra", False, str(exc))

    return {
        "ok": all(item["ok"] for item in checks),
        "backend": current_backend,
        "checks": checks,
    }
