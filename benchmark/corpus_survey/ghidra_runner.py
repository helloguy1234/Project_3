"""Isolated headless Ghidra runner for RV32I/RV32IC CorpusSurveyScan."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
import time
import uuid

from benchmark.core.config import ghidra_home
from benchmark.core.models import BenchmarkError
from benchmark.core.paths import ROOT
from benchmark.core.process import invoke


@dataclass(frozen=True)
class ScanOutcome:
    elf_path: Path
    status: str
    survey_json: Path | None
    duration_sec: float
    error: str | None = None


def _safe_slug(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("_")
    return cleaned or "elf"


def build_scan_command(
    home: Path,
    stripped_elf: Path,
    work_dir: Path,
    out_dir: Path,
    log_prefix: Path,
    analysis_timeout: int,
    survey_json: Path | None = None,
) -> list[str]:
    home = Path(home)
    stripped_elf = Path(stripped_elf)
    work_dir = Path(work_dir)
    out_dir = Path(out_dir)
    log_prefix = Path(log_prefix)
    expected_json = survey_json if survey_json is not None else (out_dir / f"{stripped_elf.name}.survey.json")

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
        "CorpusSurveyScan",
        "-import",
        str(stripped_elf.resolve()),
        "-processor",
        "RISCV:LE:32:default",
        "-cspec",
        "gcc",
        "-scriptPath",
        str((ROOT / "benchmark/ghidra_scripts").resolve()),
        "-postScript",
        "CorpusSurveyScan.java",
        str(out_dir.resolve()),
        str(expected_json.resolve()),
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
    return command


def scan_elf(
    config: dict,
    stripped_elf: Path,
    out_dir: Path,
    timeout: int = 300,
) -> ScanOutcome:
    t0 = time.monotonic()
    stripped_elf = Path(stripped_elf)
    out_dir = Path(out_dir)

    if not stripped_elf.is_file():
        return ScanOutcome(
            elf_path=stripped_elf,
            status="GHIDRA_FAILED",
            survey_json=None,
            duration_sec=time.monotonic() - t0,
            error=f"Stripped ELF does not exist: {stripped_elf}",
        )

    try:
        home = ghidra_home(config, version=str(config.get("ghidra_version", "12.1.4")))
    except BenchmarkError as exc:
        return ScanOutcome(
            elf_path=stripped_elf,
            status=exc.info.category,
            survey_json=None,
            duration_sec=time.monotonic() - t0,
            error=str(exc),
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = out_dir / "logs"
    logs_dir.mkdir(exist_ok=True)

    slug = _safe_slug(stripped_elf.stem)
    ghidra_work_root = out_dir / "ghidra_work"
    work_dir = ghidra_work_root / f"{slug}_{uuid.uuid4().hex[:8]}"
    for sub in ("project", "settings", "cache", "temp"):
        (work_dir / sub).mkdir(parents=True, exist_ok=True)

    expected_json = out_dir / f"{stripped_elf.name}.survey.json"
    expected_json.unlink(missing_ok=True)

    log_prefix = logs_dir / f"ghidra_{slug}"
    analysis_timeout = max(30, min(int(timeout), 240))
    command = build_scan_command(
        home=home,
        stripped_elf=stripped_elf,
        work_dir=work_dir,
        out_dir=out_dir,
        log_prefix=log_prefix,
        analysis_timeout=analysis_timeout,
        survey_json=expected_json,
    )

    try:
        invoke(
            command,
            out_dir,
            label=f"ghidra_{slug}",
            timeout=timeout,
            category="GHIDRA_FAILED",
        )
    except BenchmarkError as exc:
        mapped_status = "GHIDRA_TIMEOUT" if exc.info.category == "TIMEOUT" else "GHIDRA_FAILED"
        return ScanOutcome(
            elf_path=stripped_elf,
            status=mapped_status,
            survey_json=None,
            duration_sec=time.monotonic() - t0,
            error=str(exc),
        )
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
        try:
            if ghidra_work_root.exists() and not any(ghidra_work_root.iterdir()):
                ghidra_work_root.rmdir()
        except OSError:
            pass

    if not expected_json.is_file():
        return ScanOutcome(
            elf_path=stripped_elf,
            status="GHIDRA_FAILED",
            survey_json=None,
            duration_sec=time.monotonic() - t0,
            error=f"CorpusSurveyScan did not produce expected JSON: {expected_json}",
        )

    try:
        payload = json.loads(expected_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return ScanOutcome(
            elf_path=stripped_elf,
            status="GHIDRA_FAILED",
            survey_json=None,
            duration_sec=time.monotonic() - t0,
            error=f"Malformed survey JSON {expected_json}: {exc}",
        )

    if not isinstance(payload, dict) or payload.get("schema_version") != 1 or not isinstance(payload.get("sites"), list):
        return ScanOutcome(
            elf_path=stripped_elf,
            status="GHIDRA_FAILED",
            survey_json=None,
            duration_sec=time.monotonic() - t0,
            error=f"Invalid survey JSON schema in {expected_json}",
        )

    return ScanOutcome(
        elf_path=stripped_elf,
        status="OK",
        survey_json=expected_json,
        duration_sec=time.monotonic() - t0,
        error=None,
    )
