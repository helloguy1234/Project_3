"""Unified CLI for RV32I/RV32IC empirical corpus survey."""
import argparse
import json
import sys

from benchmark.core.config import load_config
from benchmark.core.models import BenchmarkError
from benchmark.core.paths import ROOT

from .fetcher import fetch_repos
from .registry import default_repos, run_preflight


def build_parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(prog="python -m benchmark.corpus_survey", description=__doc__)
    commands = main.add_subparsers(dest="command", required=True)

    commands.add_parser("preflight", help="Verify Gate G0 toolchain and Ghidra prerequisites")

    fetch_cmd = commands.add_parser("fetch", help="Shallow-clone corpus repositories and update manifest.lock.json")
    fetch_cmd.add_argument("--batch", choices=["1", "2", "all"], default="all")
    fetch_cmd.add_argument("--include-fallbacks", action="store_true")
    fetch_cmd.add_argument("--repos", help="Comma-separated subset of repo IDs to fetch")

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
            batch_arg = None if args.batch == "all" else int(args.batch)
            specs = default_repos(batch=batch_arg, include_fallbacks=args.include_fallbacks)
            if args.repos is not None:
                wanted = [item.strip() for item in args.repos.split(",") if item.strip()]
                if not wanted:
                    raise ValueError("--repos must specify at least one repo id")
                wanted_set = set(wanted)
                specs = [s for s in specs if s.id in wanted_set]
                unknown = wanted_set - {s.id for s in specs}
                if unknown:
                    raise ValueError(f"Unknown or out-of-scope repo id(s): {sorted(unknown)}")
            corpus_root = ROOT / ".local/corpus"
            lock_path = corpus_root / "manifest.lock.json"
            lock_data = fetch_repos(specs, corpus_root, lock_path, config=config)
            print(json.dumps(lock_data, ensure_ascii=False, indent=2))
            return 0

        return 1
    except (BenchmarkError, OSError, ValueError, KeyError) as exc:
        print(f"FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
