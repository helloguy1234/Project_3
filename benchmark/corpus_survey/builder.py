"""Dual-ELF RV32 cross-compilation builder and VMA-invariance validator."""
from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path
import posixpath
import re
import struct
import subprocess
import time

from benchmark.core.config import tool_path
from benchmark.core.models import BenchmarkError
from benchmark.core.process import invoke
from benchmark.core.toolchain import backend, tool_command, wsl_path

from .registry import (
    BuildCell,
    SYSROOT_DIR,
    SYSROOT_INCLUDE_DIR,
    default_repos,
    resolve_tool,
)

_ELF_MAGIC = b"\x7fELF\x01\x01\x01"
_ET_EXEC = 2
_EM_RISCV = 243
_EV_CURRENT = 1
_PT_LOAD = 1
_PF_X = 0x1
_EF_RISCV_RVC = 0x1

_READELF_FUNC_RE = re.compile(
    r"^\s*\d+:\s+([0-9a-fA-F]+)\s+\S+\s+FUNC\s+\S+\s+\S+\s+(\S+)(?:\s+(.*))?$"
)
_ADDR_LINE_RE = re.compile(r"^0x[0-9a-fA-F]+$")
_DISCRIMINATOR_RE = re.compile(r"\s+\(discriminator\s+\d+\)\s*$")


@dataclass(frozen=True)
class BuildRecipe:
    repo_id: str
    c_files: list[str]
    include_dirs: list[str]
    defines: list[str]
    extra_cflags: list[str]
    generated_headers: dict[str, str]
    extra_stub_c: str
    recipe_id: str | None = None
    sub_name: str | None = None
    gcc_extra_cflags: list[str] | None = None

    @property
    def artifact_id(self) -> str:
        return self.recipe_id or self.repo_id


@dataclass(frozen=True)
class ElfPairCheck:
    ok: bool
    reason: str | None
    text_sha256: str
    load_segments: list[tuple[int, int, int, int]]
    corpus_symbol_count: int
    is_rvc: bool


@dataclass(frozen=True)
class BuildArtifact:
    repo_id: str
    cell_id: str
    status: str
    debug_elf: Path | None
    stripped_elf: Path | None
    check: ElfPairCheck | None
    error: str | None
    recipe_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "repo_id": self.repo_id,
            "recipe_id": self.recipe_id,
            "artifact_id": self.recipe_id or self.repo_id,
            "cell_id": self.cell_id,
            "status": self.status,
            "debug_elf": str(self.debug_elf) if self.debug_elf is not None else None,
            "stripped_elf": str(self.stripped_elf) if self.stripped_elf is not None else None,
            "check": asdict(self.check) if self.check is not None else None,
            "error": self.error,
        }


class _ElfParseError(ValueError):
    """Raised internally when an ELF32 file is missing or malformed."""


def _safe_config(config: dict) -> dict:
    tools = config.get("tools")
    if isinstance(tools, dict):
        return config
    return {**config, "tools": tools or {}}


def _resolve_prefixed_tool(config: dict, name: str, gcc_path: str | None, defaults: list[str]) -> str | None:
    candidates = list(defaults)
    if gcc_path and gcc_path.endswith("-gcc"):
        candidates.insert(0, gcc_path[:-4] + f"-{name}")
    return resolve_tool(config, name, candidates)


