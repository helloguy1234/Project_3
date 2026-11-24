"""Unified CLI for RV32I/RV32IC empirical corpus survey."""
import argparse
from datetime import datetime, timezone
import json
import sys

from benchmark.core.config import load_config
from benchmark.core.models import BenchmarkError
from benchmark.core.paths import ROOT
from benchmark.core.storage import write_json

from .builder import BuildArtifact, build_cell
from .fetcher import fetch_repos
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
    build_cmd.add_argument("--matrix", choices=["pilot", "full"], default="pilot")
    build_cmd.add_argument("--configs", help="Comma-separated subset of cell_ids to build")
    build_cmd.add_argument("--run-id", help="Run identifier under benchmark/runs/corpus-survey-<run_id>")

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
            from . import SCHEMA_VERSION

            specs = _select_specs(args.batch, args.include_fallbacks, args.repos)
            cells = _select_cells(args.matrix, args.configs)
            run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            corpus_root = ROOT / ".local/corpus"
            run_dir = ROOT / "benchmark/runs" / f"corpus-survey-{run_id}"
            run_dir.mkdir(parents=True, exist_ok=True)

            artifacts: list[BuildArtifact] = []
            for spec in specs:
                recipes = get_recipes(spec.id, corpus_root)
                for recipe in recipes:
                    for cell in cells:
                        artifacts.append(build_cell(config, recipe, cell, corpus_root, run_dir))

            status_path = run_dir / "build_status.jsonl"
            status_lines = [json.dumps(item.to_dict(), ensure_ascii=False) for item in artifacts]
            status_path.write_text("\n".join(status_lines) + ("\n" if status_lines else ""), encoding="utf-8")

            ok_count = sum(1 for item in artifacts if item.status == "OK")
            failed_count = len(artifacts) - ok_count
            manifest = {
                "schema_version": SCHEMA_VERSION,
                "run_id": run_id,
                "matrix": args.matrix,
                "repos": [s.id for s in specs],
                "cells": [c.cell_id for c in cells],
                "summary": {
                    "total": len(artifacts),
                    "ok": ok_count,
                    "failed": failed_count,
                },
                "artifacts": [item.to_dict() for item in artifacts],
            }
            write_json(run_dir / "build_manifest.json", manifest)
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
            return 0 if artifacts and failed_count == 0 else 1

        return 1
    except (BenchmarkError, OSError, ValueError, KeyError, NotImplementedError) as exc:
        print(f"FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
