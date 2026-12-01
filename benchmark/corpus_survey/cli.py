"""Unified CLI for RV32I/RV32IC empirical corpus survey."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import posixpath
import sys

from riscv_recovery.finite_set import BlockMemory

from benchmark.core.config import load_config
from benchmark.core.models import BenchmarkError
from benchmark.core.paths import ROOT
from benchmark.core.storage import read_json, write_json
from benchmark.core.toolchain import backend, wsl_path

from .ablation_eval import run_ablate_pipeline
from .aggregator import generate_report
from .builder import _repo_dir_name_for, build_cell
from .classifier import classify_site, extract_rodata_ranges, write_spot_check_sample
from .dwarf_mapper import map_sites_with_dwarf
from .fetcher import fetch_repos
from .ghidra_runner import ScanOutcome, scan_elf
from .recipes import get_recipes
from .registry import RepoSpec, default_build_matrix, default_repos, run_preflight


def _select_specs(batch: str, include_fallbacks: bool, repos_arg: str | None) -> list[RepoSpec]:
    batch_arg = None if batch == "all" else int(batch)
    specs = default_repos(batch=batch_arg, include_fallbacks=include_fallbacks)
    if repos_arg is not None:
        wanted = [item.strip() for item in repos_arg.split(",") if item.strip()]
        if not wanted:
            raise ValueError("--repos must specify at least one repo id")
        wanted_set = set(wanted)
        specs = [s for s in specs if s.id in wanted_set]
        unknown = wanted_set - {s.id for s in specs}
        if unknown:
            raise ValueError(f"Unknown or out-of-scope repo id(s): {sorted(unknown)}")
    return specs


def _select_cells(matrix: str, configs_arg: str | None):
    cells = default_build_matrix(matrix)
    if configs_arg is not None:
        wanted = [item.strip() for item in configs_arg.split(",") if item.strip()]
        if not wanted:
            raise ValueError("--configs must specify at least one cell_id")
        wanted_set = set(wanted)
        cells = [c for c in cells if c.cell_id in wanted_set]
        unknown = wanted_set - {c.cell_id for c in cells}
        if unknown:
            raise ValueError(f"Unknown or out-of-scope cell_id(s): {sorted(unknown)}")
    return cells


def _parse_csv_filter(value: str | None) -> set[str] | None:
    if value is None:
        return None
    items = {item.strip() for item in value.split(",") if item.strip()}
    if not items:
        raise ValueError("Filter argument must not be empty")
    return items


def _load_jsonl_keyed(path: Path) -> dict[tuple[str, str], dict]:
    records: dict[tuple[str, str], dict] = {}
    if not path.is_file():
        return records
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        item = json.loads(line)
        key = (str(item.get("artifact_id") or item.get("repo_id")), str(item["cell_id"]))
        records[key] = item
    return records


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(row, ensure_ascii=False) for row in rows]
    temp = path.with_name(path.name + ".tmp")
    temp.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    temp.replace(path)


def _load_build_artifacts(run_dir: Path) -> list[dict]:
    manifest_path = run_dir / "build_manifest.json"
    status_path = run_dir / "build_status.jsonl"
    if not manifest_path.is_file() and not status_path.is_file():
        raise FileNotFoundError(f"Missing build_manifest.json and build_status.jsonl in {run_dir}")
    merged: dict[tuple[str, str], dict] = {}
    if manifest_path.is_file():
        data = read_json(manifest_path)
        for item in data.get("artifacts") or []:
            key = (str(item.get("artifact_id") or item["repo_id"]), str(item["cell_id"]))
            merged[key] = item
    if status_path.is_file():
        merged.update(_load_jsonl_keyed(status_path))
    return list(merged.values())


def _artifact_parts(artifact_id: str) -> list[str]:
    return [p for p in artifact_id.replace("\\", "/").split("/") if p and p not in {".", ".."}]


def _matches_filters(item: dict, repo_filter: set[str] | None, cell_filter: set[str] | None) -> bool:
    if repo_filter is not None:
        if item.get("repo_id") not in repo_filter and item.get("artifact_id") not in repo_filter:
            return False
    if cell_filter is not None and item.get("cell_id") not in cell_filter:
        return False
    return True


def _union_ordered(*seqs: list[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for seq in seqs:
        for val in seq:
            if val not in seen:
                seen.add(val)
                merged.append(val)
    return merged


def _run_build(
    config: dict,
    run_dir: Path,
    corpus_root: Path,
    run_id: str,
    specs: list[RepoSpec],
    matrix_arg: str | None,
    configs_arg: str | None,
    resume: bool,
    partial_filter: bool = False,
) -> tuple[dict, list[dict]]:
    from . import SCHEMA_VERSION

    run_dir.mkdir(parents=True, exist_ok=True)
    build_status_path = run_dir / "build_status.jsonl"
    manifest_path = run_dir / "build_manifest.json"

    preserve_existing = resume or partial_filter
    existing_builds: dict[tuple[str, str], dict] = {}
    prior_manifest: dict = {}
    if preserve_existing:
        if manifest_path.is_file():
            prior_manifest = read_json(manifest_path)
            for item in prior_manifest.get("artifacts") or []:
                key = (str(item.get("artifact_id") or item["repo_id"]), str(item["cell_id"]))
                existing_builds[key] = item
        existing_builds.update(_load_jsonl_keyed(build_status_path))

    effective_matrix = matrix_arg or (prior_manifest.get("matrix") if preserve_existing else None) or "pilot"
    cells = _select_cells(effective_matrix, configs_arg)
    manifest_matrix = (
        "full"
        if effective_matrix == "full" or (preserve_existing and prior_manifest.get("matrix") == "full")
        else effective_matrix
    )

    build_records: list[dict] = []

    def _flush_manifest() -> dict:
        all_artifacts = list(existing_builds.values()) if preserve_existing else build_records
        if preserve_existing and existing_builds:
            _write_jsonl(build_status_path, all_artifacts)
        manifest_ok = sum(1 for item in all_artifacts if item.get("status") == "OK")
        manifest_failed = len(all_artifacts) - manifest_ok
        merged_repos = (
            _union_ordered(
                list(prior_manifest.get("repos") or []),
                [str(item["repo_id"]) for item in all_artifacts if item.get("repo_id")],
                [s.id for s in specs],
            )
            if preserve_existing
            else [s.id for s in specs]
        )
        merged_cells = (
            _union_ordered(
                list(prior_manifest.get("cells") or []),
                [str(item["cell_id"]) for item in all_artifacts if item.get("cell_id")],
                [c.cell_id for c in cells],
            )
            if preserve_existing
            else [c.cell_id for c in cells]
        )
        manifest_obj = {
            "schema_version": SCHEMA_VERSION,
            "run_id": run_id,
            "matrix": manifest_matrix,
            "repos": merged_repos,
            "cells": merged_cells,
            "summary": {
                "total": len(all_artifacts),
                "ok": manifest_ok,
                "failed": manifest_failed,
            },
            "artifacts": all_artifacts,
        }
        write_json(manifest_path, manifest_obj)
        return manifest_obj

    manifest: dict = {}
    try:
        for spec in specs:
            recipes = get_recipes(spec.id, corpus_root)
            for recipe in recipes:
                for cell in cells:
                    key = (recipe.artifact_id, cell.cell_id)
                    if resume and key in existing_builds:
                        prev = existing_builds[key]
                        dbg = prev.get("debug_elf")
                        stp = prev.get("stripped_elf")
                        if prev.get("status") == "OK" and dbg and stp and Path(dbg).is_file() and Path(stp).is_file():
                            build_records.append(prev)
                            continue
                    art = build_cell(config, recipe, cell, corpus_root, run_dir)
                    rec = art.to_dict()
                    existing_builds[key] = rec
                    build_records.append(rec)
                    _write_jsonl(build_status_path, list(existing_builds.values()))
    finally:
        if existing_builds or build_records:
            manifest = _flush_manifest()

    if not manifest:
        manifest = _flush_manifest()
    return manifest, build_records


def _run_scan(
    config: dict,
    run_dir: Path,
    repo_filter: set[str] | None,
    cell_filter: set[str] | None,
    timeout: int,
    resume: bool,
) -> tuple[list[dict], int]:
    build_items = _load_build_artifacts(run_dir)
    selected = [item for item in build_items if _matches_filters(item, repo_filter, cell_filter)]
    status_path = run_dir / "scan_status.jsonl"
    existing = _load_jsonl_keyed(status_path)

    selected_records: list[dict] = []
    for item in selected:
        artifact_id = str(item.get("artifact_id") or item["repo_id"])
        cell_id = str(item["cell_id"])
        key = (artifact_id, cell_id)
        current_text_sha256 = (item.get("check") or {}).get("text_sha256")

        if resume and key in existing:
            prev = existing[key]
            prev_json = prev.get("survey_json")
            prev_sha = prev.get("text_sha256")
            if (
                prev.get("status") == "OK"
                and prev_json
                and Path(prev_json).is_file()
                and (prev_sha is None or current_text_sha256 is None or prev_sha == current_text_sha256)
            ):
                selected_records.append(prev)
                continue

        if item.get("status") != "OK" or not item.get("stripped_elf"):
            rec = {
                "repo_id": item["repo_id"],
                "recipe_id": item.get("recipe_id"),
                "artifact_id": artifact_id,
                "cell_id": cell_id,
                "stripped_elf": item.get("stripped_elf"),
                "status": f"SKIPPED_BUILD_{item.get('status', 'FAILED')}",
                "survey_json": None,
                "text_sha256": current_text_sha256,
                "duration_sec": 0.0,
                "error": item.get("error"),
            }
        else:
            out_dir = run_dir / "scan" / Path(*_artifact_parts(artifact_id)) / cell_id
            outcome: ScanOutcome = scan_elf(config, Path(item["stripped_elf"]), out_dir, timeout=timeout)
            rec = {
                "repo_id": item["repo_id"],
                "recipe_id": item.get("recipe_id"),
                "artifact_id": artifact_id,
                "cell_id": cell_id,
                "stripped_elf": str(outcome.elf_path),
                "status": outcome.status,
                "survey_json": str(outcome.survey_json) if outcome.survey_json is not None else None,
                "text_sha256": current_text_sha256,
                "duration_sec": round(outcome.duration_sec, 3),
                "error": outcome.error,
            }

        existing[key] = rec
        selected_records.append(rec)
        _write_jsonl(status_path, list(existing.values()))

    ok_count = sum(1 for r in selected_records if r["status"] == "OK")
    failed_count = len(selected_records) - ok_count
    return selected_records, failed_count


def _load_sites_grouped(sites_path: Path) -> dict[tuple[str, str], list[dict]]:
    grouped: dict[tuple[str, str], list[dict]] = {}
    if not sites_path.is_file():
        return grouped
    for raw in sites_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        row = json.loads(line)
        key = (str(row.get("artifact_id") or row["repo_id"]), str(row["cell_id"]))
        grouped.setdefault(key, []).append(row)
    return grouped


def _run_classify(
    config: dict,
    run_dir: Path,
    corpus_root: Path,
    repo_filter: set[str] | None,
    cell_filter: set[str] | None,
    spot_check_max: int,
    resume: bool = False,
) -> dict:
    build_items = _load_build_artifacts(run_dir)
    build_map = {
        (str(item.get("artifact_id") or item["repo_id"]), str(item["cell_id"])): item
        for item in build_items
    }
    scan_path = run_dir / "scan_status.jsonl"
    if not scan_path.is_file():
        raise FileNotFoundError(f"Missing scan_status.jsonl in {run_dir}")
    scan_items = list(_load_jsonl_keyed(scan_path).values())

    use_wsl = backend(config) == "wsl"
    corpus_root_resolved = corpus_root.resolve()
    corpus_root_arg = wsl_path(config, corpus_root_resolved) if use_wsl else str(corpus_root_resolved)

    sites_path = run_dir / "sites.jsonl"
    classify_status_path = run_dir / "classify_status.jsonl"
    preserve_existing = resume or repo_filter is not None or cell_filter is not None
    existing_classify = _load_jsonl_keyed(classify_status_path) if preserve_existing else {}
    legacy_sites_by_key: dict[tuple[str, str], list[dict]] = {}
    if preserve_existing and sites_path.is_file():
        for k, rows in _load_sites_grouped(sites_path).items():
            if k not in existing_classify:
                legacy_sites_by_key[k] = rows

    selected_ok_pairs = 0

    try:
        for scan_item in scan_items:
            if not _matches_filters(scan_item, repo_filter, cell_filter):
                continue
            if scan_item.get("status") != "OK" or not scan_item.get("survey_json"):
                continue
            artifact_id = str(scan_item.get("artifact_id") or scan_item["repo_id"])
            cell_id = str(scan_item["cell_id"])
            key = (artifact_id, cell_id)
            build_item = build_map.get(key)
            if not build_item or not build_item.get("debug_elf") or not build_item.get("stripped_elf"):
                continue

            current_text_sha256 = (build_item.get("check") or {}).get("text_sha256")
            if resume and key in existing_classify:
                prev = existing_classify[key]
                prev_sites = prev.get("sites_jsonl")
                prev_sha = prev.get("text_sha256")
                if (
                    prev.get("status") == "OK"
                    and prev_sites
                    and Path(prev_sites).is_file()
                    and prev.get("survey_json") == scan_item.get("survey_json")
                    and (prev_sha is None or current_text_sha256 is None or prev_sha == current_text_sha256)
                ):
                    selected_ok_pairs += 1
                    continue

            survey_path = Path(scan_item["survey_json"])
            debug_elf = Path(build_item["debug_elf"])
            stripped_elf = Path(build_item["stripped_elf"])
            survey_data = json.loads(survey_path.read_text(encoding="utf-8"))
            raw_sites = survey_data.get("sites", [])

            repo_id = str(scan_item["repo_id"])
            repo_dir_name = _repo_dir_name_for(repo_id)
            corpus_repo_wsl = (
                posixpath.join(corpus_root_arg, repo_dir_name)
                if use_wsl
                else str(corpus_root_resolved / repo_dir_name)
            )
            local_repo_dir = corpus_root_resolved / repo_dir_name

            mapped_sites = map_sites_with_dwarf(
                config,
                debug_elf,
                raw_sites,
                corpus_repo_wsl,
                local_corpus_dir=local_repo_dir,
            )

            elf_bytes = stripped_elf.read_bytes()
            elf_memory = BlockMemory.from_elf_bytes(elf_bytes)
            rodata_ranges = extract_rodata_ranges(elf_bytes)
            is_rvc = bool((build_item.get("check") or {}).get("is_rvc", survey_data.get("alignment", 2) == 2))
            alignment = 2 if is_rvc else 4

            elf_classified: list[dict] = []
            for ms in mapped_sites:
                enriched = {
                    **ms,
                    "repo_id": repo_id,
                    "recipe_id": build_item.get("recipe_id"),
                    "artifact_id": artifact_id,
                    "cell_id": cell_id,
                    "is_rvc": is_rvc,
                }
                elf_classified.append(
                    classify_site(enriched, elf_memory, alignment, rodata_ranges=rodata_ranges)
                )

            per_elf_sites_path = run_dir / "classify" / Path(*_artifact_parts(artifact_id)) / cell_id / "sites.jsonl"
            _write_jsonl(per_elf_sites_path, elf_classified)

            elf_corpus = [s for s in elf_classified if s.get("is_corpus_source")]
            elf_dwarf_resolved = sum(1 for s in elf_corpus if s.get("source_file") and s.get("source_line"))
            existing_classify[key] = {
                "repo_id": repo_id,
                "recipe_id": build_item.get("recipe_id"),
                "artifact_id": artifact_id,
                "cell_id": cell_id,
                "status": "OK",
                "sites_jsonl": str(per_elf_sites_path),
                "survey_json": str(survey_path),
                "text_sha256": current_text_sha256,
                "total_sites": len(elf_classified),
                "corpus_sites": len(elf_corpus),
                "dwarf_resolved": elf_dwarf_resolved,
            }
            legacy_sites_by_key.pop(key, None)
            _write_jsonl(classify_status_path, list(existing_classify.values()))
            selected_ok_pairs += 1
    finally:
        merged_sites: list[dict] = []
        for key, rec in existing_classify.items():
            per_path_str = rec.get("sites_jsonl")
            if rec.get("status") == "OK" and per_path_str and Path(per_path_str).is_file():
                for raw in Path(per_path_str).read_text(encoding="utf-8").splitlines():
                    line = raw.strip()
                    if line:
                        merged_sites.append(json.loads(line))
        for key, rows in legacy_sites_by_key.items():
            if key not in existing_classify:
                merged_sites.extend(rows)

        _write_jsonl(sites_path, merged_sites)
        spot_path = write_spot_check_sample(
            merged_sites,
            run_dir / "spot_check_sample.md",
            max_samples=spot_check_max,
        )

    corpus_sites = [s for s in merged_sites if s.get("is_corpus_source")]
    dwarf_resolved = sum(1 for s in corpus_sites if s.get("source_file") and s.get("source_line"))
    resolve_rate = (dwarf_resolved / len(corpus_sites)) if corpus_sites else 1.0
    total_ok_pairs = sum(1 for rec in existing_classify.values() if rec.get("status") == "OK") + sum(
        1 for k in legacy_sites_by_key if k not in existing_classify
    )

    return {
        "scanned_ok_pairs": total_ok_pairs,
        "selected_ok_pairs": selected_ok_pairs,
        "total_sites": len(merged_sites),
        "corpus_sites": len(corpus_sites),
        "non_corpus_sites": len(merged_sites) - len(corpus_sites),
        "dwarf_resolved": dwarf_resolved,
        "dwarf_resolve_rate": round(resolve_rate, 4),
        "sites_jsonl": str(sites_path),
        "spot_check_sample": str(spot_path),
    }


def build_parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(prog="python -m benchmark.corpus_survey", description=__doc__)
    commands = main.add_subparsers(dest="command", required=True)

    commands.add_parser("preflight", help="Verify Gate G0 toolchain and Ghidra prerequisites")

    fetch_cmd = commands.add_parser("fetch", help="Shallow-clone corpus repositories and update manifest.lock.json")
    fetch_cmd.add_argument("--batch", choices=["1", "2", "all"], default="all")
    fetch_cmd.add_argument("--include-fallbacks", action="store_true")
    fetch_cmd.add_argument("--repos", help="Comma-separated subset of repo IDs to fetch")

    build_cmd = commands.add_parser("build", help="Cross-compile dual-ELF pairs and run validate_elf_pair()")
    build_cmd.add_argument("--batch", choices=["1", "2", "all"], default="all")
    build_cmd.add_argument("--include-fallbacks", action="store_true")
    build_cmd.add_argument("--repos", help="Comma-separated subset of repo IDs to build")
    build_cmd.add_argument("--matrix", choices=["pilot", "full"], default=None)
    build_cmd.add_argument("--configs", help="Comma-separated subset of cell_ids to build")
    build_cmd.add_argument("--run-id", help="Run identifier under benchmark/runs/corpus-survey-<run_id>")
    build_cmd.add_argument("--resume", action="store_true", help="Skip cells already built OK in build checkpoints")

    scan_cmd = commands.add_parser("scan", help="Run CorpusSurveyScan.java headlessly on stripped ELFs")
    scan_cmd.add_argument("--run-id", required=True, help="Existing run identifier under benchmark/runs/")
    scan_cmd.add_argument("--repos", help="Comma-separated repo_id or artifact_id filter")
    scan_cmd.add_argument("--configs", help="Comma-separated cell_id filter")
    scan_cmd.add_argument("--timeout", type=int, default=300, help="Per-ELF Ghidra timeout in seconds")
    scan_cmd.add_argument("--resume", action="store_true", help="Skip ELFs already scanned OK in scan_status.jsonl")

    classify_cmd = commands.add_parser("classify", help="Map sites with DWARF, classify (C1,C2,C3), run finite_set")
    classify_cmd.add_argument("--run-id", required=True, help="Existing run identifier under benchmark/runs/")
    classify_cmd.add_argument("--repos", help="Comma-separated repo_id or artifact_id filter")
    classify_cmd.add_argument("--configs", help="Comma-separated cell_id filter")
    classify_cmd.add_argument("--resume", action="store_true", help="Skip ELFs already classified OK")
    classify_cmd.add_argument("--spot-check-max", type=int, default=20, help="Max samples in spot_check_sample.md")

    batch_cmd = commands.add_parser("run-batch", help="Resumable build + scan + classify pipeline")
    batch_cmd.add_argument("--batch", choices=["1", "2", "all"], default="all")
    batch_cmd.add_argument("--include-fallbacks", action="store_true")
    batch_cmd.add_argument("--repos", help="Comma-separated subset of repo IDs")
    batch_cmd.add_argument("--matrix", choices=["pilot", "full"], default=None)
    batch_cmd.add_argument("--configs", help="Comma-separated subset of cell_ids")
    batch_cmd.add_argument("--run-id", help="Run identifier under benchmark/runs/corpus-survey-<run_id>")
    batch_cmd.add_argument("--timeout", type=int, default=300, help="Per-ELF Ghidra timeout in seconds")
    batch_cmd.add_argument("--resume", action="store_true", help="Resume existing build/scan/classify checkpoints")
    batch_cmd.add_argument("--spot-check-max", type=int, default=20)

    report_cmd = commands.add_parser("report", help="Aggregate survey metrics, Wilson CIs, and generate SURVEY_REPORT.md")
    report_cmd.add_argument("--run-id", required=True, help="Existing run identifier under benchmark/runs/")
    report_cmd.add_argument("--out-dir", help="Optional output directory (defaults to <run_dir>/report)")
    report_cmd.add_argument("--lock-file", help="Optional manifest.lock.json path (defaults to .local/corpus/manifest.lock.json)")
    report_cmd.add_argument("--spot-check-max", type=int, default=30, help="Max stratified samples in report/spot_check_sample.md")

    ablate_cmd = commands.add_parser(
        "ablate",
        aliases=["ablation"],
        help="Run 2-tier Direction A ablation (infra-only vs full) and DWARF audit",
    )
    ablate_cmd.add_argument(
        "--baseline-run",
        required=True,
        help="Baseline run directory path or run-id under benchmark/runs/",
    )
    ablate_cmd.add_argument("--out-dir", required=True, help="Output directory for ablation artifacts and report")
    ablate_cmd.add_argument("--workers", type=int, default=4, help="ThreadPoolExecutor worker count (default: 4)")
    ablate_cmd.add_argument("--timeout", type=int, default=300, help="Per-ELF Ghidra timeout in seconds")
    ablate_cmd.add_argument("--resume", action="store_true", help="Skip already-valid per-ELF tier JSON outputs")
    ablate_cmd.add_argument("--limit", type=int, default=None, help="Optional limit on OK artifacts for smoke testing")
    ablate_cmd.add_argument("--repos", help="Comma-separated repo_id or artifact_id filter")
    ablate_cmd.add_argument("--configs", help="Comma-separated cell_id filter")
    ablate_cmd.add_argument("--extension-zip", default=None, help="Optional path to built rv32i_hybrid_recovery zip")
    ablate_cmd.add_argument("--ghidra-home", default=None, help="Optional Ghidra installation directory")
    ablate_cmd.add_argument("--export-dir", default=None, help="Optional export directory for summary files")

    return main


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_config()
        if args.command == "preflight":
            report = run_preflight(config)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if report["ok"] else 1

        if args.command == "fetch":
            specs = _select_specs(args.batch, args.include_fallbacks, args.repos)
            corpus_root = ROOT / ".local/corpus"
            lock_path = corpus_root / "manifest.lock.json"
            lock_data = fetch_repos(specs, corpus_root, lock_path, config=config)
            print(json.dumps(lock_data, ensure_ascii=False, indent=2))
            return 0

        if args.command == "build":
            specs = _select_specs(args.batch, args.include_fallbacks, args.repos)
            run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            corpus_root = ROOT / ".local/corpus"
            run_dir = ROOT / "benchmark/runs" / f"corpus-survey-{run_id}"
            manifest, build_records = _run_build(
                config=config,
                run_dir=run_dir,
                corpus_root=corpus_root,
                run_id=run_id,
                specs=specs,
                matrix_arg=args.matrix,
                configs_arg=args.configs,
                resume=args.resume,
                partial_filter=bool(args.repos or args.configs),
            )
            build_failed = sum(1 for item in build_records if item.get("status") != "OK")
            print(
                json.dumps(
                    {
                        "run_id": run_id,
                        "run_dir": str(run_dir),
                        "summary": manifest["summary"],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0 if build_records and build_failed == 0 else 1

        if args.command == "scan":
            run_dir = ROOT / "benchmark/runs" / f"corpus-survey-{args.run_id}"
            repo_filter = _parse_csv_filter(args.repos)
            cell_filter = _parse_csv_filter(args.configs)
            records, failed_count = _run_scan(
                config=config,
                run_dir=run_dir,
                repo_filter=repo_filter,
                cell_filter=cell_filter,
                timeout=args.timeout,
                resume=args.resume,
            )
            print(
                json.dumps(
                    {
                        "run_id": args.run_id,
                        "run_dir": str(run_dir),
                        "summary": {
                            "total": len(records),
                            "ok": len(records) - failed_count,
                            "failed": failed_count,
                        },
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0 if records and failed_count == 0 else 1

        if args.command == "classify":
            run_dir = ROOT / "benchmark/runs" / f"corpus-survey-{args.run_id}"
            corpus_root = ROOT / ".local/corpus"
            repo_filter = _parse_csv_filter(args.repos)
            cell_filter = _parse_csv_filter(args.configs)
            summary = _run_classify(
                config=config,
                run_dir=run_dir,
                corpus_root=corpus_root,
                repo_filter=repo_filter,
                cell_filter=cell_filter,
                spot_check_max=args.spot_check_max,
                resume=args.resume,
            )
            print(json.dumps({"run_id": args.run_id, "run_dir": str(run_dir), **summary}, ensure_ascii=False, indent=2))
            return 0

        if args.command == "run-batch":
            specs = _select_specs(args.batch, args.include_fallbacks, args.repos)
            run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            corpus_root = ROOT / ".local/corpus"
            run_dir = ROOT / "benchmark/runs" / f"corpus-survey-{run_id}"

            manifest, build_records = _run_build(
                config=config,
                run_dir=run_dir,
                corpus_root=corpus_root,
                run_id=run_id,
                specs=specs,
                matrix_arg=args.matrix,
                configs_arg=args.configs,
                resume=args.resume,
                partial_filter=bool(args.repos or args.configs),
            )

            repo_filter = {s.id for s in specs}
            cell_filter = {
                c.cell_id
                for c in _select_cells(args.matrix or manifest["matrix"], args.configs)
            }
            scan_records, scan_failed = _run_scan(
                config=config,
                run_dir=run_dir,
                repo_filter=repo_filter,
                cell_filter=cell_filter,
                timeout=args.timeout,
                resume=args.resume,
            )
            classify_summary = _run_classify(
                config=config,
                run_dir=run_dir,
                corpus_root=corpus_root,
                repo_filter=repo_filter,
                cell_filter=cell_filter,
                spot_check_max=args.spot_check_max,
                resume=args.resume,
            )
            build_failed = sum(1 for item in build_records if item.get("status") != "OK")
            print(
                json.dumps(
                    {
                        "run_id": run_id,
                        "run_dir": str(run_dir),
                        "build_summary": manifest["summary"],
                        "scan_summary": {
                            "total": len(scan_records),
                            "ok": len(scan_records) - scan_failed,
                            "failed": scan_failed,
                        },
                        "classify_summary": classify_summary,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0 if build_records and build_failed == 0 and scan_failed == 0 else 1

        if args.command == "report":
            run_dir = ROOT / "benchmark/runs" / f"corpus-survey-{args.run_id}"
            out_dir = Path(args.out_dir) if args.out_dir else (run_dir / "report")
            lock_path = Path(args.lock_file) if args.lock_file else (ROOT / ".local/corpus/manifest.lock.json")
            summary = generate_report(
                run_dir,
                out_dir=out_dir,
                lock_path=lock_path,
                spot_check_max=args.spot_check_max,
            )
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0

        if args.command in {"ablate", "ablation"}:
            raw_base = Path(args.baseline_run)
            if raw_base.is_dir():
                baseline_dir = raw_base
            elif (ROOT / "benchmark/runs" / args.baseline_run).is_dir():
                baseline_dir = ROOT / "benchmark/runs" / args.baseline_run
            else:
                baseline_dir = ROOT / "benchmark/runs" / f"corpus-survey-{args.baseline_run}"

            summary = run_ablate_pipeline(
                config=config,
                baseline_run_dir=baseline_dir,
                out_dir=Path(args.out_dir),
                extension_zip=Path(args.extension_zip) if args.extension_zip else None,
                ghidra_home_override=args.ghidra_home,
                workers=args.workers,
                timeout=args.timeout,
                resume=args.resume,
                limit=args.limit,
                repo_filter=_parse_csv_filter(args.repos),
                cell_filter=_parse_csv_filter(args.configs),
                export_dir=Path(args.export_dir) if args.export_dir else None,
            )
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            has_failures = bool(summary["runner_health"]["failed_artifacts"])
            return 0 if summary["evaluated_artifacts"] > 0 and not has_failures else 1

        return 1
    except (BenchmarkError, FileNotFoundError, OSError, ValueError, KeyError, NotImplementedError) as exc:
        print(f"FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