def _safe_slug(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("_")
    return cleaned or "item"


def compile_object_argv(
    compiler: str,
    cell: BuildCell,
    src_wsl: str,
    obj_wsl: str,
    includes_wsl: list[str],
    defines: list[str],
    extra_cflags: list[str],
) -> list[str]:
    is_clang = Path(compiler).name.lower().startswith("clang")
    argv = [compiler]
    if is_clang:
        argv.extend(
            [
                "--target=riscv32-unknown-elf",
                f"-march={cell.arch}",
                "-mabi=ilp32",
                f"--sysroot={SYSROOT_DIR}",
                "-isystem",
                SYSROOT_INCLUDE_DIR,
            ]
        )
    else:
        argv.extend([f"-march={cell.arch}", "-mabi=ilp32"])

    argv.append(f"-{cell.opt}")
    if cell.pic:
        argv.append("-fPIC")
    argv.extend(["-g", "-c"])
    argv.extend(f"-I{inc}" for inc in includes_wsl)
    argv.extend(f"-D{define}" for define in defines)
    argv.extend(extra_cflags)
    argv.extend([src_wsl, "-o", obj_wsl])
    return argv


def _parse_elf32(path: Path) -> tuple[list[tuple[int, int, int, int]], str, bool]:
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        raise _ElfParseError(str(exc)) from exc

    if len(data) < 52 or data[:7] != _ELF_MAGIC:
        raise _ElfParseError("Not a little-endian ELF32 file")

    e_type, e_machine, e_version = struct.unpack_from("<HHI", data, 16)
    if (e_type, e_machine, e_version) != (_ET_EXEC, _EM_RISCV, _EV_CURRENT):
        raise _ElfParseError(f"Unexpected ELF header ({e_type}, {e_machine}, {e_version})")

    e_phoff = struct.unpack_from("<I", data, 28)[0]
    e_flags = struct.unpack_from("<I", data, 36)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 42)
    if e_phentsize != 32 or e_phnum == 0 or e_phoff + 32 * e_phnum > len(data):
        raise _ElfParseError("Invalid ELF32 program header table")

    load_segments: list[tuple[int, int, int, int]] = []
    exec_segments: list[tuple[int, int, int]] = []
    for idx in range(e_phnum):
        p_type, p_offset, p_vaddr, _p_paddr, p_filesz, p_memsz, p_flags, _p_align = struct.unpack_from(
            "<8I", data, e_phoff + idx * 32
        )
        if p_type != _PT_LOAD:
            continue
        if p_filesz > p_memsz or p_offset + p_filesz > len(data):
            raise _ElfParseError(f"Corrupt PT_LOAD segment at index {idx}")
        load_segments.append((p_vaddr, p_filesz, p_memsz, p_flags))
        if (p_flags & _PF_X) and p_filesz > 0:
            exec_segments.append((p_vaddr, p_offset, p_filesz))

    if not exec_segments:
        raise _ElfParseError("No executable file-backed PT_LOAD segment")

    load_segments.sort()
    exec_segments.sort()
    digest = hashlib.sha256()
    for _vaddr, offset, filesz in exec_segments:
        digest.update(data[offset : offset + filesz])

    return load_segments, digest.hexdigest(), bool(e_flags & _EF_RISCV_RVC)


def _in_exec_segment(addr: int, load_segments: list[tuple[int, int, int, int]]) -> bool:
    for p_vaddr, p_filesz, p_memsz, p_flags in load_segments:
        if not (p_flags & _PF_X):
            continue
        span = max(p_filesz, p_memsz)
        if p_vaddr <= addr < p_vaddr + span:
            return True
    return False


def _parse_readelf_func_addrs(output: str, load_segments: list[tuple[int, int, int, int]]) -> list[int]:
    addrs: set[int] = set()
    for line in output.splitlines():
        match = _READELF_FUNC_RE.match(line)
        if not match:
            continue
        val_hex, ndx, _name = match.groups()
        if ndx in {"UND", "ABS", "COM"}:
            continue
        addr = int(val_hex, 16)
        if _in_exec_segment(addr, load_segments):
            addrs.add(addr)
    return sorted(addrs)


def _is_corpus_source_path(raw_loc: str, corpus_dir_wsl: str) -> bool:
    cleaned = _DISCRIMINATOR_RE.sub("", raw_loc.strip())
    if not cleaned:
        return False
    path_part = cleaned.rsplit(":", 1)[0] if ":" in cleaned else cleaned
    if not path_part or path_part in {"??", "<built-in>"}:
        return False

    norm_src = posixpath.normpath(path_part.replace("\\", "/"))
    norm_root = posixpath.normpath(corpus_dir_wsl.replace("\\", "/"))
    norm_prefix = "/" if norm_root == "/" else norm_root.rstrip("/") + "/"

    if norm_src != norm_root and not norm_src.startswith(norm_prefix):
        return False
    rel_parts = norm_src[len(norm_prefix) :].split("/") if norm_src.startswith(norm_prefix) else []
    if "_build" in rel_parts:
        return False
    if posixpath.basename(norm_src) == "entry_stub.c":
        return False
    return True


