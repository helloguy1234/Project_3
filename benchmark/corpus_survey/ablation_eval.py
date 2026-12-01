"""2-tier Direction A ablation runner, ELF32 .symtab DWARF oracle, and report generator."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
import getpass
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import struct
import threading
import time
import uuid
import zipfile

from benchmark.core.config import ghidra_home, load_config
from benchmark.core.models import BenchmarkError
from benchmark.core.paths import ROOT
from benchmark.core.process import invoke
from benchmark.core.storage import read_json, write_json

EXTENSION_ZIP_GLOB = "ghidra_*_rv32i_hybrid_recovery.zip"
PLUGIN_SCRIPT_NAME = "RV32IBPARecoveryPlugin.java"
_ELF32_LE_MAGIC = b"\x7fELF\x01\x01\x01"
_SHT_SYMTAB = 2
_STT_FUNC = 2
_SHN_UNDEF = 0
_SHN_LORESERVE = 0xFF00


def hex_norm(value: int | str) -> str:
    """Normalize a 32-bit address (int or hex string) to lowercase 0x... format."""
    if isinstance(value, int):
        return f"0x{value & 0xFFFFFFFF:x}"
    raw = str(value).strip().lower()
    if raw.startswith("0x"):
        raw = raw[2:]
    return f"0x{int(raw, 16) & 0xFFFFFFFF:x}"


def _safe_slug(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("_")
    return cleaned or "elf"


def _artifact_parts(artifact_id: str) -> list[str]:
    return [p for p in artifact_id.replace("\\", "/").split("/") if p and p not in {".", ".."}]


def resolve_extension_zip(
    explicit: Path | str | None = None,
    dist_dir: Path | None = None,
) -> Path:
    """Locate the built RV32I hybrid recovery Ghidra extension zip."""
    if explicit is not None:
        candidate = Path(explicit)
        if not candidate.is_file():
            raise BenchmarkError("GHIDRA_FAILED", f"Extension zip does not exist: {candidate}")
        return candidate

    search_dir = Path(dist_dir) if dist_dir is not None else (ROOT / "project" / "dist")
    matches = sorted(
        search_dir.glob(EXTENSION_ZIP_GLOB),
        key=lambda p: (p.name, p.stat().st_mtime),
    )
    if not matches:
        raise BenchmarkError(
            "GHIDRA_FAILED",
            f"No extension zip matching {EXTENSION_ZIP_GLOB} found in {search_dir}",
        )
    return matches[-1]


def _resolve_ghidra_app_id(home: Path | None) -> str:
    if home is None:
        return "ghidra_12.1.4_PUBLIC"
    props_path = Path(home) / "Ghidra" / "application.properties"
    if props_path.is_file():
        props: dict[str, str] = {}
        for line in props_path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            k, v = stripped.split("=", 1)
            props[k.strip()] = v.strip()
        app_name = (props.get("application.name") or "Ghidra").lower()
        version = props.get("application.version") or ""
        release = props.get("application.release.name") or ""
        if version and release:
            return f"{app_name}_{version}_{release}"
        if version:
            return f"{app_name}_{version}"
    return Path(home).name or "ghidra_12.1.4_PUBLIC"


def _ghidra_user_dir_name(settings_dir: Path) -> str:
    """Mirror Ghidra ApplicationUtilities.getUserSpecificDirName for application.settingsdir."""
    resolved = Path(settings_dir).resolve()
    home_dir = Path.home().resolve()
    if resolved == home_dir or resolved.is_relative_to(home_dir):
        return "ghidra"
    user = getpass.getuser() or os.environ.get("USERNAME") or os.environ.get("USER") or "user"
    return f"{user}-ghidra"


def prepare_worker_workspace(
    work_dir: Path,
    extension_zip: Path,
    home: Path | None = None,
) -> Path:
    """Create isolated Ghidra dirs and extract extension zip into userSettingsDir/Extensions."""
    work_dir = Path(work_dir).resolve()
    for sub in ("project", "settings", "cache", "temp"):
        (work_dir / sub).mkdir(parents=True, exist_ok=True)

    app_id = _resolve_ghidra_app_id(home)
    user_dir_name = _ghidra_user_dir_name(work_dir / "settings")
    ext_root = work_dir / "settings" / user_dir_name / app_id / "Extensions"
    ext_root.mkdir(parents=True, exist_ok=True)
    ext_root_resolved = ext_root.resolve()

    with zipfile.ZipFile(extension_zip, "r") as zf:
        for member in zf.infolist():
            dest = (ext_root / member.filename).resolve()
            if dest != ext_root_resolved and not dest.is_relative_to(ext_root_resolved):
                raise BenchmarkError("GHIDRA_FAILED", f"Unsafe path in extension zip: {member.filename}")
        zf.extractall(ext_root)

    script_dirs = [
        p.parent
        for p in ext_root.rglob(PLUGIN_SCRIPT_NAME)
        if p.is_file()
    ]
    if script_dirs:
        return script_dirs[0]

    fallback = ROOT / "project" / "src" / "riscv_recovery"
    if (fallback / PLUGIN_SCRIPT_NAME).is_file():
        return fallback
    raise BenchmarkError("GHIDRA_FAILED", f"{PLUGIN_SCRIPT_NAME} not found inside {extension_zip}")


def build_ablation_command(
    home: Path,
    stripped_elf: Path,
    work_dir: Path,
    json_out: Path,
    log_prefix: Path,
    mode: str,
    audit_clean_tables: bool = False,
    analysis_timeout: int = 240,
    script_path: Path | None = None,
) -> list[str]:
    """Build isolated AnalyzeHeadless command invoking RV32IBPARecoveryPlugin.java."""
    if mode not in {"infra-only", "full"}:
        raise ValueError(f"Unsupported plugin mode: {mode}")

    home = Path(home).resolve()
    stripped_elf = Path(stripped_elf).resolve()
    work_dir = Path(work_dir).resolve()
    json_out = Path(json_out).resolve()
    log_prefix = Path(log_prefix).resolve()

    effective_script_path = (
        Path(script_path).resolve()
        if script_path is not None
        else (ROOT / "project" / "src" / "riscv_recovery").resolve()
    )
    java_bin = shutil.which("java") or "java"

    command = [
        java_bin,
        "-Xmx2G",
        "-XX:ParallelGCThreads=2",
        "-XX:CICompilerCount=2",
        "-Djava.system.class.loader=ghidra.GhidraClassLoader",
        "-Dfile.encoding=UTF-8",
        f"-Dapplication.settingsdir={work_dir / 'settings'}",
        f"-Dapplication.cachedir={work_dir / 'cache'}",
        f"-Dapplication.tempdir={work_dir / 'temp'}",
        "-cp",
        str(home / "Ghidra/Framework/Utility/lib/Utility.jar"),
        "ghidra.Ghidra",
        "ghidra.app.util.headless.AnalyzeHeadless",
        str(work_dir / "project"),
        "AblationEval",
        "-import",
        str(stripped_elf.resolve()),
        "-processor",
        "RISCV:LE:32:default",
        "-cspec",
        "gcc",
        "-scriptPath",
        str(Path(effective_script_path).resolve()),
        "-postScript",
        PLUGIN_SCRIPT_NAME,
        f"--mode={mode}",
    ]
    if audit_clean_tables:
        command.append("--audit-clean-tables")
    command.extend(
        [
            f"--json-out={json_out.resolve()}",
            "-deleteProject",
            "-log",
            str(log_prefix.with_suffix(".headless.log")),
            "-scriptlog",
            str(log_prefix.with_suffix(".script.log")),
            "-max-cpu",
            "2",
            "-analysisTimeoutPerFile",
            str(int(analysis_timeout)),
        ]
    )
    return command


@dataclass(frozen=True)
class PluginPassOutcome:
    artifact_id: str
    cell_id: str
    tier: str
    status: str
    json_path: Path | None
    duration_sec: float
    error: str | None = None


def _is_valid_recovery_report(json_path: Path, expected_mode: str) -> bool:
    if not json_path.is_file():
        return False
    try:
        payload = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(payload, dict):
        return False
    if payload.get("mode") != expected_mode:
        return False
    if not isinstance(payload.get("sites"), list):
        return False
    return True


def _write_jsonl_atomic(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(row, ensure_ascii=False) for row in rows]
    temp = path.with_name(path.name + f".{uuid.uuid4().hex[:6]}.tmp")
    temp.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    temp.replace(path)


def _load_ablation_status(path: Path) -> dict[tuple[str, str, str], dict]:
    records: dict[tuple[str, str, str], dict] = {}
    if not path.is_file():
        return records
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        item = json.loads(line)
        key = (str(item["artifact_id"]), str(item["cell_id"]), str(item["tier"]))
        records[key] = item
    return records


def _copy_job_logs(work_dir: Path, out_logs_dir: Path, label: str) -> None:
    src_logs = work_dir / "logs"
    if not src_logs.is_dir():
        return
    out_logs_dir.mkdir(parents=True, exist_ok=True)
    for ext in (".stdout.txt", ".stderr.txt"):
        src = src_logs / f"{label}{ext}"
        if src.is_file():
            shutil.copy2(src, out_logs_dir / f"{label}{ext}")


def run_plugin_pass(
    home: Path,
    extension_zip: Path,
    artifact: dict,
    out_dir: Path,
    tier: str,
    timeout: int = 300,
) -> PluginPassOutcome:
    """Run one isolated RV32IBPARecoveryPlugin pass (infra-only or full) on a stripped ELF."""
    if tier not in {"infra-only", "full"}:
        raise ValueError(f"Unsupported tier: {tier}")

    t0 = time.monotonic()
    artifact_id = str(artifact.get("artifact_id") or artifact["repo_id"])
    cell_id = str(artifact["cell_id"])
    stripped_raw = artifact.get("stripped_elf")
    if not stripped_raw or not Path(stripped_raw).is_file():
        return PluginPassOutcome(
            artifact_id=artifact_id,
            cell_id=cell_id,
            tier=tier,
            status="GHIDRA_FAILED",
            json_path=None,
            duration_sec=time.monotonic() - t0,
            error=f"Stripped ELF does not exist: {stripped_raw}",
        )

    stripped_elf = Path(stripped_raw).resolve()
    out_dir = Path(out_dir).resolve()
    logs_dir = out_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    tier_slug = "infra_only" if tier == "infra-only" else "full"
    json_out = out_dir / "raw" / Path(*_artifact_parts(artifact_id)) / cell_id / f"{tier_slug}.json"
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.unlink(missing_ok=True)

    slug = _safe_slug(f"{artifact_id}_{cell_id}_{tier_slug}")
    work_dir = out_dir / "ghidra_work" / f"{slug}_{uuid.uuid4().hex[:8]}"
    log_prefix = logs_dir / slug
    analysis_timeout = max(30, min(int(timeout), 240))

    try:
        script_dir = prepare_worker_workspace(work_dir, extension_zip, home=home)
        command = build_ablation_command(
            home=home,
            stripped_elf=stripped_elf,
            work_dir=work_dir,
            json_out=json_out,
            log_prefix=log_prefix,
            mode=tier,
            audit_clean_tables=(tier == "full"),
            analysis_timeout=analysis_timeout,
            script_path=script_dir,
        )
        invoke(
            command,
            work_dir,
            label=slug,
            timeout=timeout,
            category="GHIDRA_FAILED",
        )
    except BenchmarkError as exc:
        status = "TIMEOUT" if exc.info.category == "TIMEOUT" else "GHIDRA_FAILED"
        return PluginPassOutcome(
            artifact_id=artifact_id,
            cell_id=cell_id,
            tier=tier,
            status=status,
            json_path=None,
            duration_sec=time.monotonic() - t0,
            error=str(exc),
        )
    finally:
        _copy_job_logs(work_dir, logs_dir, slug)
        shutil.rmtree(work_dir, ignore_errors=True)

    if not json_out.is_file():
        return PluginPassOutcome(
            artifact_id=artifact_id,
            cell_id=cell_id,
            tier=tier,
            status="PARSER_FAILED",
            json_path=None,
            duration_sec=time.monotonic() - t0,
            error=f"{PLUGIN_SCRIPT_NAME} did not produce expected JSON: {json_out}",
        )

    if not _is_valid_recovery_report(json_out, tier):
        return PluginPassOutcome(
            artifact_id=artifact_id,
            cell_id=cell_id,
            tier=tier,
            status="PARSER_FAILED",
            json_path=None,
            duration_sec=time.monotonic() - t0,
            error=f"Malformed or mismatched RecoveryReport JSON: {json_out}",
        )

    return PluginPassOutcome(
        artifact_id=artifact_id,
        cell_id=cell_id,
        tier=tier,
        status="OK",
        json_path=json_out,
        duration_sec=time.monotonic() - t0,
        error=None,
    )


def _select_manifest_artifacts(
    baseline_run_dir: Path,
    repo_filter: set[str] | None = None,
    cell_filter: set[str] | None = None,
    limit: int | None = None,
) -> list[dict]:
    manifest_path = Path(baseline_run_dir) / "build_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing build_manifest.json in {baseline_run_dir}")
    manifest = read_json(manifest_path)
    selected: list[dict] = []
    for item in manifest.get("artifacts") or []:
        if item.get("status") != "OK":
            continue
        if repo_filter is not None:
            if item.get("repo_id") not in repo_filter and item.get("artifact_id") not in repo_filter:
                continue
        if cell_filter is not None and item.get("cell_id") not in cell_filter:
            continue
        selected.append(item)
        if limit is not None and len(selected) >= limit:
            break
    return selected


def run_ablation_corpus(
    config: dict,
    baseline_run_dir: Path,
    out_dir: Path,
    *,
    extension_zip: Path | None = None,
    ghidra_home_override: Path | str | None = None,
    workers: int = 4,
    timeout: int = 300,
    resume: bool = False,
    limit: int | None = None,
    repo_filter: set[str] | None = None,
    cell_filter: set[str] | None = None,
) -> list[dict]:
    """Execute 2-tier (infra-only + full) ablation scans for OK artifacts in build_manifest.json."""
    baseline_run_dir = Path(baseline_run_dir).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "logs").mkdir(exist_ok=True)

    artifacts = _select_manifest_artifacts(
        baseline_run_dir,
        repo_filter=repo_filter,
        cell_filter=cell_filter,
        limit=limit,
    )

    status_path = out_dir / "ablation_status.jsonl"
    existing = _load_ablation_status(status_path) if resume else {}
    status_lock = threading.Lock()

    try:
        ext_zip = resolve_extension_zip(explicit=extension_zip)
        home = ghidra_home(
            config,
            version=str(config.get("ghidra_version", "12.1.4")),
            explicit=str(ghidra_home_override) if ghidra_home_override is not None else None,
        )
    except BenchmarkError as exc:
        err_status = "MISSING_GHIDRA" if exc.info.category == "MISSING_GHIDRA" else "GHIDRA_FAILED"
        fail_records: list[dict] = []
        for item in artifacts:
            aid = str(item.get("artifact_id") or item["repo_id"])
            cid = str(item["cell_id"])
            sha = (item.get("check") or {}).get("text_sha256")
            for tier in ("infra-only", "full"):
                rec = {
                    "repo_id": item.get("repo_id"),
                    "recipe_id": item.get("recipe_id"),
                    "artifact_id": aid,
                    "cell_id": cid,
                    "tier": tier,
                    "status": err_status,
                    "json_path": None,
                    "text_sha256": sha,
                    "duration_sec": 0.0,
                    "error": str(exc),
                }
                existing[(aid, cid, tier)] = rec
                fail_records.append(rec)
        _write_jsonl_atomic(status_path, list(existing.values()))
        return fail_records

    results_by_key: dict[tuple[str, str, str], dict] = {}
    pending_jobs: list[tuple[dict, str]] = []

    for item in artifacts:
        aid = str(item.get("artifact_id") or item["repo_id"])
        cid = str(item["cell_id"])
        sha = (item.get("check") or {}).get("text_sha256")
        for tier in ("infra-only", "full"):
            key = (aid, cid, tier)
            if resume and key in existing:
                prev = existing[key]
                prev_json = prev.get("json_path")
                prev_sha = prev.get("text_sha256")
                if (
                    prev.get("status") == "OK"
                    and prev_json
                    and _is_valid_recovery_report(Path(prev_json), tier)
                    and (prev_sha is None or sha is None or prev_sha == sha)
                ):
                    results_by_key[key] = prev
                    continue
            pending_jobs.append((item, tier))

    def _run_one(item: dict, tier: str) -> dict:
        outcome = run_plugin_pass(
            home=home,
            extension_zip=ext_zip,
            artifact=item,
            out_dir=out_dir,
            tier=tier,
            timeout=timeout,
        )
        return {
            "repo_id": item.get("repo_id"),
            "recipe_id": item.get("recipe_id"),
            "artifact_id": outcome.artifact_id,
            "cell_id": outcome.cell_id,
            "tier": outcome.tier,
            "status": outcome.status,
            "json_path": str(outcome.json_path) if outcome.json_path is not None else None,
            "text_sha256": (item.get("check") or {}).get("text_sha256"),
            "duration_sec": round(outcome.duration_sec, 3),
            "error": outcome.error,
        }

    max_workers = max(1, int(workers))
    if pending_jobs:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_map = {
                pool.submit(_run_one, item, tier): (
                    str(item.get("artifact_id") or item["repo_id"]),
                    str(item["cell_id"]),
                    tier,
                )
                for item, tier in pending_jobs
            }
            for fut in as_completed(future_map):
                rec = fut.result()
                key = (rec["artifact_id"], rec["cell_id"], rec["tier"])
                with status_lock:
                    existing[key] = rec
                    results_by_key[key] = rec
                    _write_jsonl_atomic(status_path, list(existing.values()))

    work_root = out_dir / "ghidra_work"
    try:
        if work_root.is_dir() and not any(work_root.iterdir()):
            work_root.rmdir()
    except OSError:
        pass

    ordered: list[dict] = []
    for item in artifacts:
        aid = str(item.get("artifact_id") or item["repo_id"])
        cid = str(item["cell_id"])
        for tier in ("infra-only", "full"):
            ordered.append(results_by_key[(aid, cid, tier)])
    return ordered


@dataclass(frozen=True)
class ElfFunction:
    name: str
    start: int
    end: int


def _read_cstr(blob: bytes, offset: int) -> str:
    if offset < 0 or offset >= len(blob):
        return ""
    end = blob.find(b"\x00", offset)
    if end == -1:
        end = len(blob)
    return blob[offset:end].decode("utf-8", errors="replace")


def parse_elf32_symtab_functions(debug_elf: Path) -> list[ElfFunction]:
    """Parse ELF32 .symtab + .strtab and return sorted STT_FUNC bounds [start, end)."""
    data = Path(debug_elf).read_bytes()
    if len(data) < 52 or data[:7] != _ELF32_LE_MAGIC:
        raise ValueError(f"Not a little-endian ELF32 file: {debug_elf}")

    e_shoff = struct.unpack_from("<I", data, 32)[0]
    e_shentsize, e_shnum = struct.unpack_from("<HH", data, 46)
    if e_shoff == 0 or e_shentsize < 40 or e_shnum == 0 or e_shoff + e_shentsize * e_shnum > len(data):
        raise ValueError(f"Invalid ELF32 section header table in: {debug_elf}")

    shdrs: list[tuple[int, ...]] = [
        struct.unpack_from("<10I", data, e_shoff + idx * e_shentsize)
        for idx in range(e_shnum)
    ]

    symtab = next((s for s in shdrs if s[1] == _SHT_SYMTAB), None)
    if symtab is None:
        return []

    sym_off, sym_size, sym_link = symtab[4], symtab[5], symtab[6]
    sym_entsize = symtab[9] or 16
    if sym_entsize < 16 or sym_off + sym_size > len(data):
        raise ValueError(f"Malformed .symtab section in: {debug_elf}")
    if sym_link >= len(shdrs):
        raise ValueError(f"Invalid .symtab sh_link in: {debug_elf}")

    str_shdr = shdrs[sym_link]
    str_off, str_size = str_shdr[4], str_shdr[5]
    if str_off + str_size > len(data):
        raise ValueError(f"Malformed .strtab section in: {debug_elf}")
    strtab = data[str_off : str_off + str_size]

    raw_funcs: list[tuple[int, int, int, str]] = []
    for off in range(sym_off, sym_off + sym_size, sym_entsize):
        if off + 16 > len(data):
            break
        st_name, st_value, st_size, st_info, _st_other, st_shndx = struct.unpack_from("<IIIBBH", data, off)
        if (st_info & 0xF) != _STT_FUNC:
            continue
        if st_value == 0 or st_shndx == _SHN_UNDEF or st_shndx >= _SHN_LORESERVE:
            continue
        name = _read_cstr(strtab, st_name) or f"sub_{st_value:x}"
        raw_funcs.append((st_value, st_size, st_shndx, name))

    if not raw_funcs:
        return []

    raw_funcs.sort(key=lambda item: (item[0], item[1], item[3]))
    distinct_starts = sorted({item[0] for item in raw_funcs})

    out: list[ElfFunction] = []
    for st_value, st_size, st_shndx, name in raw_funcs:
        if st_size > 0:
            end_addr = st_value + st_size
        else:
            next_start = next((s for s in distinct_starts if s > st_value), None)
            sec_end = None
            if st_shndx < len(shdrs):
                sec_addr, sec_size = shdrs[st_shndx][3], shdrs[st_shndx][5]
                if sec_addr > 0 and sec_size > 0:
                    sec_end = sec_addr + sec_size
            if next_start is not None and (sec_end is None or next_start <= sec_end):
                end_addr = next_start
            elif sec_end is not None and sec_end > st_value:
                end_addr = sec_end
            else:
                end_addr = st_value + 4
        out.append(ElfFunction(name=name, start=st_value, end=end_addr))
    return out


def find_enclosing_function(funcs: list[ElfFunction], addr: int | str) -> ElfFunction | None:
    """Return the narrowest STT_FUNC interval [start, end) containing addr."""
    addr_int = int(hex_norm(addr), 16)
    matches = [f for f in funcs if f.start <= addr_int < f.end]
    if not matches:
        return None
    matches.sort(key=lambda f: (f.end - f.start, f.start, f.name))
    return matches[0]


def audit_site_targets(
    *,
    funcs: list[ElfFunction],
    artifact_id: str,
    cell_id: str,
    site_addr: int | str,
    targets: list[int | str],
) -> list[dict]:
    """Check whether all targets stay within site's enclosing ELF32 STT_FUNC bounds."""
    site_hex = hex_norm(site_addr)
    site_func = find_enclosing_function(funcs, site_hex)
    false_edges: list[dict] = []

    for raw_target in targets:
        t_hex = hex_norm(raw_target)
        t_int = int(t_hex, 16)
        if site_func is not None and site_func.start <= t_int < site_func.end:
            continue
        target_func = find_enclosing_function(funcs, t_int)
        false_edges.append(
            {
                "artifact_id": artifact_id,
                "cell_id": cell_id,
                "site": site_hex,
                "site_func": site_func.name if site_func is not None else None,
                "target": t_hex,
                "target_func": target_func.name if target_func is not None else None,
            }
        )
    return false_edges


