"""RV32I/RV32IC empirical corpus survey package."""

SCHEMA_VERSION = 1

from .aggregator import (
    BASELINE_CELL_ID,
    aggregate_run,
    generate_report,
    render_report,
    wilson_ci,
    write_stratified_spot_check_sample,
    write_tables_csv,
)
from .builder import (
    BuildArtifact,
    BuildRecipe,
    ElfPairCheck,
    build_cell,
    compile_object_argv,
    validate_elf_pair,
)
from .classifier import classify_site, extract_rodata_ranges, write_spot_check_sample
from .dwarf_mapper import is_corpus_source_location, map_sites_with_dwarf
from .fetcher import fetch_repos
from .ghidra_runner import ScanOutcome, build_scan_command, scan_elf
from .recipes import get_recipes
from .registry import (
    BuildCell,
    RepoSpec,
    default_build_matrix,
    default_repos,
    resolve_tool,
    run_preflight,
)

__all__ = [
    "BASELINE_CELL_ID",
    "SCHEMA_VERSION",
    "BuildArtifact",
    "BuildCell",
    "BuildRecipe",
    "ElfPairCheck",
    "RepoSpec",
    "ScanOutcome",
    "aggregate_run",
    "build_cell",
    "build_scan_command",
    "classify_site",
    "compile_object_argv",
    "default_build_matrix",
    "default_repos",
    "extract_rodata_ranges",
    "fetch_repos",
    "generate_report",
    "get_recipes",
    "is_corpus_source_location",
    "map_sites_with_dwarf",
    "render_report",
    "resolve_tool",
    "run_preflight",
    "scan_elf",
    "validate_elf_pair",
    "wilson_ci",
    "write_spot_check_sample",
    "write_stratified_spot_check_sample",
    "write_tables_csv",
]