def _count_corpus_addrs_from_addr2line(output: str, corpus_dir_wsl: str) -> int:
    matched_addrs: set[int] = set()
    cur_addr: int | None = None
    chunk_lines: list[str] = []

    def flush_chunk() -> None:
        if cur_addr is None or not chunk_lines:
            return
        # addr2line -f -a emits: address line, then (function, file:line) pairs.
        for idx in range(1, len(chunk_lines), 2):
            if _is_corpus_source_path(chunk_lines[idx], corpus_dir_wsl):
                matched_addrs.add(cur_addr)
                break
        else:
            # Defensive fallback if output omits function line (-f absent).
            if len(chunk_lines) == 1 and _is_corpus_source_path(chunk_lines[0], corpus_dir_wsl):
                matched_addrs.add(cur_addr)

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _ADDR_LINE_RE.match(line):
            flush_chunk()
            cur_addr = int(line, 16)
            chunk_lines = []
        elif cur_addr is not None:
            chunk_lines.append(line)
    flush_chunk()
    return len(matched_addrs)


def validate_elf_pair(
    debug_elf: Path,
    stripped_elf: Path,
    corpus_dir_wsl: str,
    config: dict,
) -> ElfPairCheck:
    try:
        dbg_segs, dbg_sha, dbg_rvc = _parse_elf32(debug_elf)
    except _ElfParseError:
        return ElfPairCheck(
            ok=False,
            reason="VMA_MISMATCH",
            text_sha256="",
            load_segments=[],
            corpus_symbol_count=0,
            is_rvc=False,
        )

    try:
        strip_segs, strip_sha, strip_rvc = _parse_elf32(stripped_elf)
    except _ElfParseError:
        return ElfPairCheck(
            ok=False,
            reason="VMA_MISMATCH",
            text_sha256=dbg_sha,
            load_segments=dbg_segs,
            corpus_symbol_count=0,
            is_rvc=dbg_rvc,
        )

    if dbg_segs != strip_segs or dbg_sha != strip_sha or dbg_rvc != strip_rvc:
        return ElfPairCheck(
            ok=False,
            reason="VMA_MISMATCH",
            text_sha256=dbg_sha,
            load_segments=dbg_segs,
            corpus_symbol_count=0,
            is_rvc=dbg_rvc,
        )

    cfg = _safe_config(config)
    readelf_bin = tool_path(cfg, "readelf", required=True)
    gcc_path = tool_path(cfg, "gcc")
    addr2line_bin = _resolve_prefixed_tool(
        cfg,
        "addr2line",
        gcc_path,
        ["riscv32-unknown-elf-addr2line", "riscv64-unknown-elf-addr2line", "llvm-addr2line", "addr2line"],
    )
    if not addr2line_bin:
        raise BenchmarkError("MISSING_TOOL", "addr2line unavailable; configure tools.addr2line or RISC-V toolchain")

    use_wsl = backend(cfg) == "wsl"
    debug_arg = wsl_path(cfg, Path(debug_elf).resolve()) if use_wsl else str(debug_elf)

    readelf_cmd = tool_command(cfg, [readelf_bin, "-sW", debug_arg])
    try:
        re_proc = subprocess.run(readelf_cmd, capture_output=True, text=True, errors="replace", timeout=60)
    except subprocess.TimeoutExpired as exc:
        raise BenchmarkError("TIMEOUT", f"readelf -sW timed out after {exc.timeout}s", readelf_cmd) from exc
    except OSError as exc:
        raise BenchmarkError("MISSING_TOOL", f"readelf invocation failed: {exc}", readelf_cmd) from exc
    if re_proc.returncode != 0:
        raise BenchmarkError(
            "INVALID_ELF",
            f"readelf -sW exited with status {re_proc.returncode}: {re_proc.stderr.strip()}",
            readelf_cmd,
            re_proc.stdout,
            re_proc.stderr,
        )

    func_addrs = _parse_readelf_func_addrs(re_proc.stdout, dbg_segs)
    if not func_addrs:
        return ElfPairCheck(
            ok=False,
            reason="EMPTY_CORPUS",
            text_sha256=dbg_sha,
            load_segments=dbg_segs,
            corpus_symbol_count=0,
            is_rvc=dbg_rvc,
        )

    addr2line_cmd = tool_command(cfg, [addr2line_bin, "-e", debug_arg, "-f", "-a"])
    stdin_payload = "\n".join(f"0x{addr:x}" for addr in func_addrs) + "\n"
    try:
        a2l_proc = subprocess.run(
            addr2line_cmd,
            input=stdin_payload,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60,
        )
    except subprocess.TimeoutExpired as exc:
        raise BenchmarkError("TIMEOUT", f"addr2line timed out after {exc.timeout}s", addr2line_cmd) from exc
    except OSError as exc:
        raise BenchmarkError("MISSING_TOOL", f"addr2line invocation failed: {exc}", addr2line_cmd) from exc
    if a2l_proc.returncode != 0:
        raise BenchmarkError(
            "INVALID_ELF",
            f"addr2line exited with status {a2l_proc.returncode}: {a2l_proc.stderr.strip()}",
            addr2line_cmd,
            a2l_proc.stdout,
            a2l_proc.stderr,
        )

    corpus_count = _count_corpus_addrs_from_addr2line(a2l_proc.stdout, corpus_dir_wsl)
    if corpus_count == 0:
        return ElfPairCheck(
            ok=False,
            reason="EMPTY_CORPUS",
            text_sha256=dbg_sha,
            load_segments=dbg_segs,
            corpus_symbol_count=0,
            is_rvc=dbg_rvc,
        )

    return ElfPairCheck(
        ok=True,
        reason=None,
        text_sha256=dbg_sha,
        load_segments=dbg_segs,
        corpus_symbol_count=corpus_count,
        is_rvc=dbg_rvc,
    )


