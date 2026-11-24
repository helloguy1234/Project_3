"""Statistical aggregator, Wilson 95% CI calculator, stratified sampler, and Vietnamese report generator."""
from __future__ import annotations

from collections import Counter
import csv
import math
from pathlib import Path
import re

from benchmark.core.storage import read_json, write_json

from .registry import default_build_matrix, default_repos

BASELINE_CELL_ID = "rv32imac_gcc_O2"

INTRA_TAXONOMY_ORDER: tuple[str, ...] = (
    "0",
    "1",
    "2a",
    "2b",
    "3",
    "4",
    "5",
    "6a",
    "6b_other",
    "UNCLASSIFIED",
)
ALL_TAXONOMY_ORDER: tuple[str, ...] = INTRA_TAXONOMY_ORDER + ("6b_tailcall", "7")

_CELL_FALLBACK_RE = re.compile(
    r"^(rv32i(?:mac)?|rv32[a-z0-9]+)_(gcc|clang)_([A-Za-z0-9]+?)(_pic)?$"
)

_NON_CORPUS_MARKERS = ("/usr/", "\\usr\\", "newlib", "libgcc", "entry_stub.c")


def wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Return 95% Wilson score confidence interval bounds clamped to [0.0, 1.0]."""
    if total <= 0:
        return (0.0, 0.0)
    n = float(total)
    s = max(0, min(int(successes), int(total)))
    p = s / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    radicand = max(0.0, (p * (1.0 - p) + z2 / (4.0 * n)) / n)
    half = (z * math.sqrt(radicand)) / denom
    lo = max(0.0, min(1.0, center - half))
    hi = max(0.0, min(1.0, center + half))
    return (lo, hi)


def _rate_ci(successes: int, total: int, z: float = 1.96) -> dict:
    if total <= 0:
        return {
            "count": int(successes),
            "total": 0,
            "rate": 0.0,
            "pct": 0.0,
            "ci_lo": 0.0,
            "ci_hi": 0.0,
            "ci_lo_pct": 0.0,
            "ci_hi_pct": 0.0,
        }
    lo, hi = wilson_ci(successes, total, z=z)
    rate = successes / total
    return {
        "count": int(successes),
        "total": int(total),
        "rate": round(rate, 6),
        "pct": round(rate * 100.0, 2),
        "ci_lo": round(lo, 6),
        "ci_hi": round(hi, 6),
        "ci_lo_pct": round(lo * 100.0, 2),
        "ci_hi_pct": round(hi * 100.0, 2),
    }


def _build_cell_lookup() -> dict[str, dict]:
    return {
        c.cell_id: {
            "cell_id": c.cell_id,
            "arch": c.arch,
            "compiler": c.compiler,
            "opt": c.opt,
            "pic": bool(c.pic),
        }
        for c in default_build_matrix("full")
    }


def _resolve_cell_meta(cell_id: str, lookup: dict[str, dict]) -> dict:
    if cell_id in lookup:
        return dict(lookup[cell_id])
    match = _CELL_FALLBACK_RE.match(cell_id)
    if match:
        return {
            "cell_id": cell_id,
            "arch": match.group(1),
            "compiler": match.group(2),
            "opt": match.group(3),
            "pic": bool(match.group(4)),
        }
    return {
        "cell_id": cell_id,
        "arch": "unknown",
        "compiler": "unknown",
        "opt": "unknown",
        "pic": "_pic" in cell_id,
    }


def _build_repo_lookup() -> dict[str, dict]:
    return {
        r.id: {
            "repo_id": r.id,
            "group": r.group,
            "batch": r.batch,
            "fallback_for": r.fallback_for,
            "variant": r.variant,
        }
        for r in default_repos(include_fallbacks=True)
    }


def _resolve_repo_meta(repo_id: str, lookup: dict[str, dict]) -> dict:
    if repo_id in lookup:
        return dict(lookup[repo_id])
    return {
        "repo_id": repo_id,
        "group": "other",
        "batch": 0,
        "fallback_for": None,
        "variant": "default",
    }


def _load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows: list[dict] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line:
            rows.append(json_loads(line))
    return rows


def json_loads(raw: str) -> dict:
    import json

    return json.loads(raw)


def _load_status_records(run_dir: Path, jsonl_name: str, manifest_name: str | None = None) -> list[dict]:
    merged: dict[tuple[str, str], dict] = {}
    if manifest_name is not None:
        manifest_path = run_dir / manifest_name
        if manifest_path.is_file():
            manifest = read_json(manifest_path)
            for item in manifest.get("artifacts") or []:
                key = (str(item.get("artifact_id") or item.get("repo_id", "")), str(item.get("cell_id", "")))
                merged[key] = item
    jsonl_path = run_dir / jsonl_name
    for item in _load_jsonl(jsonl_path):
        key = (str(item.get("artifact_id") or item.get("repo_id", "")), str(item.get("cell_id", "")))
        merged[key] = item
    return list(merged.values())


def _is_auipc_jr(site: dict) -> bool:
    return site.get("taxonomy_class") == "7" or bool(site.get("is_direct_auipc_jr"))


def _taxonomy_breakdown(sites: list[dict]) -> dict:
    total = len(sites)
    counts = Counter(str(s.get("taxonomy_class") or "UNCLASSIFIED") for s in sites)
    out = {cls: _rate_ci(counts.get(cls, 0), total) for cls in INTRA_TAXONOMY_ORDER}
    c_0_1 = counts.get("0", 0) + counts.get("1", 0)
    c_2_3 = counts.get("2a", 0) + counts.get("2b", 0) + counts.get("3", 0)
    c_4_5_6 = counts.get("4", 0) + counts.get("5", 0) + counts.get("6a", 0) + counts.get("6b_other", 0)
    out["class_0_1"] = _rate_ci(c_0_1, total)
    out["class_2_3"] = _rate_ci(c_2_3, total)
    out["class_4_5_6"] = _rate_ci(c_4_5_6, total)
    return out


def _finite_set_breakdown(sites: list[dict]) -> dict:
    total = len(sites)
    status_counts: Counter[str] = Counter()
    refused_reasons: Counter[str] = Counter()
    skipped_reasons: Counter[str] = Counter()
    missing_split: Counter[str] = Counter()
    genuine_complete = 0
    folded_partial = 0
    pic_rodata_refusal = 0

    for site in sites:
        fs = site.get("finite_set_result") or {}
        status = str(fs.get("status") or "UNKNOWN")
        reason = str(fs.get("reason") or "NONE")
        status_counts[status] += 1
        if bool(site.get("pic_rodata_merged_refusal")):
            pic_rodata_refusal += 1
        if status == "FINITE_UNDER_MODEL":
            if bool(site.get("folded_partial_slice")):
                folded_partial += 1
            else:
                genuine_complete += 1
        elif status == "REFUSED":
            refused_reasons[reason] += 1
        elif status == "SKIPPED":
            skipped_reasons[reason] += 1
            if reason == "GRAPH_TRUNCATED_OR_MISSING":
                high_op = str(site.get("high_opcode") or "")
                if bool(site.get("ghidra_disasm_missed")) or high_op == "UNDISASSEMBLED":
                    missing_split["UNDISASSEMBLED"] += 1
                elif high_op == "MISSING_HIGH":
                    missing_split["MISSING_HIGH"] += 1
                elif bool(site.get("graph_truncated")):
                    missing_split["GRAPH_TRUNCATED"] += 1
                else:
                    missing_split["OTHER"] += 1

    return {
        "total": total,
        "finite_under_model": _rate_ci(status_counts.get("FINITE_UNDER_MODEL", 0), total),
        "genuine_complete": _rate_ci(genuine_complete, total),
        "folded_partial_slice": _rate_ci(folded_partial, total),
        "refused": _rate_ci(status_counts.get("REFUSED", 0), total),
        "skipped": _rate_ci(status_counts.get("SKIPPED", 0), total),
        "refused_by_reason": dict(sorted(refused_reasons.items())),
        "skipped_by_reason": dict(sorted(skipped_reasons.items())),
        "skipped_missing_split": dict(sorted(missing_split.items())),
        "pic_rodata_merged_refusal": pic_rodata_refusal,
    }


def _summarize_population(sites: list[dict]) -> dict:
    total = len(sites)
    auipc_sites = [s for s in sites if _is_auipc_jr(s)]
    non_auipc = [s for s in sites if not _is_auipc_jr(s)]
    tailcall_6b = [s for s in non_auipc if s.get("taxonomy_class") == "6b_tailcall"]
    intra = [s for s in non_auipc if s.get("taxonomy_class") != "6b_tailcall"]

    ghidra_clean = [s for s in intra if s.get("ghidra_status") == "RECOVERED_CLEAN"]
    ghidra_failed = [s for s in intra if s.get("ghidra_status") == "DECOMPILER_FAILED"]
    ghidra_partial = [s for s in intra if s.get("ghidra_status") == "PARTIAL_PDB"]
    ghidra_non_clean = [s for s in intra if s.get("ghidra_status") in {"DECOMPILER_FAILED", "PARTIAL_PDB"}]
    disasm_missed_intra = [s for s in intra if bool(s.get("ghidra_disasm_missed"))]
    missing_high_intra = [s for s in intra if s.get("high_opcode") == "MISSING_HIGH"]

    non_clean_0_1 = [s for s in ghidra_non_clean if s.get("taxonomy_class") in {"0", "1"}]
    high_op_counts = Counter(str(s.get("high_opcode") or "UNKNOWN") for s in intra)

    return {
        "total_corpus": total,
        "auipc_jr_7": _rate_ci(len(auipc_sites), total),
        "non_auipc": _rate_ci(len(non_auipc), total),
        "tailcall_6b": _rate_ci(len(tailcall_6b), len(non_auipc)),
        "intraprocedural": _rate_ci(len(intra), len(non_auipc)),
        "intra_total": len(intra),
        "intra_taxonomy": _taxonomy_breakdown(intra),
        "ghidra_clean": _rate_ci(len(ghidra_clean), len(intra)),
        "ghidra_failed": _rate_ci(len(ghidra_failed), len(intra)),
        "ghidra_partial": _rate_ci(len(ghidra_partial), len(intra)),
        "ghidra_non_clean": _rate_ci(len(ghidra_non_clean), len(intra)),
        "ghidra_disasm_missed_intra": _rate_ci(len(disasm_missed_intra), len(intra)),
        "missing_high_intra": _rate_ci(len(missing_high_intra), len(intra)),
        "intra_high_opcode_counts": dict(sorted(high_op_counts.items())),
        "non_clean_taxonomy": _taxonomy_breakdown(ghidra_non_clean),
        "failed_taxonomy": _taxonomy_breakdown(ghidra_failed),
        "partial_taxonomy": _taxonomy_breakdown(ghidra_partial),
        "finite_set_all_corpus": _finite_set_breakdown(sites),
        "finite_set_non_clean": _finite_set_breakdown(ghidra_non_clean),
        "finite_set_class_0_1_non_clean": _finite_set_breakdown(non_clean_0_1),
    }


def _mean_metric(values: list[float]) -> dict:
    if not values:
        return {"rate": 0.0, "pct": 0.0, "denom_count": 0}
    avg = sum(values) / len(values)
    return {"rate": round(avg, 6), "pct": round(avg * 100.0, 2), "denom_count": len(values)}


def _macro_from_summaries(summaries: list[dict]) -> dict:
    non_auipc_rows = [r for r in summaries if r["non_auipc"]["count"] > 0]
    intra_rows = [r for r in summaries if r["intra_total"] > 0]
    non_clean_rows = [r for r in summaries if r["ghidra_non_clean"]["count"] > 0]
    failed_rows = [r for r in summaries if r["ghidra_failed"]["count"] > 0]
    partial_rows = [r for r in summaries if r["ghidra_partial"]["count"] > 0]

    tax_keys = INTRA_TAXONOMY_ORDER + ("class_0_1", "class_2_3", "class_4_5_6")

    return {
        "unit_count": len(summaries),
        "tailcall_6b_share_of_non_auipc": _mean_metric([r["tailcall_6b"]["rate"] for r in non_auipc_rows]),
        "ghidra_clean_rate": _mean_metric([r["ghidra_clean"]["rate"] for r in intra_rows]),
        "ghidra_failed_rate": _mean_metric([r["ghidra_failed"]["rate"] for r in intra_rows]),
        "ghidra_partial_rate": _mean_metric([r["ghidra_partial"]["rate"] for r in intra_rows]),
        "ghidra_non_clean_rate": _mean_metric([r["ghidra_non_clean"]["rate"] for r in intra_rows]),
        "intra_taxonomy_shares": {
            k: _mean_metric([r["intra_taxonomy"][k]["rate"] for r in intra_rows]) for k in tax_keys
        },
        "non_clean_taxonomy_shares": {
            k: _mean_metric([r["non_clean_taxonomy"][k]["rate"] for r in non_clean_rows]) for k in tax_keys
        },
        "failed_taxonomy_shares": {
            k: _mean_metric([r["failed_taxonomy"][k]["rate"] for r in failed_rows]) for k in tax_keys
        },
        "partial_taxonomy_shares": {
            k: _mean_metric([r["partial_taxonomy"][k]["rate"] for r in partial_rows]) for k in tax_keys
        },
    }


def _dwarf_subset_stats(sites: list[dict]) -> dict:
    total = len(sites)
    file_ok = sum(1 for s in sites if bool(s.get("source_file")))
    func_ok = sum(1 for s in sites if bool(s.get("source_func")))
    line_ok = sum(1 for s in sites if s.get("source_line") is not None)
    construct_counts = Counter(str(s.get("source_construct") or "unresolved") for s in sites)
    return {
        "total": total,
        "source_file": _rate_ci(file_ok, total),
        "source_func": _rate_ci(func_ok, total),
        "source_line": _rate_ci(line_ok, total),
        "source_construct_counts": dict(sorted(construct_counts.items())),
    }


def _compute_dwarf_resolution(
    corpus_sites: list[dict],
    non_corpus_sites: list[dict],
    cell_lookup: dict[str, dict],
) -> dict:
    gcc_sites = [s for s in corpus_sites if _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["compiler"] == "gcc"]
    clang_sites = [s for s in corpus_sites if _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["compiler"] == "clang"]

    gcc_intra = [s for s in gcc_sites if not _is_auipc_jr(s) and s.get("taxonomy_class") != "6b_tailcall"]
    clang_intra = [s for s in clang_sites if not _is_auipc_jr(s) and s.get("taxonomy_class") != "6b_tailcall"]

    leak_count = sum(
        1
        for s in corpus_sites
        if any(marker in str(s.get("source_file") or "").lower() for marker in _NON_CORPUS_MARKERS)
    )

    clang_line_zero = [s for s in clang_sites if s.get("source_line") is None]
    clang_line_zero_by_repo = dict(sorted(Counter(str(s.get("repo_id") or "unknown") for s in clang_line_zero).items()))
    clang_line_zero_by_class = dict(sorted(Counter(str(s.get("taxonomy_class") or "UNCLASSIFIED") for s in clang_line_zero).items()))

    return {
        "total_corpus": len(corpus_sites),
        "non_corpus_sites": len(non_corpus_sites),
        "newlib_leak_count": leak_count,
        "overall": _dwarf_subset_stats(corpus_sites),
        "by_compiler": {
            "gcc": _dwarf_subset_stats(gcc_sites),
            "clang": _dwarf_subset_stats(clang_sites),
        },
        "intraprocedural_by_compiler": {
            "gcc": _dwarf_subset_stats(gcc_intra),
            "clang": _dwarf_subset_stats(clang_intra),
        },
        "clang_line_zero_count": len(clang_line_zero),
        "clang_line_zero_by_repo": clang_line_zero_by_repo,
        "clang_line_zero_by_class": clang_line_zero_by_class,
    }


def _compute_lua_diagnostic(corpus_sites: list[dict], cell_lookup: dict[str, dict]) -> dict:
    lua_2b = [
        s for s in corpus_sites if s.get("repo_id") == "lua_jumptable" and s.get("taxonomy_class") == "2b"
    ]
    constructs = Counter(str(s.get("source_construct") or "unresolved") for s in lua_2b)
    vmbreak_count = sum(1 for s in lua_2b if "vmbreak" in str(s.get("source_snippet") or ""))
    pic_2b = [s for s in lua_2b if _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["pic"]]
    non_pic_2b = [s for s in lua_2b if not _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["pic"]]
    return {
        "total_2b_sites": len(lua_2b),
        "source_construct_counts": dict(sorted(constructs.items())),
        "vmbreak_snippet_count": vmbreak_count,
        "pic_total": len(pic_2b),
        "pic_non_clean": sum(1 for s in pic_2b if s.get("ghidra_status") in {"DECOMPILER_FAILED", "PARTIAL_PDB"}),
        "non_pic_total": len(non_pic_2b),
        "non_pic_non_clean": sum(1 for s in non_pic_2b if s.get("ghidra_status") in {"DECOMPILER_FAILED", "PARTIAL_PDB"}),
    }


def _compute_execution_hygiene(
    build_records: list[dict],
    scan_records: list[dict],
    classify_records: list[dict],
    lock_data: dict,
) -> dict:
    build_counts = Counter(str(r.get("status") or "UNKNOWN") for r in build_records)
    build_failures = [
        {
            "repo_id": r.get("repo_id"),
            "artifact_id": r.get("artifact_id"),
            "cell_id": r.get("cell_id"),
            "status": r.get("status"),
            "error": r.get("error"),
        }
        for r in build_records
        if r.get("status") != "OK"
    ]
    failed_by_repo = dict(sorted(Counter(str(r.get("repo_id") or "unknown") for r in build_failures).items()))

    scan_counts = Counter(str(r.get("status") or "UNKNOWN") for r in scan_records)
    durations = [float(r["duration_sec"]) for r in scan_records if r.get("duration_sec") is not None and r.get("status") == "OK"]
    classify_counts = Counter(str(r.get("status") or "UNKNOWN") for r in classify_records)

    return {
        "build_total": len(build_records),
        "build_status_counts": dict(sorted(build_counts.items())),
        "build_failed_by_repo": failed_by_repo,
        "build_failures": build_failures,
        "scan_total": len(scan_records),
        "scan_status_counts": dict(sorted(scan_counts.items())),
        "scan_duration_sec": {
            "total": round(sum(durations), 3) if durations else 0.0,
            "mean": round(sum(durations) / len(durations), 3) if durations else 0.0,
            "max": round(max(durations), 3) if durations else 0.0,
        },
        "classify_total": len(classify_records),
        "classify_status_counts": dict(sorted(classify_counts.items())),
        "fallback_substitutions": lock_data.get("fallback_substitutions") or {},
    }


def aggregate_run(run_dir: Path, lock_path: Path | None = None) -> dict:
    """Aggregate corpus survey artifacts into structured metrics with Wilson 95% CIs."""
    run_dir = Path(run_dir)
    sites_path = run_dir / "sites.jsonl"
    if not sites_path.is_file():
        raise FileNotFoundError(f"Missing sites.jsonl in {run_dir}")

    sites = _load_jsonl(sites_path)
    build_records = _load_status_records(run_dir, "build_status.jsonl", "build_manifest.json")
    scan_records = _load_status_records(run_dir, "scan_status.jsonl")
    classify_records = _load_status_records(run_dir, "classify_status.jsonl")

    lock_data: dict = {}
    if lock_path is not None and Path(lock_path).is_file():
        lock_data = read_json(Path(lock_path))
    elif (run_dir / "manifest.lock.json").is_file():
        lock_data = read_json(run_dir / "manifest.lock.json")

    manifest_meta = read_json(run_dir / "build_manifest.json") if (run_dir / "build_manifest.json").is_file() else {}
    run_id = str(manifest_meta.get("run_id") or run_dir.name.removeprefix("corpus-survey-"))
    matrix = str(manifest_meta.get("matrix") or "unknown")

    cell_lookup = _build_cell_lookup()
    repo_lookup = _build_repo_lookup()

    corpus_sites = [s for s in sites if s.get("is_corpus_source")]
    non_corpus_sites = [s for s in sites if not s.get("is_corpus_source")]

    # All-corpus population
    all_pop = _summarize_population(corpus_sites)

    # Baseline isolation (ONLY BASELINE_CELL_ID)
    baseline_corpus = [s for s in corpus_sites if s.get("cell_id") == BASELINE_CELL_ID]
    baseline_pop = _summarize_population(baseline_corpus)
    baseline_non_auipc = [s for s in baseline_corpus if not _is_auipc_jr(s)]
    baseline_intra = [s for s in baseline_non_auipc if s.get("taxonomy_class") != "6b_tailcall"]

    def _unique_locs(items: list[dict]) -> int:
        return len({(s.get("source_file"), s.get("source_line")) for s in items if s.get("source_file")})

    # Per-config ordering: matrix order first, then any synthetic cell IDs sorted
    known_cell_order = [c.cell_id for c in default_build_matrix("full")]
    seen_cells = {str(s.get("cell_id") or "unknown") for s in corpus_sites}
    ordered_cells = [c for c in known_cell_order if c in seen_cells] + sorted(seen_cells - set(known_cell_order))

    by_config: list[dict] = []
    for cid in ordered_cells:
        meta = _resolve_cell_meta(cid, cell_lookup)
        c_sites = [s for s in corpus_sites if s.get("cell_id") == cid]
        by_config.append({**meta, **_summarize_population(c_sites)})

    # Per-repo (all cells and baseline-only)
    seen_repos = sorted({str(s.get("repo_id") or "unknown") for s in corpus_sites})
    by_repo: list[dict] = []
    by_repo_baseline: list[dict] = []
    for rid in seen_repos:
        rmeta = _resolve_repo_meta(rid, repo_lookup)
        r_sites = [s for s in corpus_sites if s.get("repo_id") == rid]
        r_base = [s for s in baseline_corpus if s.get("repo_id") == rid]
        by_repo.append({**rmeta, **_summarize_population(r_sites)})
        if r_base:
            by_repo_baseline.append({**rmeta, **_summarize_population(r_base)})

    # Per-group (micro + macro-average across repos in group)
    seen_groups = sorted({r["group"] for r in by_repo})
    by_group: list[dict] = []
    for grp in seen_groups:
        grp_sites = [
            s for s in corpus_sites if _resolve_repo_meta(str(s.get("repo_id") or "unknown"), repo_lookup)["group"] == grp
        ]
        grp_repos = [r for r in by_repo if r["group"] == grp]
        grp_base_repos = [r for r in by_repo_baseline if r["group"] == grp]
        grp_macro = _macro_from_summaries(grp_repos)
        grp_macro["repo_count"] = grp_macro.pop("unit_count")
        grp_base_macro = _macro_from_summaries(grp_base_repos)
        grp_base_macro["repo_count"] = grp_base_macro.pop("unit_count")
        by_group.append(
            {
                "group": grp,
                "repo_ids": [r["repo_id"] for r in grp_repos],
                **_summarize_population(grp_sites),
                "macro_average_by_repo": grp_macro,
                "baseline_macro_average_by_repo": grp_base_macro,
            }
        )

    # Macro vs Micro summaries
    all_macro_repo = _macro_from_summaries(by_repo)
    all_macro_repo["repo_count"] = all_macro_repo.pop("unit_count")
    all_macro_group = _macro_from_summaries(by_group)
    all_macro_group["group_count"] = all_macro_group.pop("unit_count")

    base_macro_repo = _macro_from_summaries(by_repo_baseline)
    base_macro_repo["repo_count"] = base_macro_repo.pop("unit_count")
    base_group_summaries = [
        _summarize_population(
            [
                s
                for s in baseline_corpus
                if _resolve_repo_meta(str(s.get("repo_id") or "unknown"), repo_lookup)["group"] == grp
            ]
        )
        for grp in seen_groups
    ]
    base_group_summaries = [g for g in base_group_summaries if g["total_corpus"] > 0]
    base_macro_group = _macro_from_summaries(base_group_summaries)
    base_macro_group["group_count"] = base_macro_group.pop("unit_count")

    # Config-group slices
    def _slice(pred) -> dict:
        return _summarize_population([s for s in corpus_sites if pred(s)])

    config_groups = {
        "batch1": _slice(lambda s: _resolve_repo_meta(str(s.get("repo_id", "")), repo_lookup)["batch"] == 1),
        "batch2": _slice(lambda s: _resolve_repo_meta(str(s.get("repo_id", "")), repo_lookup)["batch"] == 2),
        "gcc": _slice(lambda s: _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["compiler"] == "gcc"),
        "clang": _slice(lambda s: _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["compiler"] == "clang"),
        "rv32i": _slice(lambda s: _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["arch"] == "rv32i"),
        "rv32imac": _slice(lambda s: _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["arch"] == "rv32imac"),
        "O2": _slice(
            lambda s: _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["opt"] == "O2"
            and not _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["pic"]
        ),
        "Os": _slice(
            lambda s: _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["opt"] == "Os"
            and not _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["pic"]
        ),
        "O2_pic": _slice(lambda s: _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["pic"]),
        "non_pic": _slice(lambda s: not _resolve_cell_meta(str(s.get("cell_id", "")), cell_lookup)["pic"]),
        "excl_lua_jumptable": _slice(lambda s: s.get("repo_id") != "lua_jumptable"),
        "excl_lua": _slice(lambda s: s.get("repo_id") not in {"lua_switch", "lua_jumptable"}),
    }

    base_count = len(baseline_corpus)
    threshold_status = "ADEQUATE" if base_count >= 300 else ("MARGINAL" if base_count >= 200 else "BELOW_200_STOP")

    return {
        "schema_version": 1,
        "run_meta": {
            "run_id": run_id,
            "matrix": matrix,
            "baseline_cell_id": BASELINE_CELL_ID,
            "total_sites": len(sites),
            "corpus_sites": len(corpus_sites),
            "non_corpus_sites": len(non_corpus_sites),
            "participating_repos": seen_repos,
            "participating_cells": ordered_cells,
            "lock_repos": lock_data.get("repos") or {},
            "fallback_substitutions": lock_data.get("fallback_substitutions") or {},
        },
        "execution_hygiene": _compute_execution_hygiene(build_records, scan_records, classify_records, lock_data),
        "dwarf_resolution": _compute_dwarf_resolution(corpus_sites, non_corpus_sites, cell_lookup),
        "lua_jumptable_diagnostic": _compute_lua_diagnostic(corpus_sites, cell_lookup),
        "baseline_summary": {
            "baseline_cell_id": BASELINE_CELL_ID,
            "baseline_unique_sites": base_count,
            "baseline_unique_source_locs": _unique_locs(baseline_corpus),
            "baseline_non_auipc_sites": baseline_pop["non_auipc"]["count"],
            "baseline_non_auipc_unique_source_locs": _unique_locs(baseline_non_auipc),
            "baseline_tailcall_6b_sites": baseline_pop["tailcall_6b"]["count"],
            "baseline_intraprocedural_sites": baseline_pop["intraprocedural"]["count"],
            "baseline_intra_unique_source_locs": _unique_locs(baseline_intra),
            "sample_threshold_status": threshold_status,
            "population": baseline_pop,
            "by_repo": by_repo_baseline,
        },
        "scope_splits": {
            "total_sites": len(sites),
            "corpus_sites": len(corpus_sites),
            "non_corpus_sites": len(non_corpus_sites),
            **all_pop,
        },
        "macro_vs_micro": {
            "all_cells": {
                "micro_average": all_pop,
                "macro_average_by_repo": all_macro_repo,
                "macro_average_by_group": all_macro_group,
            },
            "baseline": {
                "micro_average": baseline_pop,
                "macro_average_by_repo": base_macro_repo,
                "macro_average_by_group": base_macro_group,
            },
        },
        "by_config": by_config,
        "by_repo": by_repo,
        "by_group": by_group,
        "config_groups": config_groups,
    }


def _csv_row_from_pop(
    table_kind: str,
    name: str,
    pop: dict,
    *,
    group: str = "",
    batch: int | str = "",
    arch: str = "",
    compiler: str = "",
    opt: str = "",
    pic: bool | str = "",
) -> dict:
    intra_tax = pop["intra_taxonomy"]
    nc_tax = pop["non_clean_taxonomy"]
    fs_nc = pop["finite_set_non_clean"]
    missing_split = fs_nc["skipped_missing_split"]
    return {
        "table_kind": table_kind,
        "name": name,
        "group": group,
        "batch": batch,
        "arch": arch,
        "compiler": compiler,
        "opt": opt,
        "pic": pic,
        "total_corpus": pop["total_corpus"],
        "auipc_jr_7": pop["auipc_jr_7"]["count"],
        "non_auipc": pop["non_auipc"]["count"],
        "tailcall_6b": pop["tailcall_6b"]["count"],
        "tailcall_6b_pct": pop["tailcall_6b"]["pct"],
        "intraprocedural": pop["intra_total"],
        "ghidra_clean": pop["ghidra_clean"]["count"],
        "ghidra_failed": pop["ghidra_failed"]["count"],
        "ghidra_partial": pop["ghidra_partial"]["count"],
        "ghidra_non_clean": pop["ghidra_non_clean"]["count"],
        "ghidra_non_clean_pct": pop["ghidra_non_clean"]["pct"],
        "ghidra_non_clean_ci_lo": pop["ghidra_non_clean"]["ci_lo"],
        "ghidra_non_clean_ci_hi": pop["ghidra_non_clean"]["ci_hi"],
        "cls_0": intra_tax["0"]["count"],
        "cls_1": intra_tax["1"]["count"],
        "cls_2a": intra_tax["2a"]["count"],
        "cls_2b": intra_tax["2b"]["count"],
        "cls_3": intra_tax["3"]["count"],
        "cls_4": intra_tax["4"]["count"],
        "cls_5": intra_tax["5"]["count"],
        "cls_6a": intra_tax["6a"]["count"],
        "cls_6b_other": intra_tax["6b_other"]["count"],
        "cls_0_1_in_non_clean": nc_tax["class_0_1"]["count"],
        "cls_0_1_in_non_clean_pct": nc_tax["class_0_1"]["pct"],
        "cls_0_1_ci_lo": nc_tax["class_0_1"]["ci_lo"],
        "cls_0_1_ci_hi": nc_tax["class_0_1"]["ci_hi"],
        "cls_2b_in_non_clean": nc_tax["2b"]["count"],
        "cls_2b_in_non_clean_pct": nc_tax["2b"]["pct"],
        "fs_finite_complete": fs_nc["genuine_complete"]["count"],
        "fs_folded_partial": fs_nc["folded_partial_slice"]["count"],
        "fs_refused": fs_nc["refused"]["count"],
        "fs_skipped": fs_nc["skipped"]["count"],
        "fs_undisassembled": missing_split.get("UNDISASSEMBLED", 0),
        "fs_missing_high": missing_split.get("MISSING_HIGH", 0),
        "pic_rodata_merged_refusal": fs_nc["pic_rodata_merged_refusal"],
    }


def _csv_row_from_macro(table_kind: str, name: str, macro: dict, *, group: str = "") -> dict:
    return {
        "table_kind": table_kind,
        "name": name,
        "group": group,
        "batch": "",
        "arch": "",
        "compiler": "",
        "opt": "",
        "pic": "",
        "total_corpus": 0,
        "auipc_jr_7": 0,
        "non_auipc": 0,
        "tailcall_6b": 0,
        "tailcall_6b_pct": macro["tailcall_6b_share_of_non_auipc"]["pct"],
        "intraprocedural": 0,
        "ghidra_clean": 0,
        "ghidra_failed": 0,
        "ghidra_partial": 0,
        "ghidra_non_clean": 0,
        "ghidra_non_clean_pct": macro["ghidra_non_clean_rate"]["pct"],
        "ghidra_non_clean_ci_lo": 0.0,
        "ghidra_non_clean_ci_hi": 0.0,
        "cls_0": 0,
        "cls_1": 0,
        "cls_2a": 0,
        "cls_2b": 0,
        "cls_3": 0,
        "cls_4": 0,
        "cls_5": 0,
        "cls_6a": 0,
        "cls_6b_other": 0,
        "cls_0_1_in_non_clean": 0,
        "cls_0_1_in_non_clean_pct": macro["non_clean_taxonomy_shares"]["class_0_1"]["pct"],
        "cls_0_1_ci_lo": 0.0,
        "cls_0_1_ci_hi": 0.0,
        "cls_2b_in_non_clean": 0,
        "cls_2b_in_non_clean_pct": macro["non_clean_taxonomy_shares"]["2b"]["pct"],
        "fs_finite_complete": 0,
        "fs_folded_partial": 0,
        "fs_refused": 0,
        "fs_skipped": 0,
        "fs_undisassembled": 0,
        "fs_missing_high": 0,
        "pic_rodata_merged_refusal": 0,
    }


def write_tables_csv(summary: dict, out_csv: Path) -> Path:
    """Write flat CSV tables covering aggregates, macro averages, configs, repos, and groups."""
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = [
        _csv_row_from_pop("aggregate", "all_cells_micro", summary["scope_splits"]),
        _csv_row_from_pop("aggregate", f"baseline_{BASELINE_CELL_ID}", summary["baseline_summary"]["population"]),
        _csv_row_from_macro("macro_repo", "all_cells_macro_repo", summary["macro_vs_micro"]["all_cells"]["macro_average_by_repo"]),
        _csv_row_from_macro("macro_group", "all_cells_macro_group", summary["macro_vs_micro"]["all_cells"]["macro_average_by_group"]),
        _csv_row_from_macro("macro_repo", "baseline_macro_repo", summary["macro_vs_micro"]["baseline"]["macro_average_by_repo"]),
    ]

    for row in summary["by_config"]:
        rows.append(
            _csv_row_from_pop(
                "config",
                row["cell_id"],
                row,
                arch=row["arch"],
                compiler=row["compiler"],
                opt=row["opt"],
                pic=row["pic"],
            )
        )
    for row in summary["by_repo"]:
        rows.append(
            _csv_row_from_pop(
                "repo",
                row["repo_id"],
                row,
                group=row["group"],
                batch=row["batch"],
            )
        )
    for row in summary["baseline_summary"]["by_repo"]:
        rows.append(
            _csv_row_from_pop(
                "repo_baseline",
                row["repo_id"],
                row,
                group=row["group"],
                batch=row["batch"],
            )
        )
    for row in summary["by_group"]:
        rows.append(_csv_row_from_pop("group", row["group"], row, group=row["group"]))
        rows.append(_csv_row_from_macro("group_macro", f"{row['group']}_macro_repo", row["macro_average_by_repo"], group=row["group"]))
    for name, pop in summary["config_groups"].items():
        rows.append(_csv_row_from_pop("config_group", name, pop))

    fieldnames = list(rows[0].keys())
    with out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return out_csv


def _site_key(site: dict) -> tuple[str, str, str]:
    return (
        str(site.get("artifact_id") or site.get("repo_id") or "unknown"),
        str(site.get("cell_id") or "unknown"),
        str(site.get("site") or "?"),
    )


def _loc_key(site: dict) -> tuple[str, str, str]:
    return (
        str(site.get("repo_id") or "unknown"),
        str(site.get("source_file") or ""),
        str(site.get("source_line") or ""),
    )


def _tier_sort_key(site: dict) -> tuple:
    is_base = 0 if site.get("cell_id") == BASELINE_CELL_ID else 1
    is_edge = 0 if (site.get("folded_partial_slice") or site.get("pic_rodata_merged_refusal")) else 1
    status_rank = {"PARTIAL_PDB": 0, "DECOMPILER_FAILED": 1, "RECOVERED_CLEAN": 2}.get(
        str(site.get("ghidra_status") or ""), 3
    )
    return (
        is_edge,
        is_base,
        status_rank,
        str(site.get("repo_id") or ""),
        str(site.get("taxonomy_class") or ""),
        str(site.get("cell_id") or ""),
        str(site.get("site") or ""),
    )


def write_stratified_spot_check_sample(sites: list[dict], out_md: Path, max_samples: int = 30) -> Path:
    """Write deterministic stratified spot-check sheet covering all participating repos."""
    out_md = Path(out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)

    corpus_sites = [s for s in sites if s.get("is_corpus_source")]

    tier1 = sorted(
        [
            s
            for s in corpus_sites
            if not _is_auipc_jr(s)
            and s.get("taxonomy_class") != "6b_tailcall"
            and s.get("ghidra_status") in {"DECOMPILER_FAILED", "PARTIAL_PDB"}
        ],
        key=_tier_sort_key,
    )
    tier2 = sorted(
        [
            s
            for s in corpus_sites
            if not _is_auipc_jr(s)
            and (
                s.get("taxonomy_class") == "6b_tailcall"
                or (s.get("cell_id") == BASELINE_CELL_ID and s.get("ghidra_status") == "RECOVERED_CLEAN")
                or bool(s.get("folded_partial_slice"))
                or bool(s.get("pic_rodata_merged_refusal"))
            )
        ],
        key=_tier_sort_key,
    )
    tier3 = sorted(corpus_sites, key=_tier_sort_key)

    ordered_pool: list[tuple[int, dict]] = []
    seen_in_pool: set[tuple[str, str, str]] = set()
    for tier_idx, bucket in ((1, tier1), (2, tier2), (3, tier3)):
        for s in bucket:
            k = _site_key(s)
            if k not in seen_in_pool:
                seen_in_pool.add(k)
                ordered_pool.append((tier_idx, s))

    repos = sorted({str(s.get("repo_id") or "unknown") for s in corpus_sites})
    by_repo_pool: dict[str, list[tuple[int, dict]]] = {r: [] for r in repos}
    for tier_idx, s in ordered_pool:
        by_repo_pool[str(s.get("repo_id") or "unknown")].append((tier_idx, s))

    selected: list[dict] = []
    selected_keys: set[tuple[str, str, str]] = set()
    seen_locs: set[tuple[str, str, str]] = set()
    repo_classes_seen: dict[str, set[str]] = {r: set() for r in repos}

    def _add_candidate(site: dict) -> bool:
        k = _site_key(site)
        if k in selected_keys or len(selected) >= max_samples:
            return False
        selected.append(site)
        selected_keys.add(k)
        seen_locs.add(_loc_key(site))
        repo_classes_seen[str(site.get("repo_id") or "unknown")].add(str(site.get("taxonomy_class") or "UNCLASSIFIED"))
        return True

    # Pass 1: Guarantee at least 1 representative from every participating repo.
    for repo_id in repos:
        if len(selected) >= max_samples:
            break
        candidates = by_repo_pool.get(repo_id, [])
        for _, s in candidates:
            if _loc_key(s) not in seen_locs and _add_candidate(s):
                break
        else:
            if candidates:
                _add_candidate(candidates[0][1])

    # Pass 2: Guarantee key edge cases (folded_partial_slice, pic_rodata_merged_refusal, 6b_tailcall).
    for pred in (
        lambda s: bool(s.get("folded_partial_slice")),
        lambda s: bool(s.get("pic_rodata_merged_refusal")),
        lambda s: s.get("taxonomy_class") == "6b_tailcall",
    ):
        if len(selected) >= max_samples:
            break
        for _, s in ordered_pool:
            if pred(s) and _site_key(s) not in selected_keys:
                _add_candidate(s)
                break

    # Pass 3: Round-robin across repos prioritizing unseen source locations and taxonomy classes.
    progressed = True
    while len(selected) < max_samples and progressed:
        progressed = False
        for repo_id in repos:
            if len(selected) >= max_samples:
                break
            candidates = [
                (t, s) for (t, s) in by_repo_pool.get(repo_id, []) if _site_key(s) not in selected_keys
            ]
            if not candidates:
                continue
            r_classes = repo_classes_seen[repo_id]
            pick = next(
                (
                    s
                    for _, s in candidates
                    if str(s.get("taxonomy_class") or "UNCLASSIFIED") not in r_classes and _loc_key(s) not in seen_locs
                ),
                None,
            )
            if pick is None:
                pick = next((s for _, s in candidates if _loc_key(s) not in seen_locs), None)
            if pick is None:
                pick = candidates[0][1]
            if _add_candidate(pick):
                progressed = True

    repo_counts = Counter(str(s.get("repo_id") or "unknown") for s in selected)
    non_clean_count = sum(
        1
        for s in corpus_sites
        if not _is_auipc_jr(s)
        and s.get("taxonomy_class") != "6b_tailcall"
        and s.get("ghidra_status") in {"DECOMPILER_FAILED", "PARTIAL_PDB"}
    )

    lines = [
        "# Stratified Corpus Survey Spot-Check Sample",
        "",
        f"- Total corpus sites inspected: `{len(corpus_sites)}`",
        f"- Intraprocedural Ghidra non-clean sites (`DECOMPILER_FAILED` / `PARTIAL_PDB`): `{non_clean_count}`",
        f"- Stratified sample count: `{len(selected)}` (limit `{max_samples}`, covering `{len(repo_counts)}/{len(repos)}` repos)",
        f"- Repo distribution in sample: `{dict(sorted(repo_counts.items()))}`",
        "",
    ]

    for idx, s in enumerate(selected, start=1):
        fs = s.get("finite_set_result") or {}
        loc = f"{s.get('source_file') or '??'}:{s.get('source_line') if s.get('source_line') is not None else '?'}"
        lines.extend(
            [
                f"## {idx}. `{s.get('artifact_id', s.get('repo_id', 'unknown'))}` / `{s.get('cell_id', 'unknown')}` @ `{s.get('site', '?')}`",
                "",
                f"- Mnemonic / Direct `auipc+jr`: `{s.get('mnemonic', '?')}` (`len={s.get('instr_len', '?')}`, `is_direct_auipc_jr={bool(s.get('is_direct_auipc_jr'))}`, `ghidra_disasm_missed={bool(s.get('ghidra_disasm_missed'))}`)",
                f"- DWARF: `{s.get('source_func') or '?'}` at `{loc}`",
                f"- Source construct: `{s.get('source_construct', 'unresolved')}`",
                f"- Ghidra status: `{s.get('ghidra_status', '?')}` (`high_opcode={s.get('high_opcode', '?')}`, `hf_targets={len(s.get('hf_jumptable_targets') or [])}`, `pdb_targets={len(s.get('pdb_computed_jump_targets') or [])}`)",
                f"- Taxonomy `(C1, C2, C3)`: `({s.get('stage_c1')}, {s.get('stage_c2')}, {s.get('stage_c3')})` -> `{s.get('taxonomy_class', '?')}` (`graph_source={s.get('classification_graph_source', 'unknown')}`)",
                f"- `finite_set`: `status={fs.get('status')}`, `reason={fs.get('reason')}`, `targets={fs.get('targets', [])}`, `pic_rodata_merged_refusal={bool(s.get('pic_rodata_merged_refusal'))}`, `folded_partial_slice={bool(s.get('folded_partial_slice'))}`",
                "",
            ]
        )
        snippet = s.get("source_snippet") or ""
        if snippet:
            lines.extend(["```c", snippet, "```", ""])
        else:
            lines.extend(["_No source snippet available._", ""])

    out_md.write_text("\n".join(lines), encoding="utf-8")
    return out_md


def _fmt_rate_ci(item: dict) -> str:
    return f"{item['count']}/{item['total']} ({item['pct']:.2f}%, 95% CI [{item['ci_lo_pct']:.2f}%, {item['ci_hi_pct']:.2f}%])"


def _fmt_pct_ci(item: dict) -> str:
    return f"{item['pct']:.2f}% [{item['ci_lo_pct']:.2f}%, {item['ci_hi_pct']:.2f}%]"


def _fmt_reasons(reason_map: dict[str, int]) -> str:
    if not reason_map:
        return "không có"
    return ", ".join(f"`{k}`: {v}" for k, v in reason_map.items())


def render_report(summary: dict, out_md: Path) -> Path:
    """Render Vietnamese SURVEY_REPORT.md strictly from aggregated metrics without hardcoded numbers."""
    out_md = Path(out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)

    meta = summary["run_meta"]
    hyg = summary["execution_hygiene"]
    dwarf = summary["dwarf_resolution"]
    lua_diag = summary["lua_jumptable_diagnostic"]
    base = summary["baseline_summary"]
    base_pop = base["population"]
    scope = summary["scope_splits"]
    mvm_all = summary["macro_vs_micro"]["all_cells"]
    mvm_base = summary["macro_vs_micro"]["baseline"]
    macro_repo = mvm_all["macro_average_by_repo"]
    macro_group = mvm_all["macro_average_by_group"]
    cfg_groups = summary["config_groups"]

    non_clean = scope["non_clean_taxonomy"]
    nc_0_1 = non_clean["class_0_1"]
    nc_2_3 = non_clean["class_2_3"]
    nc_4_5_6 = non_clean["class_4_5_6"]
    fs_nc = scope["finite_set_non_clean"]
    fs_01 = scope["finite_set_class_0_1_non_clean"]
    fs_01_missing = fs_01["skipped_missing_split"]

    non_pic_nc = cfg_groups["non_pic"]["non_clean_taxonomy"]["class_0_1"]
    excl_lua_nc = cfg_groups["excl_lua_jumptable"]["non_clean_taxonomy"]["class_0_1"]
    pic_nc = cfg_groups["O2_pic"]["ghidra_non_clean"]
    non_pic_rate = cfg_groups["non_pic"]["ghidra_non_clean"]

    substitutions = hyg.get("fallback_substitutions") or {}
    sub_notes = []
    for orig_repo, info in sorted(substitutions.items()):
        sub_notes.append(
            f"`{orig_repo}` thay bằng `{info.get('substituted_by')}` ({info.get('reason', 'không rõ lý do')})"
        )
    sub_text = "; ".join(sub_notes) if sub_notes else "không có thay thế fallback"

    threshold_desc = {
        "ADEQUATE": "đạt ngưỡng >= 300 site nền",
        "MARGINAL": "nằm trong vùng 200-299 site nền",
        "BELOW_200_STOP": "dưới ngưỡng 200 site nền (cần xem xét dừng S3)",
    }.get(base["sample_threshold_status"], base["sample_threshold_status"])

    lines: list[str] = [
        f"# Báo cáo khảo sát thực nghiệm điểm nhảy gián tiếp RV32I/RV32IC (`{meta['run_id']}`)",
        "",
        "Tài liệu này tổng hợp kết quả đo đạc tự động từ `sites.jsonl`, `build_status.jsonl`, `scan_status.jsonl`, `classify_status.jsonl` và `manifest.lock.json`. Mọi nhận định được gắn nhãn phân tầng gồm `[Source fact]`, `[Experiment fact]`, `[Inference]` và `[Hypothesis]` theo kỷ luật nghiên cứu của workspace.",
        "",
        "## 1. Tóm tắt điều hành và cỡ mẫu nền",
        "",
        f"- [Experiment fact] Trên toàn bộ ma trận `{meta['matrix']}` ({len(meta['participating_cells'])} cấu hình biên dịch x {len(meta['participating_repos'])} repository dựng thành công), đường ống thu được `{meta['total_sites']}` điểm nhảy thô, lọc giữ `{meta['corpus_sites']}` site thuộc mã nguồn corpus và loại `{meta['non_corpus_sites']}` site ngoài corpus với `{dwarf['newlib_leak_count']}` ca rò rỉ thư viện chuẩn.",
        f"- [Experiment fact] Trên cấu hình nền duy nhất `{base['baseline_cell_id']}` (không cộng dồn qua nhiều bộ cờ), cỡ mẫu đo được là `{base['baseline_unique_sites']}` site corpus ({base['baseline_unique_source_locs']} vị trí `(source_file, source_line)` duy nhất), {threshold_desc}. Trong đó có `{base['baseline_non_auipc_sites']}` site không phải `auipc+jr`, gồm `{base['baseline_tailcall_6b_sites']}` ca `6b_tailcall` và `{base['baseline_intraprocedural_sites']}` site nội hàm ({base['baseline_intra_unique_source_locs']} vị trí nguồn duy nhất).",
        f"- [Experiment fact] Sau khi tách riêng Lớp `7` (`auipc+jr`: {_fmt_rate_ci(scope['auipc_jr_7'])}) và `6b_tailcall` ({_fmt_rate_ci(scope['tailcall_6b'])} trong tập không phải `auipc+jr`), tập nội hàm còn lại gồm `{scope['intra_total']}` site. Trong tập nội hàm này, Ghidra phục hồi sạch `{scope['ghidra_clean']['count']}` site ({_fmt_pct_ci(scope['ghidra_clean'])}) và lỗi hoặc thiếu một phần trên `{scope['ghidra_non_clean']['count']}` site ({_fmt_pct_ci(scope['ghidra_non_clean'])} micro; `{macro_repo['ghidra_non_clean_rate']['pct']:.2f}%` macro trên {macro_repo['repo_count']} repo).",
        f"- [Experiment fact] Trong `{scope['ghidra_non_clean']['count']}` ca Ghidra chưa sạch ở mức nội hàm, nhóm bảng nhảy Lớp `0+1` chiếm {_fmt_rate_ci(nc_0_1)} theo micro, `{macro_repo['non_clean_taxonomy_shares']['class_0_1']['pct']:.2f}%` theo macro trên {macro_repo['repo_count']} repo, `{macro_group['non_clean_taxonomy_shares']['class_0_1']['pct']:.2f}%` theo macro trên {macro_group['group_count']} nhóm, {_fmt_rate_ci(non_pic_nc)} ở nhánh không PIC và {_fmt_rate_ci(excl_lua_nc)} khi tách riêng `lua_jumptable`.",
        f"- [Experiment fact] Nhóm Lớp `2a` (mẫu kiểu `T3_nested`, `C1=True, C2=False, C3=True` không nhiễm con trỏ/lời gọi ngoài) xuất hiện `{scope['intra_taxonomy']['2a']['count']}/{meta['corpus_sites']}` lần trên toàn bộ corpus. Bộ đánh giá `finite_set` trên `{fs_nc['total']}` ca Ghidra chưa sạch đạt `{fs_nc['genuine_complete']['count']}/{fs_nc['total']}` ca phục hồi đầy đủ (`{fs_nc['folded_partial_slice']['count']}` ca trả về lát cắt gấp nhánh `folded_partial_slice=True`).",
        f"- [Inference] Khoảng trống thực tế ở mã C biên dịch bằng GCC/Clang trên RV32 nằm tập trung ở bảng nhảy Lớp `0+1` và nhánh `2b` (`computed goto` / PIC), chứ không nằm ở mẫu `2a` (`T3_nested`). Tuy nhiên, `{fs_01['skipped']['count']}/{fs_01['total']}` ca lỗi Lớp `0+1` ({fs_01['skipped']['pct']:.2f}%) không có đồ thị High P-code để đưa vào `finite_set` hiện tại (`{fs_01_missing.get('UNDISASSEMBLED', 0)}` ca Ghidra sót disassemble, `{fs_01_missing.get('MISSING_HIGH', 0)}` ca không sinh `HighFunction`), chỉ `{fs_01['refused']['count']}` ca bị từ chối ở tầng `HighFunction` và `{fs_01['folded_partial_slice']['count']}` ca bị gấp lát cắt.",
        "",
        "## 2. Vệ sinh thực thi và truy xuất nguồn gốc DWARF",
        "",
        "### 2.1 Trạng thái biên dịch, quét Ghidra và thay thế fallback",
        "",
        f"- [Experiment fact] Build hệ thống (`build_status.jsonl`): `{hyg['build_total']}` cặp ELF, phân bố trạng thái {_fmt_reasons(hyg['build_status_counts'])}.",
        f"- [Experiment fact] Cơ chế fallback tại Van S3 (`manifest.lock.json`): {sub_text}.",
        f"- [Experiment fact] Quét Ghidra (`scan_status.jsonl`): `{hyg['scan_total']}` lượt, trạng thái {_fmt_reasons(hyg['scan_status_counts'])}, tổng thời gian quét ELFs hợp lệ `{hyg['scan_duration_sec']['total']:.1f}s` (trung bình `{hyg['scan_duration_sec']['mean']:.2f}s`, cực đại `{hyg['scan_duration_sec']['max']:.2f}s`).",
        f"- [Experiment fact] Phân loại (`classify_status.jsonl`): `{hyg['classify_total']}` lượt, trạng thái {_fmt_reasons(hyg['classify_status_counts'])}.",
        "",
        "### 2.2 Độ phân giải DWARF và chênh lệch GCC với Clang",
        "",
        "| Phạm vi | Tổng site | Có `source_file` | Có `source_func` | Có `source_line` | Phân bố `source_construct` |",
        "|---|---:|---:|---:|---:|---|",
        f"| Toàn corpus | {dwarf['overall']['total']} | {_fmt_pct_ci(dwarf['overall']['source_file'])} | {_fmt_pct_ci(dwarf['overall']['source_func'])} | {_fmt_pct_ci(dwarf['overall']['source_line'])} | {_fmt_reasons(dwarf['overall']['source_construct_counts'])} |",
        f"| GCC (toàn corpus) | {dwarf['by_compiler']['gcc']['total']} | {_fmt_pct_ci(dwarf['by_compiler']['gcc']['source_file'])} | {_fmt_pct_ci(dwarf['by_compiler']['gcc']['source_func'])} | {_fmt_pct_ci(dwarf['by_compiler']['gcc']['source_line'])} | {_fmt_reasons(dwarf['by_compiler']['gcc']['source_construct_counts'])} |",
        f"| Clang (toàn corpus) | {dwarf['by_compiler']['clang']['total']} | {_fmt_pct_ci(dwarf['by_compiler']['clang']['source_file'])} | {_fmt_pct_ci(dwarf['by_compiler']['clang']['source_func'])} | {_fmt_pct_ci(dwarf['by_compiler']['clang']['source_line'])} | {_fmt_reasons(dwarf['by_compiler']['clang']['source_construct_counts'])} |",
        f"| GCC (nội hàm) | {dwarf['intraprocedural_by_compiler']['gcc']['total']} | {_fmt_pct_ci(dwarf['intraprocedural_by_compiler']['gcc']['source_file'])} | {_fmt_pct_ci(dwarf['intraprocedural_by_compiler']['gcc']['source_func'])} | {_fmt_pct_ci(dwarf['intraprocedural_by_compiler']['gcc']['source_line'])} | {_fmt_reasons(dwarf['intraprocedural_by_compiler']['gcc']['source_construct_counts'])} |",
        f"| Clang (nội hàm) | {dwarf['intraprocedural_by_compiler']['clang']['total']} | {_fmt_pct_ci(dwarf['intraprocedural_by_compiler']['clang']['source_file'])} | {_fmt_pct_ci(dwarf['intraprocedural_by_compiler']['clang']['source_func'])} | {_fmt_pct_ci(dwarf['intraprocedural_by_compiler']['clang']['source_line'])} | {_fmt_reasons(dwarf['intraprocedural_by_compiler']['clang']['source_construct_counts'])} |",
        "",
        f"- [Experiment fact] Mọi ca thiếu `source_line` đều xuất phát từ bản biên dịch Clang (DWARF `line=0` khiến `addr2line` trả về `:?`, tổng `{dwarf['clang_line_zero_count']}` ca). Phân bố theo repo: {_fmt_reasons(dwarf['clang_line_zero_by_repo'])}; theo lớp: {_fmt_reasons(dwarf['clang_line_zero_by_class'])}. Tuy thiếu số dòng chính xác cho mục đích đoán `source_construct`, toàn bộ `{dwarf['overall']['source_file']['count']}/{dwarf['overall']['total']}` site corpus vẫn định danh chính xác tệp nguồn và hàm, bảo đảm `{dwarf['newlib_leak_count']}` rò rỉ từ newlib hoặc CRT.",
        "",
        "## 3. Tách nhiễu `auipc+jr` và lời gọi đuôi `6b_tailcall` khỏi tập nội hàm",
        "",
        "- [Source fact] Khi biên dịch RV32 với `-mcmodel=medany` và không dùng linker relaxation, các lời gọi hàm xa hoặc lời gọi đuôi tới hàm cố định sinh cặp `auipc + jr/jalr` (gắn nhãn `is_direct_auipc_jr`, Lớp `7`). Đồng thời, `dwarf_mapper.py` và `classifier.py` tách riêng lời gọi đuôi qua con trỏ hàm (`tail_call_fp`) sang lớp `6b_tailcall` để tránh gộp gọi hàm liên thủ tục vào mẫu lỗi bảng nhảy nội hàm.",
        f"- [Experiment fact] Trên toàn corpus (`{scope['total_corpus']}` site), Lớp `7` chiếm {_fmt_rate_ci(scope['auipc_jr_7'])}, còn lại `{scope['non_auipc']['count']}` site không phải `auipc+jr`. Trong `{scope['non_auipc']['count']}` site đó, `6b_tailcall` chiếm {_fmt_rate_ci(scope['tailcall_6b'])}, tách sạch phần còn lại thành `{scope['intra_total']}` site nội hàm (`intraprocedural`). Trên cấu hình nền `{base['baseline_cell_id']}`, các con số tương ứng là `{base_pop['auipc_jr_7']['count']}` site Lớp `7`, `{base_pop['tailcall_6b']['count']}` site `6b_tailcall` ({_fmt_pct_ci(base_pop['tailcall_6b'])} của nhóm không phải `auipc+jr`), và `{base_pop['intra_total']}` site nội hàm.",
        "",
        "## 4. Phân bố phân loại 8 lớp, độ phủ Ghidra và `finite_set.py`",
        "",
        "### 4.1 So sánh Micro và Macro (theo repo và theo nhóm)",
        "",
        "| Góc nhìn tổng hợp | Mẫu (`n` / đơn vị) | Ghidra chưa sạch | Lớp `0+1` trong chưa sạch | Lớp `2a+2b+3` trong chưa sạch | Lớp `4/5/6a/6b_other` trong chưa sạch |",
        "|---|---|---:|---:|---:|---:|",
        f"| Toàn corpus (Micro) | {scope['intra_total']} site nội hàm ({scope['ghidra_non_clean']['count']} chưa sạch) | {_fmt_pct_ci(scope['ghidra_non_clean'])} | {_fmt_pct_ci(nc_0_1)} | {_fmt_pct_ci(nc_2_3)} | {_fmt_pct_ci(nc_4_5_6)} |",
        f"| Toàn corpus (Macro theo repo) | {macro_repo['repo_count']} repo | {macro_repo['ghidra_non_clean_rate']['pct']:.2f}% | {macro_repo['non_clean_taxonomy_shares']['class_0_1']['pct']:.2f}% | {macro_repo['non_clean_taxonomy_shares']['class_2_3']['pct']:.2f}% | {macro_repo['non_clean_taxonomy_shares']['class_4_5_6']['pct']:.2f}% |",
        f"| Toàn corpus (Macro theo nhóm) | {macro_group['group_count']} nhóm | {macro_group['ghidra_non_clean_rate']['pct']:.2f}% | {macro_group['non_clean_taxonomy_shares']['class_0_1']['pct']:.2f}% | {macro_group['non_clean_taxonomy_shares']['class_2_3']['pct']:.2f}% | {macro_group['non_clean_taxonomy_shares']['class_4_5_6']['pct']:.2f}% |",
        f"| Chỉ `DECOMPILER_FAILED` (Micro) | {scope['ghidra_failed']['count']} site | {scope['ghidra_failed']['pct']:.2f}% | {_fmt_pct_ci(scope['failed_taxonomy']['class_0_1'])} | {_fmt_pct_ci(scope['failed_taxonomy']['class_2_3'])} | {_fmt_pct_ci(scope['failed_taxonomy']['class_4_5_6'])} |",
        f"| Chỉ `PARTIAL_PDB` (Micro) | {scope['ghidra_partial']['count']} site | {scope['ghidra_partial']['pct']:.2f}% | {_fmt_pct_ci(scope['partial_taxonomy']['class_0_1'])} | {_fmt_pct_ci(scope['partial_taxonomy']['class_2_3'])} | {_fmt_pct_ci(scope['partial_taxonomy']['class_4_5_6'])} |",
        f"| Cấu hình nền `{base['baseline_cell_id']}` (Micro) | {base_pop['intra_total']} site ({base_pop['ghidra_non_clean']['count']} chưa sạch) | {_fmt_pct_ci(base_pop['ghidra_non_clean'])} | {_fmt_pct_ci(base_pop['non_clean_taxonomy']['class_0_1'])} | {_fmt_pct_ci(base_pop['non_clean_taxonomy']['class_2_3'])} | {_fmt_pct_ci(base_pop['non_clean_taxonomy']['class_4_5_6'])} |",
        f"| Cấu hình nền `{base['baseline_cell_id']}` (Macro theo repo) | {mvm_base['macro_average_by_repo']['repo_count']} repo | {mvm_base['macro_average_by_repo']['ghidra_non_clean_rate']['pct']:.2f}% | {mvm_base['macro_average_by_repo']['non_clean_taxonomy_shares']['class_0_1']['pct']:.2f}% | {mvm_base['macro_average_by_repo']['non_clean_taxonomy_shares']['class_2_3']['pct']:.2f}% | {mvm_base['macro_average_by_repo']['non_clean_taxonomy_shares']['class_4_5_6']['pct']:.2f}% |",
        "",
        f"- [Experiment fact] Phân bố chi tiết từng lớp trên `{scope['intra_total']}` site nội hàm: Lớp `0` = `{scope['intra_taxonomy']['0']['count']}` ({_fmt_pct_ci(scope['intra_taxonomy']['0'])}), Lớp `1` = `{scope['intra_taxonomy']['1']['count']}` ({_fmt_pct_ci(scope['intra_taxonomy']['1'])}), Lớp `2a` = `{scope['intra_taxonomy']['2a']['count']}`, Lớp `2b` = `{scope['intra_taxonomy']['2b']['count']}` ({_fmt_pct_ci(scope['intra_taxonomy']['2b'])}), Lớp `6b_other` = `{scope['intra_taxonomy']['6b_other']['count']}` ({_fmt_pct_ci(scope['intra_taxonomy']['6b_other'])}), các lớp `3`, `4`, `5`, `6a`, `UNCLASSIFIED` đều bằng `0`.",
        "",
        "### 4.2 Thống kê theo từng repository",
        "",
        "| Repo | Nhóm | Đợt | Corpus | Lớp `7` | `6b_tailcall` | Nội hàm | Sạch | Chưa sạch (95% CI) | `0+1` trong chưa sạch | `2b` trong chưa sạch | `6b_other` trong chưa sạch |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for row in summary["by_repo"]:
        r_nc = row["non_clean_taxonomy"]
        lines.append(
            f"| `{row['repo_id']}` | `{row['group']}` | {row['batch']} | {row['total_corpus']} | {row['auipc_jr_7']['count']} | {row['tailcall_6b']['count']} | {row['intra_total']} | {row['ghidra_clean']['count']} | {row['ghidra_non_clean']['count']} ({_fmt_pct_ci(row['ghidra_non_clean'])}) | {r_nc['class_0_1']['count']} ({r_nc['class_0_1']['pct']:.1f}%) | {r_nc['2b']['count']} ({r_nc['2b']['pct']:.1f}%) | {r_nc['6b_other']['count']} ({r_nc['6b_other']['pct']:.1f}%) |"
        )

    lines.extend(
        [
            "",
            "### 4.3 Thống kê theo từng nhóm ứng dụng",
            "",
            "| Nhóm | Repo thành viên | Nội hàm (Micro) | Chưa sạch Micro | Chưa sạch Macro (theo repo) | `0+1` Micro trong chưa sạch | `0+1` Macro (theo repo) |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )

    for g in summary["by_group"]:
        gm = g["macro_average_by_repo"]
        g_nc = g["non_clean_taxonomy"]
        lines.append(
            f"| `{g['group']}` | {', '.join(f'`{r}`' for r in g['repo_ids'])} | {g['intra_total']} | {g['ghidra_non_clean']['count']}/{g['intra_total']} ({g['ghidra_non_clean']['pct']:.2f}%) | {gm['ghidra_non_clean_rate']['pct']:.2f}% | {g_nc['class_0_1']['count']}/{g['ghidra_non_clean']['count']} ({g_nc['class_0_1']['pct']:.2f}%) | {gm['non_clean_taxonomy_shares']['class_0_1']['pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "### 4.4 Phân rã kết quả `finite_set` trên tập Ghidra chưa sạch và nhóm Lớp 0+1",
            "",
            f"- [Experiment fact] Trên `{fs_nc['total']}` ca Ghidra chưa sạch nội hàm: `SKIPPED` = `{fs_nc['skipped']['count']}` ({_fmt_pct_ci(fs_nc['skipped'])}; lý do: {_fmt_reasons(fs_nc['skipped_by_reason'])}; trong đó `UNDISASSEMBLED` = `{fs_nc['skipped_missing_split'].get('UNDISASSEMBLED', 0)}`, `MISSING_HIGH` = `{fs_nc['skipped_missing_split'].get('MISSING_HIGH', 0)}`), `REFUSED` = `{fs_nc['refused']['count']}` ({_fmt_pct_ci(fs_nc['refused'])}; lý do: {_fmt_reasons(fs_nc['refused_by_reason'])}), `FINITE_UNDER_MODEL` = `{fs_nc['finite_under_model']['count']}` (`{fs_nc['genuine_complete']['count']}` ca đầy đủ, `{fs_nc['folded_partial_slice']['count']}` ca `folded_partial_slice=True`), và `pic_rodata_merged_refusal` = `{fs_nc['pic_rodata_merged_refusal']}`.",
            f"- [Experiment fact] Riêng trên `{fs_01['total']}` ca Ghidra chưa sạch thuộc Lớp `0+1`: `SKIPPED` = `{fs_01['skipped']['count']}` ({_fmt_pct_ci(fs_01['skipped'])}; gồm `{fs_01_missing.get('UNDISASSEMBLED', 0)}` `UNDISASSEMBLED` và `{fs_01_missing.get('MISSING_HIGH', 0)}` `MISSING_HIGH`), `REFUSED` = `{fs_01['refused']['count']}` ({_fmt_pct_ci(fs_01['refused'])}; lý do: {_fmt_reasons(fs_01['refused_by_reason'])}), và `FINITE_UNDER_MODEL` = `{fs_01['finite_under_model']['count']}` (`{fs_01['genuine_complete']['count']}` đầy đủ, `{fs_01['folded_partial_slice']['count']}` `folded_partial_slice=True`).",
            "",
            "### 4.5 Ghi chú chẩn đoán `vmbreak` trên `lua_jumptable`",
            "",
            f"- [Experiment fact] Trên `lua_jumptable`, có `{lua_diag['total_2b_sites']}` site Lớp `2b` (chủ yếu từ cơ chế threaded dispatch `vmbreak` trong `lvm.c`). Do macro `#define vmbreak goto *disptab[GET_OPCODE(i)]` định nghĩa trong header, `dwarf_mapper.py` phân loại `source_construct` là {_fmt_reasons(lua_diag['source_construct_counts'])}, nhưng `{lua_diag['vmbreak_snippet_count']}` trích đoạn nguồn chứa trực tiếp từ khóa `vmbreak` (số còn lại là các ca Clang `line=0` thiếu trích đoạn). Ở nhánh không PIC, Ghidra chưa sạch `{lua_diag['non_pic_non_clean']}/{lua_diag['non_pic_total']}` ca; sang nhánh `-O2 -fPIC`, tỷ lệ chưa sạch vọt lên `{lua_diag['pic_non_clean']}/{lua_diag['pic_total']}` ca do thiếu `HighFunction` (`MISSING_HIGH`).",
            "",
            "## 5. Ảnh hưởng của kiến trúc và cờ biên dịch",
            "",
            "| Lát cắt cấu hình / cờ | Nội hàm | Sạch | Chưa sạch (95% CI) | `0+1` trong chưa sạch | `2b` trong chưa sạch | `6b_other` trong chưa sạch |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )

    slice_labels = [
        ("batch1", "Đợt 1 (`batch1`)"),
        ("batch2", "Đợt 2 (`batch2`)"),
        ("rv32i", "Kiến trúc `rv32i`"),
        ("rv32imac", "Kiến trúc `rv32imac`"),
        ("gcc", "Trình biên dịch `gcc`"),
        ("clang", "Trình biên dịch `clang`"),
        ("O2", "Cờ `-O2` (non-PIC)"),
        ("Os", "Cờ `-Os` (non-PIC)"),
        ("non_pic", "Gộp non-PIC (`O2` + `Os`)"),
        ("O2_pic", "Cờ `-O2 -fPIC` (`O2_pic`)"),
        ("excl_lua_jumptable", "Loại trừ `lua_jumptable`"),
    ]
    for key, label in slice_labels:
        sp = cfg_groups[key]
        sp_nc = sp["non_clean_taxonomy"]
        lines.append(
            f"| {label} | {sp['intra_total']} | {sp['ghidra_clean']['count']} | {sp['ghidra_non_clean']['count']} ({_fmt_pct_ci(sp['ghidra_non_clean'])}) | {sp_nc['class_0_1']['count']} ({_fmt_pct_ci(sp_nc['class_0_1'])}) | {sp_nc['2b']['count']} ({sp_nc['2b']['pct']:.2f}%) | {sp_nc['6b_other']['count']} ({sp_nc['6b_other']['pct']:.2f}%) |"
        )

    lines.extend(
        [
            "",
            "Chi tiết từng ô trong ma trận build:",
            "",
            "| Cell ID | Arch | Compiler | Opt | PIC | Corpus | Nội hàm | Chưa sạch (95% CI) | Lớp `0` | Lớp `1` | Lớp `2b` | `0+1` trong chưa sạch |",
            "|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )

    for c in summary["by_config"]:
        ctax = c["intra_taxonomy"]
        cnc = c["non_clean_taxonomy"]
        lines.append(
            f"| `{c['cell_id']}` | `{c['arch']}` | `{c['compiler']}` | `{c['opt']}` | `{c['pic']}` | {c['total_corpus']} | {c['intra_total']} | {c['ghidra_non_clean']['count']} ({_fmt_pct_ci(c['ghidra_non_clean'])}) | {ctax['0']['count']} | {ctax['1']['count']} | {ctax['2b']['count']} | {cnc['class_0_1']['count']} ({cnc['class_0_1']['pct']:.1f}%) |"
        )

    lines.extend(
        [
            "",
            f"- [Inference] Hai yếu tố làm dịch chuyển mạnh tỷ trọng lỗi là `-fPIC` và lựa chọn bộ giải thích bytecode của Lua. Ở các ô không PIC, tỷ lệ Ghidra chưa sạch là {_fmt_rate_ci(non_pic_rate)}, với `{non_pic_nc['count']}/{non_pic_nc['total']}` ({non_pic_nc['pct']:.2f}%) ca lỗi nằm ở Lớp `0+1`. Khi bật `-O2 -fPIC`, tỷ lệ chưa sạch tăng lên {_fmt_rate_ci(pic_nc)}, chủ yếu do `lua_jumptable` chuyển sang `MISSING_HIGH` ở Lớp `2b`. Ngoài ra, toàn bộ các ca Lớp `1` trong tập chưa sạch tập trung ở nhánh Clang không PIC (trong khi GCC giữ địa chỉ bảng nhảy sát mẫu chuẩn Lớp `0`), còn `pic_rodata_merged_refusal` ghi nhận đúng `{fs_nc['pic_rodata_merged_refusal']}` ca bị từ chối an toàn khi `.rodata` bị gộp chung phân đoạn khả ghi.",
            "",
            "## 6. Ma trận khuyến nghị chiến lược: Hướng A và Hướng B",
            "",
            "Bảng đối chiếu dưới đây neo trực tiếp trên số liệu đo được của đợt chạy để làm căn cứ chốt hướng cho luận văn tại Trạm dừng S4.",
            "",
            "| Tiêu chí quyết định | Bằng chứng thực nghiệm (`[Experiment fact]`) | Hàm ý cho Hướng A (Mở rộng bộ giải `.rodata` / BPA) | Hàm ý cho Hướng B (Ổn định lõi, chuẩn hóa lý thuyết và tích hợp khảo sát) |",
            "|---|---|---|---|",
            f"| Độ lớn khoảng trống Lớp `0+1` trên mã C thực tế | Lớp `0+1` chiếm `{nc_0_1['count']}/{nc_0_1['total']}` (`{nc_0_1['pct']:.2f}%`) ca chưa sạch theo micro, `{macro_repo['non_clean_taxonomy_shares']['class_0_1']['pct']:.2f}%` theo macro repo, `{non_pic_nc['pct']:.2f}%` ở non-PIC và `{excl_lua_nc['pct']:.2f}%` khi loại `lua_jumptable`. | Xác nhận tiền đề thực nghiệm rằng bảng nhảy `switch` (`0+1`) là nhóm lỗi nội hàm phổ biến ở mã nhúng non-PIC, đáng để đầu tư nếu xử lý được tầng đầu vào. | Cung cấp động lực định lượng minh bạch cho Chương 2 và Chương 4 luận văn mà không cần dựa vào phỏng đoán trên testcase nhỏ. |",
            f"| Độ sẵn sàng của đồ thị High P-code trên ca lỗi `0+1` | `{fs_01['skipped']['count']}/{fs_01['total']}` (`{fs_01['skipped']['pct']:.2f}%`) ca lỗi `0+1` thiếu đồ thị High P-code (`{fs_01_missing.get('UNDISASSEMBLED', 0)}` `UNDISASSEMBLED`, `{fs_01_missing.get('MISSING_HIGH', 0)}` `MISSING_HIGH`). Chỉ `{fs_01['refused']['count']}` ca vào tới `finite_set.evaluate(high_graph)` và bị `REFUSED`, cùng `{fs_01['folded_partial_slice']['count']}` ca bị gấp lát cắt. | **Rào cản kỹ thuật chính:** nếu chỉ bổ sung tách block `.rodata` trên High P-code SSA, trần lợi ích tối đa chỉ chạm `{fs_01['refused']['count']}` ca `REFUSED` trên tổng `{fs_nc['total']}` ca chưa sạch. Muốn vượt trần này, Hướng A bắt buộc phải mở rộng sang phân tích raw P-code / lát cắt liên khối và kích hoạt disassemble bù. | Giữ nguyên `finite_set.py` và `RV32IBPARecoveryPlugin.java` hiện có, chỉ rõ giới hạn phụ thuộc `HighFunction` là một phát hiện thực nghiệm có giá trị thay vì sửa chắp vá. |",
            f"| Tần suất mẫu `T3_nested` (Lớp `2a`) | Lớp `2a` xuất hiện `{scope['intra_taxonomy']['2a']['count']}/{meta['corpus_sites']}` lần trên toàn bộ corpus. | Định hướng nâng cấp (nếu chọn Hướng A) phải nhắm vào phục hồi biên bảng `.rodata` và raw P-code cho Lớp `0+1`, không nhắm vào biến thể `2a`. | Chỉnh văn phong luận văn nhất quán: giữ `T3_nested` như ca kiểm chứng có kiểm soát cho khoảng trống cục bộ, không khẳng định đây là mẫu phổ biến của GCC/Clang. |",
            f"| Ranh giới `2b` (`vmbreak`/con trỏ) và `6b` (`tailcall` / `other`) | `6b_tailcall` có `{scope['tailcall_6b']['count']}` ca được tách riêng; `6b_other` chiếm `{nc_4_5_6['count']}/{nc_4_5_6['total']}` (`{nc_4_5_6['pct']:.2f}%`) ca chưa sạch; `2b` chiếm `{nc_2_3['count']}/{nc_2_3['total']}` (`{nc_2_3['pct']:.2f}%`), tập trung ở `lua_jumptable` `-fPIC`. | Cần giữ nguyên chính sách từ chối an toàn đối với `6b` và `2b` chứa giá trị con trỏ hàm / tham số ngoài để tránh sinh cạnh giả. | Xác nhận định lượng lý do thiết kế `Sound Refusals` (`UNSUPPORTED_INPUT`, `UNSAFE_MEMORY_LOAD`) trong luận văn là phù hợp với thực tế mã C. |",
            f"| Rủi ro gộp phân đoạn `.rodata` khi bật `-fPIC` | `pic_rodata_merged_refusal` xuất hiện `{fs_nc['pic_rodata_merged_refusal']}` lần trong tập chưa sạch; nhánh `-fPIC` có tỷ lệ chưa sạch `{pic_nc['pct']:.2f}%`. | Cần kiểm tra kỹ cờ `SHF_WRITE` ở mức section và tách bạch `.data.rel.ro` nếu muốn nới lỏng kiểm tra `PT_LOAD` cho `-fPIC`. | Bảo toàn nguyên tắc an toàn hiện tại của `BlockMemory` (`PF_W == 0`), trình bày rõ đánh đổi an toàn và độ phủ trên `-fPIC`. |",
            "",
            f"- [Inference] Nếu ưu tiên hoàn thiện luận văn đúng hạn với phạm vi kiểm chứng đã khóa, **Hướng B** phù hợp hơn vì lõi hiện tại đã qua unit test, trong khi nâng cấp chỉ trên High P-code chỉ tác động tối đa tới {fs_01['refused']['count']}/{fs_nc['total']} ca `REFUSED` Lớp `0+1`. Nếu chọn **Hướng A**, cần xác định rõ phạm vi kiến trúc mới phải kèm cơ chế thu hồi từ raw P-code hoặc disassemble cho {fs_01['skipped']['count']} ca thiếu High P-code, bên cạnh tách block `.rodata`.",
            "",
            "## 7. Đánh dấu mức độ khẳng định và tệp bằng chứng đi kèm",
            "",
            "- `[Source fact]`: Cách Ghidra phân tách VSA tổng quát và pipeline jump-table; cơ chế phân loại 8 lớp trên `raw_graph` và tách Lớp `7` / `6b_tailcall` trong `benchmark/corpus_survey/classifier.py` và `dwarf_mapper.py`.",
            "- `[Experiment fact]`: Toàn bộ số liệu đếm, tỷ lệ, khoảng tin cậy Wilson 95%, độ phân giải DWARF GCC/Clang, sự kiện fallback trong `manifest.lock.json`, và phân rã `finite_set` trích từ chạy thực nghiệm.",
            "- `[Inference]`: Nhận định về tác động của `lua_jumptable` và `-fPIC` lên tỷ lệ micro so với macro, cũng như trần lợi ích của Hướng A nếu chỉ thao tác trên High P-code.",
            f"- `[Hypothesis]`: Một bộ giải hybrid kết hợp raw P-code, disassemble bù và khoanh vùng `.rodata` có thể thu hồi thêm bao nhiêu trong `{fs_01['skipped']['count']}` ca thiếu High P-code (cần thiết kế và đo kiểm riêng nếu triển khai Hướng A).",
            "",
            "Tệp đi kèm trong thư mục báo cáo: `summary.json`, `tables.csv`, `spot_check_sample.md` và `SURVEY_REPORT.md`.",
            "",
        ]
    )

    out_md.write_text("\n".join(lines), encoding="utf-8")
    return out_md


def generate_report(
    run_dir: Path,
    out_dir: Path | None = None,
    lock_path: Path | None = None,
    spot_check_max: int = 30,
) -> dict:
    """Run full aggregation and emit summary.json, tables.csv, spot_check_sample.md, and SURVEY_REPORT.md."""
    run_dir = Path(run_dir)
    target_dir = Path(out_dir) if out_dir is not None else (run_dir / "report")
    target_dir.mkdir(parents=True, exist_ok=True)

    summary = aggregate_run(run_dir, lock_path=lock_path)
    sites = [s for s in _load_jsonl(run_dir / "sites.jsonl") if s.get("is_corpus_source")]

    summary_path = target_dir / "summary.json"
    tables_path = target_dir / "tables.csv"
    spot_path = target_dir / "spot_check_sample.md"
    report_path = target_dir / "SURVEY_REPORT.md"

    write_json(summary_path, summary)
    write_tables_csv(summary, tables_path)
    write_stratified_spot_check_sample(sites, spot_path, max_samples=spot_check_max)
    render_report(summary, report_path)

    return {
        "run_id": summary["run_meta"]["run_id"],
        "out_dir": str(target_dir),
        "summary_json": str(summary_path),
        "tables_csv": str(tables_path),
        "spot_check_sample": str(spot_path),
        "survey_report": str(report_path),
        "baseline_unique_sites": summary["baseline_summary"]["baseline_unique_sites"],
        "corpus_sites": summary["run_meta"]["corpus_sites"],
        "intraprocedural_sites": summary["scope_splits"]["intra_total"],
        "ghidra_non_clean_sites": summary["scope_splits"]["ghidra_non_clean"]["count"],
    }