_RECOVERED_ACTIONS = frozenset({"CLEANED_BY_INFRA", "RECOVERED_BY_SOLVER"})
_NON_CLEAN_STATUSES = frozenset({"DECOMPILER_FAILED", "PARTIAL_PDB"})


def _pct(num: int, denom: int) -> float:
    return round((num / denom) * 100.0, 2) if denom > 0 else 0.0


def _percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(float(v) for v in values)
    if len(ordered) == 1:
        return round(ordered[0], 3)
    pos = (len(ordered) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return round(ordered[lo], 3)
    frac = pos - lo
    return round(ordered[lo] * (1.0 - frac) + ordered[hi] * frac, 3)


def _timing_stats(values: list[float]) -> dict:
    return {
        "count": len(values),
        "p50": _percentile(values, 0.50),
        "p95": _percentile(values, 0.95),
        "mean": round(statistics.mean(values), 3) if values else None,
        "max": round(max(values), 3) if values else None,
    }


def _load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows: list[dict] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _index_plugin_reports(
    status_records: list[dict],
) -> tuple[dict[tuple[str, str, str], dict], dict[tuple[str, str], dict[str, dict]]]:
    """Load OK plugin JSONs indexed by (artifact_id, cell_id, tier) -> site_map & report."""
    status_by_key: dict[tuple[str, str, str], dict] = {}
    reports_by_pair: dict[tuple[str, str], dict[str, dict]] = {}

    for rec in status_records:
        aid = str(rec["artifact_id"])
        cid = str(rec["cell_id"])
        tier = str(rec["tier"])
        status_by_key[(aid, cid, tier)] = rec
        if rec.get("status") != "OK" or not rec.get("json_path"):
            continue
        json_path = Path(rec["json_path"])
        if not json_path.is_file():
            continue
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        site_map = {
            hex_norm(s["address"]): s
            for s in (payload.get("sites") or [])
            if s.get("address")
        }
        reports_by_pair.setdefault((aid, cid), {})[tier] = {
            "report": payload,
            "sites": site_map,
        }
    return status_by_key, reports_by_pair


def _is_clean_recovery(site_telemetry: dict | None, runner_status: str) -> bool:
    if runner_status != "OK" or not site_telemetry:
        return False
    return (
        site_telemetry.get("action") in _RECOVERED_ACTIONS
        and bool(site_telemetry.get("ghidra_clean_after"))
    )


def _is_any_recovery(site_telemetry: dict | None, runner_status: str) -> bool:
    if runner_status != "OK" or not site_telemetry:
        return False
    return site_telemetry.get("action") in _RECOVERED_ACTIONS


def aggregate_ablation(
    baseline_run_dir: Path,
    out_dir: Path,
    status_records: list[dict] | None = None,
) -> tuple[dict, dict, list[dict]]:
    """Join baseline sites.jsonl with 2-tier plugin outputs and run ELF32 .symtab DWARF audit."""
    baseline_run_dir = Path(baseline_run_dir).resolve()
    out_dir = Path(out_dir).resolve()

    manifest_path = baseline_run_dir / "build_manifest.json"
    sites_path = baseline_run_dir / "sites.jsonl"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing build_manifest.json in {baseline_run_dir}")
    if not sites_path.is_file():
        raise FileNotFoundError(f"Missing sites.jsonl in {baseline_run_dir}")

    manifest = read_json(manifest_path)
    debug_elf_by_pair: dict[tuple[str, str], Path] = {}
    for art in manifest.get("artifacts") or []:
        if art.get("status") == "OK" and art.get("debug_elf"):
            aid = str(art.get("artifact_id") or art["repo_id"])
            cid = str(art["cell_id"])
            debug_elf_by_pair[(aid, cid)] = Path(art["debug_elf"])

    if status_records is None:
        status_records = list(_load_ablation_status(out_dir / "ablation_status.jsonl").values())

    status_by_key, reports_by_pair = _index_plugin_reports(status_records)
    evaluated_pairs = {(str(r["artifact_id"]), str(r["cell_id"])) for r in status_records}

    # Parse ELF32 .symtab once per evaluated debug ELF
    symtab_cache: dict[tuple[str, str], list[ElfFunction]] = {}
    symtab_errors: dict[tuple[str, str], str] = {}
    for pair in sorted(evaluated_pairs):
        dbg = debug_elf_by_pair.get(pair)
        if dbg is None or not dbg.is_file():
            symtab_errors[pair] = f"Missing debug_elf for {pair}"
            continue
        try:
            symtab_cache[pair] = parse_elf32_symtab_functions(dbg)
        except (OSError, ValueError) as exc:
            symtab_errors[pair] = str(exc)

    baseline_rows = _load_jsonl(sites_path)
    joined_rows: list[dict] = []

    tier1_false_edges: list[dict] = []
    tier2_false_edges: list[dict] = []
    leakage_events: list[dict] = []
    dwarf_clean_audit_edges: list[dict] = []
    dwarf_clean_audited_sites: set[tuple[str, str, str]] = set()
    dwarf_clean_dirty_sites: set[tuple[str, str, str]] = set()

    for base in baseline_rows:
        aid = str(base.get("artifact_id") or base.get("repo_id", ""))
        cid = str(base.get("cell_id", ""))
        pair = (aid, cid)
        if evaluated_pairs and pair not in evaluated_pairs:
            continue

        site_hex = hex_norm(base["site"])
        t1_rec = status_by_key.get((aid, cid, "infra-only"), {})
        t2_rec = status_by_key.get((aid, cid, "full"), {})
        t1_status = str(t1_rec.get("status") or "MISSING")
        t2_status = str(t2_rec.get("status") or "MISSING")

        t1_site = (reports_by_pair.get(pair, {}).get("infra-only") or {}).get("sites", {}).get(site_hex)
        t2_site = (reports_by_pair.get(pair, {}).get("full") or {}).get("sites", {}).get(site_hex)

        funcs = symtab_cache.get(pair, [])

        # DWARF audit on recovered sites in Tier 1 & Tier 2
        if funcs:
            if _is_any_recovery(t1_site, t1_status):
                edges = audit_site_targets(
                    funcs=funcs,
                    artifact_id=aid,
                    cell_id=cid,
                    site_addr=site_hex,
                    targets=t1_site.get("targets") or [],
                )
                for e in edges:
                    tier1_false_edges.append({**e, "taxonomy_class": base.get("taxonomy_class"), "action": t1_site.get("action")})

            if _is_any_recovery(t2_site, t2_status):
                edges = audit_site_targets(
                    funcs=funcs,
                    artifact_id=aid,
                    cell_id=cid,
                    site_addr=site_hex,
                    targets=t2_site.get("targets") or [],
                )
                for e in edges:
                    tier2_false_edges.append({**e, "taxonomy_class": base.get("taxonomy_class"), "action": t2_site.get("action")})

        # 6b Non-Table Leakage detection (6b_tailcall and 6b_other)
        is_corpus = bool(base.get("is_corpus_source"))
        tax = str(base.get("taxonomy_class") or "")
        if is_corpus and tax in {"6b_tailcall", "6b_other"}:
            for tier_name, st_status, st_site in (
                ("infra-only", t1_status, t1_site),
                ("full", t2_status, t2_site),
            ):
                if _is_any_recovery(st_site, st_status):
                    leakage_events.append(
                        {
                            "tier": tier_name,
                            "artifact_id": aid,
                            "cell_id": cid,
                            "site": site_hex,
                            "taxonomy_class": tax,
                            "baseline_ghidra_status": base.get("ghidra_status"),
                            "action": st_site.get("action"),
                            "targets": st_site.get("targets") or [],
                            "graph_source": st_site.get("graph_source"),
                        }
                    )

        # DWARF audit on SKIPPED_BASELINE_CLEAN sites (kept strictly separate from 0+1 denominator)
        if t2_status == "OK" and t2_site and t2_site.get("action") == "SKIPPED_BASELINE_CLEAN":
            site_key = (aid, cid, site_hex)
            dwarf_clean_audited_sites.add(site_key)
            if funcs:
                edges = audit_site_targets(
                    funcs=funcs,
                    artifact_id=aid,
                    cell_id=cid,
                    site_addr=site_hex,
                    targets=t2_site.get("targets") or [],
                )
                if edges:
                    dwarf_clean_dirty_sites.add(site_key)
                    dwarf_clean_audit_edges.extend(edges)

        joined_rows.append(
            {
                "repo_id": base.get("repo_id"),
                "artifact_id": aid,
                "cell_id": cid,
                "site": site_hex,
                "is_corpus_source": is_corpus,
                "taxonomy_class": tax,
                "baseline_ghidra_status": base.get("ghidra_status"),
                "baseline_high_opcode": base.get("high_opcode"),
                "tier1_status": t1_status,
                "tier1_action": t1_site.get("action") if t1_site else None,
                "tier1_clean_after": t1_site.get("ghidra_clean_after") if t1_site else None,
                "tier1_targets": t1_site.get("targets") if t1_site else [],
                "tier1_reason": t1_site.get("reason") if t1_site else None,
                "tier2_status": t2_status,
                "tier2_action": t2_site.get("action") if t2_site else None,
                "tier2_clean_after": t2_site.get("ghidra_clean_after") if t2_site else None,
                "tier2_targets": t2_site.get("targets") if t2_site else [],
                "tier2_reason": t2_site.get("reason") if t2_site else None,
                "tier2_graph_source": t2_site.get("graph_source") if t2_site else None,
                "tier2_elapsed_ms": t2_site.get("elapsed_ms") if t2_site else None,
            }
        )

    # Corpus Class 0+1 metrics
    corpus_0_1 = [
        r for r in joined_rows if r["is_corpus_source"] and r["taxonomy_class"] in {"0", "1"}
    ]
    base_clean_0_1 = [r for r in corpus_0_1 if r["baseline_ghidra_status"] == "RECOVERED_CLEAN"]
    non_clean_0_1 = [r for r in corpus_0_1 if r["baseline_ghidra_status"] in _NON_CLEAN_STATUSES]

    t1_clean_0_1 = sum(
        1
        for r in non_clean_0_1
        if r["tier1_status"] == "OK"
        and r["tier1_action"] in _RECOVERED_ACTIONS
        and bool(r["tier1_clean_after"])
    )
    t2_clean_0_1 = sum(
        1
        for r in non_clean_0_1
        if r["tier2_status"] == "OK"
        and r["tier2_action"] in _RECOVERED_ACTIONS
        and bool(r["tier2_clean_after"])
    )
    t2_any_0_1 = sum(
        1
        for r in non_clean_0_1
        if r["tier2_status"] == "OK" and r["tier2_action"] in _RECOVERED_ACTIONS
    )
    t2_infra_part_0_1 = sum(
        1
        for r in non_clean_0_1
        if r["tier2_status"] == "OK"
        and r["tier2_action"] == "CLEANED_BY_INFRA"
        and bool(r["tier2_clean_after"])
    )
    t2_solver_part_0_1 = sum(
        1
        for r in non_clean_0_1
        if r["tier2_status"] == "OK"
        and r["tier2_action"] == "RECOVERED_BY_SOLVER"
        and bool(r["tier2_clean_after"])
    )

    denom_0_1 = len(non_clean_0_1)
    t1_pct = _pct(t1_clean_0_1, denom_0_1)
    t2_pct = _pct(t2_clean_0_1, denom_0_1)

    # graph_source breakdown on non_clean_0_1 in Tier 2
    graph_source_breakdown: dict[str, dict[str, int]] = {}
    for gs_key in ("cleaned_by_infra", "high_pcode", "raw_pcode", "no_graph", "runner_failed"):
        graph_source_breakdown[gs_key] = {
            "attempted": 0,
            "recovered_clean": 0,
            "recovered_any": 0,
            "refused": 0,
        }
    for r in non_clean_0_1:
        if r["tier2_status"] != "OK":
            graph_source_breakdown["runner_failed"]["attempted"] += 1
            continue
        act = r["tier2_action"]
        gs = r["tier2_graph_source"]
        if act == "CLEANED_BY_INFRA":
            b = graph_source_breakdown["cleaned_by_infra"]
            b["attempted"] += 1
            b["recovered_any"] += 1
            if r["tier2_clean_after"]:
                b["recovered_clean"] += 1
            continue
        bucket = gs if gs in {"high_pcode", "raw_pcode"} else "no_graph"
        b = graph_source_breakdown[bucket]
        b["attempted"] += 1
        if act == "RECOVERED_BY_SOLVER":
            b["recovered_any"] += 1
            if r["tier2_clean_after"]:
                b["recovered_clean"] += 1
        else:
            b["refused"] += 1

    # Breakdown by baseline ghidra_status & baseline high_opcode on non_clean_0_1
    def _group_0_1_metrics(key_fn) -> dict[str, dict]:
        groups: dict[str, list[dict]] = {}
        for row in non_clean_0_1:
            k = str(key_fn(row) or "UNKNOWN")
            groups.setdefault(k, []).append(row)
        out: dict[str, dict] = {}
        for k in sorted(groups):
            rows_g = groups[k]
            n = len(rows_g)
            c1 = sum(
                1
                for r in rows_g
                if r["tier1_status"] == "OK" and r["tier1_action"] in _RECOVERED_ACTIONS and bool(r["tier1_clean_after"])
            )
            c2 = sum(
                1
                for r in rows_g
                if r["tier2_status"] == "OK" and r["tier2_action"] in _RECOVERED_ACTIONS and bool(r["tier2_clean_after"])
            )
            out[k] = {
                "total": n,
                "tier1_clean": c1,
                "tier1_pct": _pct(c1, n),
                "tier2_clean": c2,
                "tier2_pct": _pct(c2, n),
                "delta_count": c2 - c1,
                "delta_pct_points": round(_pct(c2, n) - _pct(c1, n), 2),
            }
        return out

    by_baseline_status = _group_0_1_metrics(lambda r: r["baseline_ghidra_status"])
    by_baseline_high_opcode = _group_0_1_metrics(lambda r: r["baseline_high_opcode"])

    tier2_residual_reasons_0_1 = Counter(
        str(r["tier2_reason"] or r["tier2_action"] or r["tier2_status"])
        for r in non_clean_0_1
        if not (r["tier2_status"] == "OK" and r["tier2_action"] in _RECOVERED_ACTIONS and bool(r["tier2_clean_after"]))
    )

    # 6b leakage breakdown
    corpus_6b_tailcall = [r for r in joined_rows if r["is_corpus_source"] and r["taxonomy_class"] == "6b_tailcall"]
    corpus_6b_other_nc = [
        r
        for r in joined_rows
        if r["is_corpus_source"]
        and r["taxonomy_class"] == "6b_other"
        and r["baseline_ghidra_status"] in _NON_CLEAN_STATUSES
    ]
    t1_leaks = [e for e in leakage_events if e["tier"] == "infra-only"]
    t2_leaks = [e for e in leakage_events if e["tier"] == "full"]

    # Timing metrics
    t2_ms_all_solver = [
        float(r["tier2_elapsed_ms"])
        for r in joined_rows
        if r["tier2_status"] == "OK"
        and r["tier2_elapsed_ms"] is not None
        and r["tier2_action"] in {"RECOVERED_BY_SOLVER", "REFUSED_BY_SOLVER", "NO_FUNCTION", "NO_HIGH_PCODE"}
    ]
    t2_ms_0_1_solver = [
        float(r["tier2_elapsed_ms"])
        for r in non_clean_0_1
        if r["tier2_status"] == "OK"
        and r["tier2_elapsed_ms"] is not None
        and r["tier2_action"] in {"RECOVERED_BY_SOLVER", "REFUSED_BY_SOLVER", "NO_FUNCTION", "NO_HIGH_PCODE"}
    ]
    t1_elf_secs = [
        float(r["duration_sec"])
        for r in status_records
        if r.get("tier") == "infra-only" and r.get("status") == "OK" and r.get("duration_sec") is not None
    ]
    t2_elf_secs = [
        float(r["duration_sec"])
        for r in status_records
        if r.get("tier") == "full" and r.get("status") == "OK" and r.get("duration_sec") is not None
    ]

    # Runner health
    infra_status_counts = Counter(str(r.get("status")) for r in status_records if r.get("tier") == "infra-only")
    full_status_counts = Counter(str(r.get("status")) for r in status_records if r.get("tier") == "full")
    failed_artifacts = [
        {
            "artifact_id": r["artifact_id"],
            "cell_id": r["cell_id"],
            "tier": r["tier"],
            "status": r["status"],
            "error": r.get("error"),
        }
        for r in status_records
        if r.get("status") != "OK"
    ]

    # Separate clean-table audits (from plugin --audit-clean-tables + DWARF .symtab check)
    plugin_clean_audited = 0
    plugin_clean_with_edges = 0
    plugin_clean_edges: list[dict] = []
    for (aid, cid), tiers in sorted(reports_by_pair.items()):
        full_entry = tiers.get("full")
        if not full_entry:
            continue
        rep = full_entry["report"]
        plugin_clean_audited += int(rep.get("clean_tables_audited") or 0)
        plugin_clean_with_edges += int(rep.get("clean_tables_with_cross_function_edges") or 0)
        for audit_item in rep.get("clean_table_audits") or []:
            if not audit_item.get("clean", True):
                plugin_clean_edges.append(
                    {
                        "artifact_id": aid,
                        "cell_id": cid,
                        "site": hex_norm(audit_item["address"]),
                        "prev_func_entry": audit_item.get("prev_func_entry"),
                        "next_func_entry": audit_item.get("next_func_entry"),
                        "cross_function_targets": [
                            hex_norm(t) for t in (audit_item.get("cross_function_targets") or [])
                        ],
                    }
                )

    clean_audits = {
        "schema_version": 1,
        "note": "Baseline-clean Ghidra jump tables audited separately; excluded from the Class 0+1 non-clean denominator.",
        "plugin_audit": {
            "clean_tables_audited": plugin_clean_audited,
            "clean_tables_with_cross_function_edges": plugin_clean_with_edges,
            "cross_function_entries": plugin_clean_edges,
        },
        "dwarf_audit": {
            "clean_tables_audited": len(dwarf_clean_audited_sites),
            "clean_tables_with_cross_function_edges": len(dwarf_clean_dirty_sites),
            "cross_function_edges": dwarf_clean_audit_edges,
        },
    }

    summary = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "baseline_run_dir": str(baseline_run_dir),
        "out_dir": str(out_dir),
        "evaluated_artifacts": len(evaluated_pairs),
        "runner_health": {
            "infra_only_status_counts": dict(sorted(infra_status_counts.items())),
            "full_status_counts": dict(sorted(full_status_counts.items())),
            "failed_artifacts": failed_artifacts,
            "symtab_errors": [
                {"artifact_id": k[0], "cell_id": k[1], "error": v}
                for k, v in sorted(symtab_errors.items())
            ],
        },
        "class_0_1_overall": {
            "total": len(corpus_0_1),
            "baseline_clean": len(base_clean_0_1),
            "baseline_pct": _pct(len(base_clean_0_1), len(corpus_0_1)),
            "tier1_total_clean": len(base_clean_0_1) + t1_clean_0_1,
            "tier1_total_pct": _pct(len(base_clean_0_1) + t1_clean_0_1, len(corpus_0_1)),
            "tier2_total_clean": len(base_clean_0_1) + t2_clean_0_1,
            "tier2_total_pct": _pct(len(base_clean_0_1) + t2_clean_0_1, len(corpus_0_1)),
        },
        "class_0_1_non_clean": {
            "total": denom_0_1,
            "baseline": {"clean_recovered": 0, "pct": 0.0},
            "tier1_infra_only": {"clean_recovered": t1_clean_0_1, "pct": t1_pct},
            "tier2_full": {
                "clean_recovered": t2_clean_0_1,
                "pct": t2_pct,
                "recovered_any": t2_any_0_1,
                "cleaned_by_infra_part": t2_infra_part_0_1,
                "recovered_by_solver_part": t2_solver_part_0_1,
            },
            "delta_tier2_minus_tier1": {
                "count": t2_clean_0_1 - t1_clean_0_1,
                "pct_points": round(t2_pct - t1_pct, 2),
            },
        },
        "graph_source_breakdown_0_1": graph_source_breakdown,
        "by_baseline_ghidra_status_0_1": by_baseline_status,
        "by_baseline_high_opcode_0_1": by_baseline_high_opcode,
        "tier2_residual_reasons_0_1": dict(sorted(tier2_residual_reasons_0_1.items())),
        "timing": {
            "tier2_site_elapsed_ms_all_solver": _timing_stats(t2_ms_all_solver),
            "tier2_site_elapsed_ms_0_1_solver": _timing_stats(t2_ms_0_1_solver),
            "tier1_elf_duration_sec": _timing_stats(t1_elf_secs),
            "tier2_elf_duration_sec": _timing_stats(t2_elf_secs),
        },
        "dwarf_oracle": {
            "tier1_cross_function_false_edges_count": len(tier1_false_edges),
            "tier1_cross_function_false_edges": tier1_false_edges,
            "tier2_cross_function_false_edges_count": len(tier2_false_edges),
            "tier2_cross_function_false_edges": tier2_false_edges,
        },
        "non_table_6b_leakage": {
            "total_non_clean_6b": len(corpus_6b_tailcall) + len(corpus_6b_other_nc),
            "tailcall_total": len(corpus_6b_tailcall),
            "other_total": len(corpus_6b_other_nc),
            "tier1_leaked": len(t1_leaks),
            "tier2_leaked": len(t2_leaks),
            "leakage_events": leakage_events,
        },
        "clean_table_audits_summary": {
            "plugin_clean_tables_audited": plugin_clean_audited,
            "plugin_clean_tables_with_cross_function_edges": plugin_clean_with_edges,
            "dwarf_clean_tables_audited": len(dwarf_clean_audited_sites),
            "dwarf_clean_tables_with_cross_function_edges": len(dwarf_clean_dirty_sites),
        },
    }
    return summary, clean_audits, joined_rows