_DEFAULT_ENTRY_STUB_C = """/* Auto-generated entry and weak syscall stubs outside corpus tree. */
#include <stdio.h>
__attribute__((weak)) int main(void) { return 0; }
__attribute__((weak)) FILE * const stdin = 0;
__attribute__((weak)) FILE * const stdout = 0;
__attribute__((weak)) FILE * const stderr = 0;
__attribute__((weak)) void _exit(int status) { (void)status; while (1) {} }
__attribute__((weak)) void *_sbrk(long incr) { (void)incr; return (void *)-1; }
__attribute__((weak)) int _close(int fd) { (void)fd; return -1; }
__attribute__((weak)) int _lseek(int fd, int offset, int whence) { (void)fd; (void)offset; (void)whence; return -1; }
__attribute__((weak)) int _read(int fd, void *buf, unsigned count) { (void)fd; (void)buf; (void)count; return 0; }
__attribute__((weak)) int _write(int fd, const void *buf, unsigned count) { (void)fd; (void)buf; (void)count; return (int)count; }
__attribute__((weak)) int _fstat(int fd, void *st) { (void)fd; (void)st; return 0; }
__attribute__((weak)) int _isatty(int fd) { (void)fd; return 1; }
__attribute__((weak)) int _kill(int pid, int sig) { (void)pid; (void)sig; return -1; }
__attribute__((weak)) int _getpid(void) { return 1; }
"""


def _repo_dir_name_for(repo_id: str) -> str:
    for spec in default_repos(include_fallbacks=True):
        if spec.id == repo_id:
            return spec.repo_dir_name
    return repo_id


def _invoke_with_retry(command: list[str], work_dir: Path, label: str, *, timeout: int) -> str:
    for attempt in range(5):
        try:
            return invoke(command, work_dir, label, timeout=timeout, category="COMPILE_FAILED")
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.05 * (attempt + 1))
    return ""


def build_cell(
    config: dict,
    recipe: BuildRecipe,
    cell: BuildCell,
    corpus_root: Path,
    run_dir: Path,
) -> BuildArtifact:
    cfg = _safe_config(config)
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    corpus_root_resolved = Path(corpus_root).resolve()
    repo_dir_name = _repo_dir_name_for(recipe.repo_id)

    if not recipe.c_files:
        return BuildArtifact(
            repo_id=recipe.repo_id,
            cell_id=cell.cell_id,
            status="EMPTY_CORPUS",
            debug_elf=None,
            stripped_elf=None,
            check=None,
            error=f"Recipe {recipe.artifact_id!r} has no C source files",
            recipe_id=recipe.recipe_id,
        )

    artifact_parts = [p for p in recipe.artifact_id.replace("\\", "/").split("/") if p and p not in {".", ".."}]
    work_dir = run_dir / "build" / Path(*artifact_parts) / cell.cell_id
    obj_dir = work_dir / "objs"
    gen_inc_dir = work_dir / "include"
    obj_dir.mkdir(parents=True, exist_ok=True)
    gen_inc_dir.mkdir(parents=True, exist_ok=True)
    work_dir_resolved = work_dir.resolve()

    for rel_name, content in recipe.generated_headers.items():
        hdr_path = gen_inc_dir / rel_name
        hdr_path.parent.mkdir(parents=True, exist_ok=True)
        hdr_path.write_text(content, encoding="utf-8")

    stub_c_path = work_dir / "entry_stub.c"
    stub_text = _DEFAULT_ENTRY_STUB_C
    if recipe.extra_stub_c.strip():
        stub_text = stub_text + "\n" + recipe.extra_stub_c.rstrip() + "\n"
    stub_c_path.write_text(stub_text, encoding="utf-8")

    use_wsl = backend(cfg) == "wsl"
    corpus_root_arg = wsl_path(cfg, corpus_root_resolved) if use_wsl else str(corpus_root_resolved)
    work_dir_arg = wsl_path(cfg, work_dir_resolved) if use_wsl else str(work_dir_resolved)
    corpus_repo_wsl = (
        posixpath.join(corpus_root_arg, repo_dir_name)
        if use_wsl
        else str(corpus_root_resolved / repo_dir_name)
    )

    def to_tool_path(path_value: str | Path, *, allow_repo_rel: bool = True) -> str:
        p = Path(path_value)
        if not p.is_absolute():
            if allow_repo_rel:
                repo_rel = (corpus_root_resolved / repo_dir_name / p).resolve()
                p_res = repo_rel if repo_rel.exists() else (corpus_root_resolved / p).resolve()
            else:
                p_res = p.resolve()
        else:
            p_res = p.resolve()
        if not use_wsl:
            return str(p_res)
        if p_res.is_relative_to(corpus_root_resolved):
            return posixpath.join(corpus_root_arg, p_res.relative_to(corpus_root_resolved).as_posix())
        if p_res.is_relative_to(work_dir_resolved):
            return posixpath.join(work_dir_arg, p_res.relative_to(work_dir_resolved).as_posix())
        return wsl_path(cfg, p_res)

    try:
        compiler_bin = tool_path(cfg, cell.compiler, required=True)
        gcc_linker_bin = tool_path(cfg, "gcc", required=True)
        ar_bin = _resolve_prefixed_tool(
            cfg,
            "ar",
            gcc_linker_bin,
            ["riscv32-unknown-elf-ar", "riscv64-unknown-elf-ar", "llvm-ar", "ar"],
        )
        if not ar_bin:
            raise BenchmarkError("MISSING_TOOL", "ar unavailable; configure tools.ar or RISC-V toolchain")

        timeout = int(cfg.get("timeout", 120))
        gen_inc_arg = to_tool_path(gen_inc_dir, allow_repo_rel=False)
        includes_arg = [gen_inc_arg, *[to_tool_path(inc) for inc in recipe.include_dirs]]
        label_prefix = f"build_{_safe_slug(recipe.artifact_id)}_{_safe_slug(cell.cell_id)}"
        cc_extra_cflags = list(recipe.extra_cflags)
        if cell.compiler != "clang" and recipe.gcc_extra_cflags:
            cc_extra_cflags.extend(recipe.gcc_extra_cflags)

        obj_args: list[str] = []
        for idx, src in enumerate(recipe.c_files):
            src_arg = to_tool_path(src)
            obj_path = obj_dir / f"{idx:03d}_{_safe_slug(Path(src).stem)}.o"
            obj_arg = to_tool_path(obj_path, allow_repo_rel=False)
            cc_argv = compile_object_argv(
                compiler_bin,
                cell,
                src_arg,
                obj_arg,
                includes_arg,
                recipe.defines,
                cc_extra_cflags,
            )
            label = f"{label_prefix}_cc_{idx:03d}_{_safe_slug(Path(src).stem)}"
            _invoke_with_retry(tool_command(cfg, cc_argv), work_dir, label, timeout=timeout)
            obj_args.append(obj_arg)

        stub_obj_path = work_dir / "entry_stub.o"
        stub_src_arg = to_tool_path(stub_c_path, allow_repo_rel=False)
        stub_obj_arg = to_tool_path(stub_obj_path, allow_repo_rel=False)
        stub_argv = compile_object_argv(
            compiler_bin,
            cell,
            stub_src_arg,
            stub_obj_arg,
            includes_arg,
            recipe.defines,
            cc_extra_cflags,
        )
        _invoke_with_retry(tool_command(cfg, stub_argv), work_dir, f"{label_prefix}_cc_stub", timeout=timeout)

        libcorpus_path = work_dir / "libcorpus.a"
        libcorpus_path.unlink(missing_ok=True)
        libcorpus_arg = to_tool_path(libcorpus_path, allow_repo_rel=False)
        ar_argv = [ar_bin, "rcs", libcorpus_arg, *obj_args]
        _invoke_with_retry(tool_command(cfg, ar_argv), work_dir, f"{label_prefix}_ar", timeout=timeout)

        debug_elf = work_dir / f"{cell.cell_id}.debug.elf"
        stripped_elf = work_dir / f"{cell.cell_id}.stripped.elf"
        debug_elf_arg = to_tool_path(debug_elf, allow_repo_rel=False)
        stripped_elf_arg = to_tool_path(stripped_elf, allow_repo_rel=False)

        base_link = [
            gcc_linker_bin,
            f"-march={cell.arch}",
            "-mabi=ilp32",
            "-Wl,--no-relax",
            stub_obj_arg,
            "-Wl,--whole-archive",
            libcorpus_arg,
            "-Wl,--no-whole-archive",
            "-lm",
        ]
        _invoke_with_retry(
            tool_command(cfg, [*base_link, "-o", debug_elf_arg]),
            work_dir,
            f"{label_prefix}_link_debug",
            timeout=timeout,
        )
        _invoke_with_retry(
            tool_command(cfg, [*base_link, "-Wl,--strip-all", "-o", stripped_elf_arg]),
            work_dir,
            f"{label_prefix}_link_stripped",
            timeout=timeout,
        )

        check = validate_elf_pair(debug_elf, stripped_elf, corpus_repo_wsl, cfg)
        if not check.ok:
            return BuildArtifact(
                repo_id=recipe.repo_id,
                cell_id=cell.cell_id,
                status=check.reason or "INVALID_ELF",
                debug_elf=debug_elf,
                stripped_elf=stripped_elf,
                check=check,
                error=f"ELF pair validation failed: {check.reason}",
                recipe_id=recipe.recipe_id,
            )

        return BuildArtifact(
            repo_id=recipe.repo_id,
            cell_id=cell.cell_id,
            status="OK",
            debug_elf=debug_elf,
            stripped_elf=stripped_elf,
            check=check,
            error=None,
            recipe_id=recipe.recipe_id,
        )
    except BenchmarkError as exc:
        return BuildArtifact(
            repo_id=recipe.repo_id,
            cell_id=cell.cell_id,
            status=exc.info.category,
            debug_elf=None,
            stripped_elf=None,
            check=None,
            error=str(exc),
            recipe_id=recipe.recipe_id,
        )