def _fmt_ms(stats: dict) -> str:
    if stats.get("p50") is None:
        return "n/a"
    return f"p50={stats['p50']} ms / p95={stats['p95']} ms (n={stats['count']})"


def _fmt_sec(stats: dict) -> str:
    if stats.get("p50") is None:
        return "n/a"
    return f"p50={stats['p50']} s / p95={stats['p95']} s (n={stats['count']})"


def render_ablation_report(summary: dict, clean_audits: dict) -> str:
    """Render ABLATION_REPORT.md with 3-column comparison, timing, DWARF audit, and 6b leakage."""
    c01 = summary["class_0_1_non_clean"]
    ov = summary["class_0_1_overall"]
    gs = summary["graph_source_breakdown_0_1"]
    timing = summary["timing"]
    dwarf = summary["dwarf_oracle"]
    leak = summary["non_table_6b_leakage"]
    delta = c01["delta_tier2_minus_tier1"]
    denom = c01["total"]
    leak_denom = leak["total_non_clean_6b"]

    lines: list[str] = [
        "# Direction A 2-Tier Ablation & DWARF Audit Report",
        "",
        f"- **Evaluated artifacts**: `{summary['evaluated_artifacts']}`",
        f"- **Class 0+1 non-clean target gap denominator**: `{denom}` (excluded baseline-clean: `{ov['baseline_clean']}`)",
        f"- **Net algorithmic delta (`Delta = Tier2 - Tier1`)**: `{delta['count']:+d}` sites (`{delta['pct_points']:+.2f}` percentage points)",
        "",
        "## 1. 3-Column Comparison (Class 0+1 & Safety)",
        "",
        "| Metric | Baseline Ghidra 12.1.4 | Tier 1: infra-only | Tier 2: full Direction A |",
        "|---|---:|---:|---:|",
        (
            f"| Class 0+1 non-clean recovery (`/{denom}`) | "
            f"0 / {denom} (0.0%) | "
            f"{c01['tier1_infra_only']['clean_recovered']} / {denom} ({c01['tier1_infra_only']['pct']:.2f}%) | "
            f"{c01['tier2_full']['clean_recovered']} / {denom} ({c01['tier2_full']['pct']:.2f}%) |"
        ),
        (
            f"| Overall Class 0+1 clean (`/{ov['total']}`) | "
            f"{ov['baseline_clean']} / {ov['total']} ({ov['baseline_pct']:.2f}%) | "
            f"{ov['tier1_total_clean']} / {ov['total']} ({ov['tier1_total_pct']:.2f}%) | "
            f"{ov['tier2_total_clean']} / {ov['total']} ({ov['tier2_total_pct']:.2f}%) |"
        ),
        (
            f"| DWARF Cross-Function False Edges (target: `0`) | "
            f"see `--audit-clean-tables` | "
            f"{dwarf['tier1_cross_function_false_edges_count']} | "
            f"{dwarf['tier2_cross_function_false_edges_count']} |"
        ),
        (
            f"| 6b Non-Table Leakage (`/{leak_denom}`: {leak['tailcall_total']} tailcall + {leak['other_total']} other) | "
            f"0 / {leak_denom} | "
            f"{leak['tier1_leaked']} / {leak_denom} | "
            f"{leak['tier2_leaked']} / {leak_denom} |"
        ),
        (
            f"| Per-ELF duration (`p50 / p95`) | "
            f"n/a | "
            f"{_fmt_sec(timing['tier1_elf_duration_sec'])} | "
            f"{_fmt_sec(timing['tier2_elf_duration_sec'])} |"
        ),
        (
            f"| Per-site solver `elapsed_ms` (`p50 / p95`, Class 0+1) | "
            f"n/a | "
            f"n/a | "
            f"{_fmt_ms(timing['tier2_site_elapsed_ms_0_1_solver'])} |"
        ),
        "",
        f"- **Tier 2 composition on Class 0+1 non-clean**: `CLEANED_BY_INFRA={c01['tier2_full']['cleaned_by_infra_part']}`, `RECOVERED_BY_SOLVER (clean)={c01['tier2_full']['recovered_by_solver_part']}`, `recovered_any={c01['tier2_full']['recovered_any']}`.",
        f"- **Tier 2 per-site solver `elapsed_ms` (all solver-evaluated sites)**: {_fmt_ms(timing['tier2_site_elapsed_ms_all_solver'])}.",
        "",
        "## 2. Tier 2 Graph Source Breakdown (`high_pcode` vs `raw_pcode` on Class 0+1 non-clean)",
        "",
        "| Graph Source / Stage | Attempted | Recovered Clean | Recovered Any | Refused / Unresolved |",
        "|---|---:|---:|---:|---:|",
    ]
    for key in ("cleaned_by_infra", "high_pcode", "raw_pcode", "no_graph", "runner_failed"):
        row = gs[key]
        lines.append(
            f"| `{key}` | {row['attempted']} | {row['recovered_clean']} | {row['recovered_any']} | {row['refused']} |"
        )

    lines.extend(
        [
            "",
            "## 3. Breakdown by Baseline `ghidra_status` (Class 0+1 non-clean)",
            "",
            "| Baseline `ghidra_status` | Total | Tier 1: infra-only | Tier 2: full | Delta |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for key, row in summary["by_baseline_ghidra_status_0_1"].items():
        lines.append(
            f"| `{key}` | {row['total']} | {row['tier1_clean']} ({row['tier1_pct']:.2f}%) | "
            f"{row['tier2_clean']} ({row['tier2_pct']:.2f}%) | {row['delta_count']:+d} ({row['delta_pct_points']:+.2f} pp) |"
        )

    lines.extend(
        [
            "",
            "## 4. Breakdown by Baseline `high_opcode` & Residual Refusals (Class 0+1 non-clean)",
            "",
            "| Baseline `high_opcode` | Total | Tier 1: infra-only | Tier 2: full | Delta |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for key, row in summary["by_baseline_high_opcode_0_1"].items():
        lines.append(
            f"| `{key}` | {row['total']} | {row['tier1_clean']} ({row['tier1_pct']:.2f}%) | "
            f"{row['tier2_clean']} ({row['tier2_pct']:.2f}%) | {row['delta_count']:+d} ({row['delta_pct_points']:+.2f} pp) |"
        )

    lines.append("")
    lines.append("### Residual Non-Recovered Reasons (Tier 2, Class 0+1)")
    lines.append("")
    if summary["tier2_residual_reasons_0_1"]:
        for reason, cnt in summary["tier2_residual_reasons_0_1"].items():
            lines.append(f"- `{reason}`: `{cnt}`")
    else:
        lines.append("- None (`0` residual sites)")

    plug_audit = clean_audits["plugin_audit"]
    dwarf_audit = clean_audits["dwarf_audit"]
    lines.extend(
        [
            "",
            "## 5. Separate `--audit-clean-tables` Summary (Baseline-Clean Jump Tables)",
            "",
            "> Strictly excluded from the Class 0+1 non-clean denominator above.",
            "",
            f"- **Plugin `F_stakes` audit**: `clean_tables_audited={plug_audit['clean_tables_audited']}`, `clean_tables_with_cross_function_edges={plug_audit['clean_tables_with_cross_function_edges']}`",
            f"- **DWARF `.symtab` cross-check**: `clean_tables_audited={dwarf_audit['clean_tables_audited']}`, `clean_tables_with_cross_function_edges={dwarf_audit['clean_tables_with_cross_function_edges']}`",
        ]
    )
    if dwarf_audit["cross_function_edges"]:
        lines.append("")
        lines.append("Sample DWARF cross-function edges on baseline-clean tables (up to 20):")
        lines.append("")
        lines.append("| Artifact | Cell | Site | Site Func | Target | Target Func |")
        lines.append("|---|---|---|---|---|---|")
        for edge in dwarf_audit["cross_function_edges"][:20]:
            lines.append(
                f"| `{edge['artifact_id']}` | `{edge['cell_id']}` | `{edge['site']}` | "
                f"`{edge['site_func']}` | `{edge['target']}` | `{edge['target_func']}` |"
            )

    health = summary["runner_health"]
    lines.extend(
        [
            "",
            "## 6. Runner Health & Structured Failures",
            "",
            f"- **Tier 1 (`infra-only`) statuses**: `{json.dumps(health['infra_only_status_counts'])}`",
            f"- **Tier 2 (`full`) statuses**: `{json.dumps(health['full_status_counts'])}`",
            f"- **Failed artifact passes**: `{len(health['failed_artifacts'])}`",
        ]
    )
    return "\n".join(lines) + "\n"


def export_ablation_summary(out_dir: Path, export_dir: Path) -> list[Path]:
    """Copy finalized summary files (without raw ELF/logs) to export_dir."""
    out_dir = Path(out_dir)
    export_dir = Path(export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)
    exported: list[Path] = []
    for filename in ("ABLATION_REPORT.md", "ablation_summary.json", "clean_table_audits.json"):
        src = out_dir / filename
        if not src.is_file():
            raise FileNotFoundError(f"Missing ablation output to export: {src}")
        dst = export_dir / filename
        shutil.copy2(src, dst)
        exported.append(dst)
    return exported


def run_ablate_pipeline(
    config: dict,
    baseline_run_dir: Path,
    out_dir: Path,
    *,
    extension_zip: Path | None = None,
    ghidra_home_override: Path | str | None = None,
    workers: int = 4,
    timeout: int = 300,
    resume: bool = False,
    limit: int | None = None,
    repo_filter: set[str] | None = None,
    cell_filter: set[str] | None = None,
    export_dir: Path | None = None,
) -> dict:
    """End-to-end 2-tier ablation runner, DWARF oracle check, report writer, and optional export."""
    out_dir = Path(out_dir)
    status_records = run_ablation_corpus(
        config=config,
        baseline_run_dir=baseline_run_dir,
        out_dir=out_dir,
        extension_zip=extension_zip,
        ghidra_home_override=ghidra_home_override,
        workers=workers,
        timeout=timeout,
        resume=resume,
        limit=limit,
        repo_filter=repo_filter,
        cell_filter=cell_filter,
    )
    summary, clean_audits, joined_rows = aggregate_ablation(
        baseline_run_dir=baseline_run_dir,
        out_dir=out_dir,
        status_records=status_records,
    )
    write_json(out_dir / "ablation_summary.json", summary)
    write_json(out_dir / "clean_table_audits.json", clean_audits)
    _write_jsonl_atomic(out_dir / "ablation_sites.jsonl", joined_rows)
    report_md = render_ablation_report(summary, clean_audits)
    (out_dir / "ABLATION_REPORT.md").write_text(report_md, encoding="utf-8")

    if export_dir is not None:
        export_ablation_summary(out_dir, Path(export_dir))

    return summary



