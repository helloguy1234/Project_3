"""Unit tests for 2-tier Direction A ablation evaluation and DWARF oracle."""
from __future__ import annotations

import getpass
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmark.tests.test_benchmark_contract import scratch


def _make_fake_extension_zip(zip_path: Path) -> Path:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("rv32i_hybrid_recovery/extension.properties", "name=rv32i_hybrid_recovery\nversion=12.1.4\n")
        zf.writestr("rv32i_hybrid_recovery/Module.manifest", "")
        zf.writestr("rv32i_hybrid_recovery/lib/rv32i_hybrid_recovery.jar", b"PK\x03\x04fake")
        zf.writestr(
            "rv32i_hybrid_recovery/ghidra_scripts/RV32IBPARecoveryPlugin.java",
            "// fake plugin script\n",
        )
    return zip_path


class AblationCommandAndWorkspaceTests(unittest.TestCase):
    def test_build_ablation_command_and_extension_extraction(self):
        from benchmark.corpus_survey.ablation_eval import (
            build_ablation_command,
            prepare_worker_workspace,
            resolve_extension_zip,
        )

        with scratch() as tmp:
            dist_dir = tmp / "project" / "dist"
            old_zip = _make_fake_extension_zip(
                dist_dir / "ghidra_12.1.4_PUBLIC_20261130_rv32i_hybrid_recovery.zip"
            )
            new_zip = _make_fake_extension_zip(
                dist_dir / "ghidra_12.1.4_PUBLIC_20261201_rv32i_hybrid_recovery.zip"
            )
            self.assertEqual(resolve_extension_zip(dist_dir=dist_dir), new_zip)
            self.assertEqual(resolve_extension_zip(explicit=old_zip, dist_dir=dist_dir), old_zip)

            ghidra_home = tmp / "ghidra_12.1.4_PUBLIC"
            (ghidra_home / "Ghidra").mkdir(parents=True)
            (ghidra_home / "Ghidra" / "application.properties").write_text(
                "application.name=Ghidra\napplication.version=12.1.4\napplication.release.name=PUBLIC\n",
                encoding="utf-8",
            )

            work_dir = tmp / "work_0"
            script_dir = prepare_worker_workspace(work_dir, new_zip, home=ghidra_home)
            settings_resolved = (work_dir / "settings").resolve()
            expected_user_dir = (
                "ghidra"
                if settings_resolved == Path.home().resolve()
                or settings_resolved.is_relative_to(Path.home().resolve())
                else f"{getpass.getuser()}-ghidra"
            )
            self.assertTrue(
                (
                    work_dir
                    / "settings"
                    / expected_user_dir
                    / "ghidra_12.1.4_PUBLIC"
                    / "Extensions"
                    / "rv32i_hybrid_recovery"
                    / "Module.manifest"
                ).is_file()
            )
            with patch("pathlib.Path.home", return_value=tmp.resolve()), patch("getpass.getuser", return_value="alice"):
                inside_work = tmp / "inside_work"
                prepare_worker_workspace(inside_work, new_zip, home=ghidra_home)
                self.assertTrue(
                    (
                        inside_work
                        / "settings"
                        / "ghidra"
                        / "ghidra_12.1.4_PUBLIC"
                        / "Extensions"
                        / "rv32i_hybrid_recovery"
                        / "Module.manifest"
                    ).is_file()
                )
            with patch("pathlib.Path.home", return_value=Path("Z:/nonexistent_home")), patch("getpass.getuser", return_value="alice"):
                outside_work = tmp / "outside_work"
                prepare_worker_workspace(outside_work, new_zip, home=ghidra_home)
                self.assertTrue(
                    (
                        outside_work
                        / "settings"
                        / "alice-ghidra"
                        / "ghidra_12.1.4_PUBLIC"
                        / "Extensions"
                        / "rv32i_hybrid_recovery"
                        / "Module.manifest"
                    ).is_file()
                )
            self.assertTrue((script_dir / "RV32IBPARecoveryPlugin.java").is_file())
            for sub in ("project", "settings", "cache", "temp"):
                self.assertTrue((work_dir / sub).is_dir())

            elf_path = tmp / "sample.stripped.elf"
            elf_path.write_bytes(b"\x7fELF")
            out_infra = tmp / "out" / "infra_only.json"
            out_full = tmp / "out" / "full.json"
            log_prefix = tmp / "logs" / "sample"

            cmd_infra = build_ablation_command(
                home=ghidra_home,
                stripped_elf=elf_path,
                work_dir=work_dir,
                json_out=out_infra,
                log_prefix=log_prefix,
                mode="infra-only",
                audit_clean_tables=False,
                analysis_timeout=180,
                script_path=script_dir,
            )
            self.assertIn("ghidra.app.util.headless.AnalyzeHeadless", cmd_infra)
            self.assertIn(f"-Dapplication.settingsdir={work_dir / 'settings'}", cmd_infra)
            self.assertIn(f"-Dapplication.cachedir={work_dir / 'cache'}", cmd_infra)
            self.assertIn(f"-Dapplication.tempdir={work_dir / 'temp'}", cmd_infra)
            self.assertIn("RISCV:LE:32:default", cmd_infra)
            self.assertIn("gcc", cmd_infra)
            self.assertIn("RV32IBPARecoveryPlugin.java", cmd_infra)
            self.assertIn("--mode=infra-only", cmd_infra)
            self.assertIn(f"--json-out={out_infra.resolve()}", cmd_infra)
            self.assertNotIn("--audit-clean-tables", cmd_infra)

            cmd_full = build_ablation_command(
                home=ghidra_home,
                stripped_elf=elf_path,
                work_dir=work_dir,
                json_out=out_full,
                log_prefix=log_prefix,
                mode="full",
                audit_clean_tables=True,
                analysis_timeout=180,
                script_path=script_dir,
            )
            self.assertIn("--mode=full", cmd_full)
            self.assertIn("--audit-clean-tables", cmd_full)
            self.assertIn(f"--json-out={out_full.resolve()}", cmd_full)

            rel_work = Path("relative/work_rel")
            cmd_rel = build_ablation_command(
                home=ghidra_home,
                stripped_elf=elf_path,
                work_dir=rel_work,
                json_out=Path("relative/out.json"),
                log_prefix=Path("relative/logs/sample"),
                mode="infra-only",
                script_path=script_dir,
            )
            self.assertIn(f"-Dapplication.settingsdir={rel_work.resolve() / 'settings'}", cmd_rel)
            self.assertIn(f"-Dapplication.cachedir={rel_work.resolve() / 'cache'}", cmd_rel)
            self.assertIn(f"-Dapplication.tempdir={rel_work.resolve() / 'temp'}", cmd_rel)

    def test_runner_preserves_structured_failures_and_supports_resume_and_limit(self):
        from benchmark.core.models import BenchmarkError
        from benchmark.corpus_survey.ablation_eval import run_ablation_corpus

        with scratch() as tmp:
            baseline_dir = tmp / "baseline"
            baseline_dir.mkdir(parents=True)
            ext_zip = _make_fake_extension_zip(
                tmp / "project" / "dist" / "ghidra_12.1.4_PUBLIC_20261201_rv32i_hybrid_recovery.zip"
            )
            fake_ghidra = tmp / "ghidra_home"
            fake_ghidra.mkdir()

            artifacts = []
            for idx, name in enumerate(("art_ok", "art_timeout", "art_parser", "art_skipped")):
                elf_dir = baseline_dir / "build" / name
                elf_dir.mkdir(parents=True)
                stripped = elf_dir / f"{name}.stripped.elf"
                debug = elf_dir / f"{name}.debug.elf"
                stripped.write_bytes(b"\x7fELF")
                debug.write_bytes(b"\x7fELF")
                artifacts.append(
                    {
                        "repo_id": "repo1",
                        "recipe_id": name,
                        "artifact_id": name,
                        "cell_id": "rv32i_gcc_O2",
                        "status": "OK",
                        "stripped_elf": str(stripped),
                        "debug_elf": str(debug),
                        "check": {"text_sha256": f"sha_{idx}", "is_rvc": False},
                    }
                )
            artifacts.append(
                {
                    "repo_id": "repo1",
                    "recipe_id": "art_build_fail",
                    "artifact_id": "art_build_fail",
                    "cell_id": "rv32i_gcc_O2",
                    "status": "COMPILE_FAILED",
                    "stripped_elf": None,
                    "debug_elf": None,
                    "check": None,
                }
            )
            (baseline_dir / "build_manifest.json").write_text(
                json.dumps({"schema_version": 1, "run_id": "test", "artifacts": artifacts}),
                encoding="utf-8",
            )

            out_dir = tmp / "ablation_out"
            calls: list[tuple[str, str]] = []

            def fake_invoke(command, run, label, timeout, category, cwd=None):
                logs = Path(run) / "logs"
                logs.mkdir(parents=True, exist_ok=True)
                (logs / f"{label}.stdout.txt").write_text(f"stdout:{label}\n", encoding="utf-8")
                (logs / f"{label}.stderr.txt").write_text("", encoding="utf-8")
                mode = next(a.split("=", 1)[1] for a in command if a.startswith("--mode="))
                json_out = Path(next(a.split("=", 1)[1] for a in command if a.startswith("--json-out=")))
                calls.append((label, mode))

                if "art_timeout" in label and mode == "full":
                    raise BenchmarkError("TIMEOUT", "timed out")
                if "art_parser" in label and mode == "infra-only":
                    json_out.parent.mkdir(parents=True, exist_ok=True)
                    json_out.write_text("{not-json", encoding="utf-8")
                    return ""

                json_out.parent.mkdir(parents=True, exist_ok=True)
                json_out.write_text(
                    json.dumps(
                        {
                            "program": label,
                            "mode": mode,
                            "alignment": 4,
                            "sites": [],
                            "clean_table_audits": [],
                        }
                    ),
                    encoding="utf-8",
                )
                return ""

            with (
                patch("benchmark.corpus_survey.ablation_eval.ghidra_home", return_value=fake_ghidra),
                patch("benchmark.corpus_survey.ablation_eval.invoke", side_effect=fake_invoke),
            ):
                records_lim = run_ablation_corpus(
                    config={"ghidra_version": "12.1.4"},
                    baseline_run_dir=baseline_dir,
                    out_dir=out_dir,
                    extension_zip=ext_zip,
                    workers=2,
                    limit=3,
                    resume=False,
                )

            # 3 OK artifacts * 2 tiers = 6 records (art_skipped excluded by limit=3, art_build_fail excluded as non-OK)
            self.assertEqual(len(records_lim), 6)
            by_key = {(r["artifact_id"], r["tier"]): r for r in records_lim}
            self.assertEqual(by_key[("art_ok", "infra-only")]["status"], "OK")
            self.assertEqual(by_key[("art_ok", "full")]["status"], "OK")
            self.assertEqual(by_key[("art_timeout", "infra-only")]["status"], "OK")
            self.assertEqual(by_key[("art_timeout", "full")]["status"], "TIMEOUT")
            self.assertEqual(by_key[("art_parser", "infra-only")]["status"], "PARSER_FAILED")
            self.assertEqual(by_key[("art_parser", "full")]["status"], "OK")
            self.assertTrue(any(out_dir.joinpath("logs").glob("*.stdout.txt")))

            # Resume: OK passes must be skipped; only failed passes (art_timeout/full, art_parser/infra-only) rerun
            calls.clear()
            with (
                patch("benchmark.corpus_survey.ablation_eval.ghidra_home", return_value=fake_ghidra),
                patch("benchmark.corpus_survey.ablation_eval.invoke", side_effect=fake_invoke),
            ):
                run_ablation_corpus(
                    config={"ghidra_version": "12.1.4"},
                    baseline_run_dir=baseline_dir,
                    out_dir=out_dir,
                    extension_zip=ext_zip,
                    workers=2,
                    limit=3,
                    resume=True,
                )
            self.assertEqual(len(calls), 2)

            # Missing Ghidra must be recorded as MISSING_GHIDRA, never masked as empty OK
            with patch(
                "benchmark.corpus_survey.ablation_eval.ghidra_home",
                side_effect=BenchmarkError("MISSING_GHIDRA", "missing"),
            ):
                missing_records = run_ablation_corpus(
                    config={"ghidra_version": "12.1.4"},
                    baseline_run_dir=baseline_dir,
                    out_dir=tmp / "missing_out",
                    extension_zip=ext_zip,
                    workers=1,
                    limit=1,
                    resume=False,
                )
            self.assertEqual(len(missing_records), 2)
            self.assertTrue(all(r["status"] == "MISSING_GHIDRA" for r in missing_records))


def _build_synthetic_elf32_with_symtab(
    symbols: list[tuple[str, int, int, int, int]],
    text_vaddr: int = 0x80000100,
    text_size: int = 0x200,
) -> bytes:
    """Build a minimal little-endian ELF32 with .text, .strtab, .symtab, and .shstrtab.

    Each entry in `symbols` is (name, st_value, st_size, st_info, st_shndx).
    """
    shstr_chunks = [b"\x00"]
    def add_shstr(s: str) -> int:
        off = sum(len(c) for c in shstr_chunks)
        shstr_chunks.append(s.encode("ascii") + b"\x00")
        return off

    str_chunks = [b"\x00"]
    def add_str(s: str) -> int:
        if not s:
            return 0
        off = sum(len(c) for c in str_chunks)
        str_chunks.append(s.encode("ascii") + b"\x00")
        return off

    sym_bytes = bytearray()
    # Symbol 0: STN_UNDEF
    sym_bytes.extend(struct.pack("<IIIBBH", 0, 0, 0, 0, 0, 0))
    for name, val, size, info, shndx in symbols:
        name_off = add_str(name)
        sym_bytes.extend(struct.pack("<IIIBBH", name_off, val, size, info, 0, shndx))

    name_text = add_shstr(".text")
    name_strtab = add_shstr(".strtab")
    name_symtab = add_shstr(".symtab")
    name_shstrtab = add_shstr(".shstrtab")

    strtab_bytes = b"".join(str_chunks)
    shstrtab_bytes = b"".join(shstr_chunks)
    text_bytes = b"\x13\x00\x00\x00" * (text_size // 4)

    ehdr_size = 52
    off_text = ehdr_size
    off_strtab = off_text + len(text_bytes)
    off_symtab = off_strtab + len(strtab_bytes)
    off_shstrtab = off_symtab + len(sym_bytes)
    off_shdr = off_shstrtab + len(shstrtab_bytes)

    # Sections: 0=NULL, 1=.text, 2=.strtab, 3=.symtab, 4=.shstrtab
    shdrs = b"".join(
        [
            struct.pack("<10I", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            struct.pack("<10I", name_text, 1, 0x6, text_vaddr, off_text, len(text_bytes), 0, 0, 4, 0),
            struct.pack("<10I", name_strtab, 3, 0, 0, off_strtab, len(strtab_bytes), 0, 0, 1, 0),
            struct.pack("<10I", name_symtab, 2, 0, 0, off_symtab, len(sym_bytes), 2, 1, 4, 16),
            struct.pack("<10I", name_shstrtab, 3, 0, 0, off_shstrtab, len(shstrtab_bytes), 0, 0, 1, 0),
        ]
    )

    e_ident = b"\x7fELF\x01\x01\x01" + b"\x00" * 9
    ehdr = struct.pack(
        "<16sHHIIIIIHHHHHH",
        e_ident,
        2,      # ET_EXEC
        243,    # EM_RISCV
        1,      # EV_CURRENT
        text_vaddr,
        0,      # e_phoff
        off_shdr,
        0,      # e_flags
        ehdr_size,
        32,     # e_phentsize
        0,      # e_phnum
        40,     # e_shentsize
        5,      # e_shnum
        4,      # e_shstrndx
    )
    return ehdr + text_bytes + strtab_bytes + bytes(sym_bytes) + shstrtab_bytes + shdrs


class ElfSymtabOracleTests(unittest.TestCase):
    def test_elf32_symtab_parser_and_cross_function_edge_detection(self):
        from benchmark.corpus_survey.ablation_eval import (
            audit_site_targets,
            find_enclosing_function,
            parse_elf32_symtab_functions,
        )

        # STT_FUNC = 2, STB_GLOBAL = 1 -> (1 << 4) | 2 = 0x12; STT_OBJECT = 1 -> 0x11
        elf_bytes = _build_synthetic_elf32_with_symtab(
            [
                ("func_a", 0x80000100, 0x40, 0x12, 1),
                ("func_b", 0x80000140, 0x40, 0x12, 1),
                ("asm_stub", 0x80000180, 0, 0x12, 1),
                ("func_c", 0x800001A0, 0x40, 0x12, 1),
                ("ro_obj", 0x80000110, 8, 0x11, 1),      # STT_OBJECT: must be ignored
                ("extern_fn", 0x80000120, 16, 0x12, 0),  # SHN_UNDEF: must be ignored
            ]
        )

        with scratch() as tmp:
            debug_elf = tmp / "test.debug.elf"
            debug_elf.write_bytes(elf_bytes)
            funcs = parse_elf32_symtab_functions(debug_elf)

        by_name = {f.name: f for f in funcs}
        self.assertEqual(set(by_name.keys()), {"func_a", "func_b", "asm_stub", "func_c"})
        self.assertEqual((by_name["func_a"].start, by_name["func_a"].end), (0x80000100, 0x80000140))
        self.assertEqual((by_name["asm_stub"].start, by_name["asm_stub"].end), (0x80000180, 0x800001A0))

        self.assertEqual(find_enclosing_function(funcs, 0x80000118).name, "func_a")
        self.assertEqual(find_enclosing_function(funcs, 0x8000018C).name, "asm_stub")
        self.assertIsNone(find_enclosing_function(funcs, 0x80000900))

        # Clean in-function targets
        self.assertEqual(
            audit_site_targets(
                funcs=funcs,
                artifact_id="repo/app",
                cell_id="rv32i_gcc_O2",
                site_addr="0x80000110",
                targets=["0x80000120", "0x80000138"],
            ),
            [],
        )

        # Cross-function false edges (to func_b and out-of-any-func 0x80000900)
        false_edges = audit_site_targets(
            funcs=funcs,
            artifact_id="repo/app",
            cell_id="rv32i_gcc_O2",
            site_addr="0x80000110",
            targets=["0x80000120", "0x80000144", "0x80000900"],
        )
        self.assertEqual(len(false_edges), 2)
        self.assertEqual(
            false_edges[0],
            {
                "artifact_id": "repo/app",
                "cell_id": "rv32i_gcc_O2",
                "site": "0x80000110",
                "site_func": "func_a",
                "target": "0x80000144",
                "target_func": "func_b",
            },
        )
        self.assertEqual(
            false_edges[1],
            {
                "artifact_id": "repo/app",
                "cell_id": "rv32i_gcc_O2",
                "site": "0x80000110",
                "site_func": "func_a",
                "target": "0x80000900",
                "target_func": None,
            },
        )

        # st_size==0 fallback bounds check
        self.assertEqual(
            audit_site_targets(
                funcs=funcs,
                artifact_id="repo/app",
                cell_id="rv32i_gcc_O2",
                site_addr="0x80000184",
                targets=["0x8000018c"],
            ),
            [],
        )
        stub_false = audit_site_targets(
            funcs=funcs,
            artifact_id="repo/app",
            cell_id="rv32i_gcc_O2",
            site_addr="0x80000184",
            targets=["0x800001a4"],
        )
        self.assertEqual(len(stub_false), 1)
        self.assertEqual(stub_false[0]["site_func"], "asm_stub")
        self.assertEqual(stub_false[0]["target_func"], "func_c")


class AblationAggregatorAndReportTests(unittest.TestCase):
    def test_ablation_aggregator_metrics_leakage_clean_audit_and_export(self):
        from benchmark.corpus_survey.ablation_eval import (
            aggregate_ablation,
            export_ablation_summary,
            render_ablation_report,
        )

        # Build synthetic ELF with func_a [0x80000100, 0x80000140) and func_b [0x80000140, 0x80000180)
        elf_bytes = _build_synthetic_elf32_with_symtab(
            [
                ("func_a", 0x80000100, 0x40, 0x12, 1),
                ("func_b", 0x80000140, 0x40, 0x12, 1),
            ]
        )

        with scratch() as tmp:
            baseline_dir = tmp / "baseline"
            out_dir = tmp / "ablation_out"
            export_dir = tmp / "research_export"
            (baseline_dir / "build").mkdir(parents=True)
            debug_elf = baseline_dir / "build" / "app.debug.elf"
            stripped_elf = baseline_dir / "build" / "app.stripped.elf"
            debug_elf.write_bytes(elf_bytes)
            stripped_elf.write_bytes(elf_bytes)

            (baseline_dir / "build_manifest.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "run_id": "test",
                        "artifacts": [
                            {
                                "repo_id": "r1",
                                "recipe_id": "r1/app",
                                "artifact_id": "r1/app",
                                "cell_id": "rv32i_gcc_O2",
                                "status": "OK",
                                "debug_elf": str(debug_elf),
                                "stripped_elf": str(stripped_elf),
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            # Baseline sites:
            # - 0x80000104: Class 0, RECOVERED_CLEAN (baseline clean, audited separately!)
            # - 0x80000108: Class 0, DECOMPILER_FAILED, UNDISASSEMBLED -> recovered in Tier 1 (CLEANED_BY_INFRA)
            # - 0x80000110: Class 1, PARTIAL_PDB, MISSING_HIGH -> recovered in Tier 2 via high_pcode
            # - 0x80000114: Class 0, DECOMPILER_FAILED, CALLIND -> recovered in Tier 2 via raw_pcode
            # - 0x80000118: Class 0, DECOMPILER_FAILED, BRANCHIND -> refused in Tier 2 (SET_LIMIT)
            # - 0x80000144: 6b_tailcall, DECOMPILER_FAILED -> leaked in Tier 2 (RECOVERED_BY_SOLVER) + cross-func edge!
            # - 0x80000148: 6b_other, DECOMPILER_FAILED -> properly refused in Tier 2
            baseline_sites = [
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "site": "0x80000104",
                    "is_corpus_source": True,
                    "taxonomy_class": "0",
                    "ghidra_status": "RECOVERED_CLEAN",
                    "high_opcode": "BRANCHIND",
                },
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "site": "0x80000108",
                    "is_corpus_source": True,
                    "taxonomy_class": "0",
                    "ghidra_status": "DECOMPILER_FAILED",
                    "high_opcode": "UNDISASSEMBLED",
                },
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "site": "0x80000110",
                    "is_corpus_source": True,
                    "taxonomy_class": "1",
                    "ghidra_status": "PARTIAL_PDB",
                    "high_opcode": "MISSING_HIGH",
                },
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "site": "0x80000114",
                    "is_corpus_source": True,
                    "taxonomy_class": "0",
                    "ghidra_status": "DECOMPILER_FAILED",
                    "high_opcode": "CALLIND",
                },
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "site": "0x80000118",
                    "is_corpus_source": True,
                    "taxonomy_class": "0",
                    "ghidra_status": "DECOMPILER_FAILED",
                    "high_opcode": "BRANCHIND",
                },
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "site": "0x80000144",
                    "is_corpus_source": True,
                    "taxonomy_class": "6b_tailcall",
                    "ghidra_status": "DECOMPILER_FAILED",
                    "high_opcode": "CALLIND",
                },
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "site": "0x80000148",
                    "is_corpus_source": True,
                    "taxonomy_class": "6b_other",
                    "ghidra_status": "DECOMPILER_FAILED",
                    "high_opcode": "CALLIND",
                },
            ]
            (baseline_dir / "sites.jsonl").write_text(
                "\n".join(json.dumps(s) for s in baseline_sites) + "\n",
                encoding="utf-8",
            )

            raw_dir = out_dir / "raw" / "r1" / "app" / "rv32i_gcc_O2"
            raw_dir.mkdir(parents=True)
            infra_json = raw_dir / "infra_only.json"
            full_json = raw_dir / "full.json"

            infra_json.write_text(
                json.dumps(
                    {
                        "program": "app.stripped.elf",
                        "mode": "infra-only",
                        "alignment": 4,
                        "sites": [
                            {
                                "address": "0x80000104",
                                "ghidra_clean_before": True,
                                "ghidra_clean_after": True,
                                "action": "SKIPPED_BASELINE_CLEAN",
                                "targets": ["0x80000120", "0x80000150"],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                            {
                                "address": "0x80000108",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": True,
                                "action": "CLEANED_BY_INFRA",
                                "targets": ["0x80000124", "0x80000128"],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                            {
                                "address": "0x80000110",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": False,
                                "action": "INFRA_ONLY_RESIDUAL",
                                "targets": [],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                            {
                                "address": "0x80000114",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": False,
                                "action": "INFRA_ONLY_RESIDUAL",
                                "targets": [],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                            {
                                "address": "0x80000118",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": False,
                                "action": "INFRA_ONLY_RESIDUAL",
                                "targets": [],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                            {
                                "address": "0x80000144",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": False,
                                "action": "INFRA_ONLY_RESIDUAL",
                                "targets": [],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                            {
                                "address": "0x80000148",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": False,
                                "action": "INFRA_ONLY_RESIDUAL",
                                "targets": [],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                        ],
                        "clean_table_audits": [],
                    }
                ),
                encoding="utf-8",
            )

            full_json.write_text(
                json.dumps(
                    {
                        "program": "app.stripped.elf",
                        "mode": "full",
                        "alignment": 4,
                        "audit_clean_tables": True,
                        "clean_tables_audited": 1,
                        "clean_tables_with_cross_function_edges": 1,
                        "sites": [
                            {
                                "address": "0x80000104",
                                "ghidra_clean_before": True,
                                "ghidra_clean_after": True,
                                "action": "SKIPPED_BASELINE_CLEAN",
                                "targets": ["0x80000120", "0x80000150"],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                            {
                                "address": "0x80000108",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": True,
                                "action": "CLEANED_BY_INFRA",
                                "targets": ["0x80000124", "0x80000128"],
                                "reason": None,
                                "graph_source": None,
                                "elapsed_ms": 0,
                            },
                            {
                                "address": "0x80000110",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": True,
                                "action": "RECOVERED_BY_SOLVER",
                                "targets": ["0x80000130", "0x80000134"],
                                "reason": None,
                                "graph_source": "high_pcode",
                                "elapsed_ms": 12,
                            },
                            {
                                "address": "0x80000114",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": True,
                                "action": "RECOVERED_BY_SOLVER",
                                "targets": ["0x80000138", "0x8000013c"],
                                "reason": None,
                                "graph_source": "raw_pcode",
                                "elapsed_ms": 20,
                            },
                            {
                                "address": "0x80000118",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": False,
                                "action": "REFUSED_BY_SOLVER",
                                "targets": [],
                                "reason": "SET_LIMIT",
                                "graph_source": "high_pcode",
                                "elapsed_ms": 30,
                            },
                            {
                                "address": "0x80000144",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": True,
                                "action": "RECOVERED_BY_SOLVER",
                                "targets": ["0x80000108"],  # inside func_a, while 0x80000144 is in func_b -> false edge + 6b leakage!
                                "reason": None,
                                "graph_source": "raw_pcode",
                                "elapsed_ms": 8,
                            },
                            {
                                "address": "0x80000148",
                                "ghidra_clean_before": False,
                                "ghidra_clean_after": False,
                                "action": "REFUSED_BY_SOLVER",
                                "targets": [],
                                "reason": "UNSUPPORTED_INPUT",
                                "graph_source": "high_pcode",
                                "elapsed_ms": 5,
                            },
                        ],
                        "clean_table_audits": [
                            {
                                "address": "0x80000104",
                                "prev_func_entry": "0x80000100",
                                "next_func_entry": "0x80000140",
                                "clean": False,
                                "targets": ["0x80000120", "0x80000150"],
                                "cross_function_targets": ["0x80000150"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            status_records = [
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "tier": "infra-only",
                    "status": "OK",
                    "json_path": str(infra_json),
                    "duration_sec": 4.2,
                },
                {
                    "artifact_id": "r1/app",
                    "cell_id": "rv32i_gcc_O2",
                    "tier": "full",
                    "status": "OK",
                    "json_path": str(full_json),
                    "duration_sec": 6.5,
                },
            ]
            (out_dir / "ablation_status.jsonl").write_text(
                "\n".join(json.dumps(r) for r in status_records) + "\n",
                encoding="utf-8",
            )

            summary, clean_audits, joined_rows = aggregate_ablation(
                baseline_dir,
                out_dir,
                status_records=status_records,
            )

            # Class 0+1 non-clean denominator MUST be 4 (not 5 — baseline clean 0x80000104 is excluded!)
            c01 = summary["class_0_1_non_clean"]
            self.assertEqual(c01["total"], 4)
            self.assertEqual(c01["baseline"]["clean_recovered"], 0)
            self.assertEqual(c01["tier1_infra_only"]["clean_recovered"], 1)
            self.assertEqual(c01["tier2_full"]["clean_recovered"], 3)
            self.assertEqual(c01["delta_tier2_minus_tier1"]["count"], 2)
            self.assertAlmostEqual(c01["delta_tier2_minus_tier1"]["pct_points"], 50.0, places=2)

            # high_pcode vs raw_pcode breakdown
            gs = summary["graph_source_breakdown_0_1"]
            self.assertEqual(gs["high_pcode"]["recovered_clean"], 1)
            self.assertEqual(gs["high_pcode"]["refused"], 1)
            self.assertEqual(gs["raw_pcode"]["recovered_clean"], 1)

            # Timing p50/p95
            self.assertEqual(summary["timing"]["tier2_site_elapsed_ms_0_1_solver"]["p50"], 20.0)
            self.assertEqual(summary["timing"]["tier1_elf_duration_sec"]["p50"], 4.2)
            self.assertEqual(summary["timing"]["tier2_elf_duration_sec"]["p50"], 6.5)

            # 6b leakage detection (0x80000144 leaked in Tier 2, 0x80000148 refused -> 1 / 2)
            leak = summary["non_table_6b_leakage"]
            self.assertEqual(leak["total_non_clean_6b"], 2)
            self.assertEqual(leak["tailcall_total"], 1)
            self.assertEqual(leak["other_total"], 1)
            self.assertEqual(leak["tier1_leaked"], 0)
            self.assertEqual(leak["tier2_leaked"], 1)

            # DWARF cross-function false edge on recovered sites (0x80000144 -> 0x80000108)
            self.assertEqual(summary["dwarf_oracle"]["tier1_cross_function_false_edges_count"], 0)
            self.assertEqual(summary["dwarf_oracle"]["tier2_cross_function_false_edges_count"], 1)

            # Clean-table audit strictly separate
            self.assertEqual(clean_audits["plugin_audit"]["clean_tables_audited"], 1)
            self.assertEqual(clean_audits["plugin_audit"]["clean_tables_with_cross_function_edges"], 1)
            self.assertEqual(clean_audits["dwarf_audit"]["clean_tables_audited"], 1)
            self.assertEqual(clean_audits["dwarf_audit"]["clean_tables_with_cross_function_edges"], 1)
            self.assertEqual(clean_audits["dwarf_audit"]["cross_function_edges"][0]["target"], "0x80000150")
            self.assertEqual(clean_audits["dwarf_audit"]["cross_function_edges"][0]["target_func"], "func_b")

            # Report & export
            report_md = render_ablation_report(summary, clean_audits)
            self.assertIn("Baseline Ghidra 12.1.4", report_md)
            self.assertIn("Tier 1: infra-only", report_md)
            self.assertIn("Tier 2: full Direction A", report_md)
            self.assertIn("high_pcode", report_md)
            self.assertIn("raw_pcode", report_md)
            self.assertIn("--audit-clean-tables", report_md)

            (out_dir / "ablation_summary.json").write_text(json.dumps(summary), encoding="utf-8")
            (out_dir / "clean_table_audits.json").write_text(json.dumps(clean_audits), encoding="utf-8")
            (out_dir / "ABLATION_REPORT.md").write_text(report_md, encoding="utf-8")

            exported = export_ablation_summary(out_dir, export_dir)
            self.assertEqual(
                {p.name for p in exported},
                {"ABLATION_REPORT.md", "ablation_summary.json", "clean_table_audits.json"},
            )
            self.assertFalse((export_dir / "raw").exists())
            self.assertEqual(len(joined_rows), 7)

    def test_cli_ablate_subcommand_wiring_preserves_existing_commands(self):
        from contextlib import redirect_stdout
        import io
        from benchmark.corpus_survey import cli

        parser = cli.build_parser()
        # Existing commands must remain intact
        self.assertEqual(parser.parse_args(["preflight"]).command, "preflight")
        self.assertEqual(parser.parse_args(["report", "--run-id", "full-v1"]).command, "report")

        # Both ablate and ablation alias must parse cleanly
        args = parser.parse_args(
            [
                "ablate",
                "--baseline-run",
                "benchmark/runs/corpus-survey-full-v1",
                "--out-dir",
                "benchmark/runs/direction-a-ablation-full-v1",
                "--workers",
                "4",
                "--resume",
                "--limit",
                "2",
            ]
        )
        self.assertEqual(args.command, "ablate")
        self.assertEqual(args.workers, 4)
        self.assertTrue(args.resume)
        self.assertEqual(args.limit, 2)

        alias_args = parser.parse_args(
            ["ablation", "--baseline-run", "full-v1", "--out-dir", "out_dir"]
        )
        self.assertEqual(alias_args.command, "ablation")

        fake_summary = {
            "evaluated_artifacts": 1,
            "runner_health": {"failed_artifacts": []},
        }
        buf = io.StringIO()
        with (
            patch("benchmark.corpus_survey.cli.load_config", return_value={}),
            patch("benchmark.corpus_survey.cli.run_ablate_pipeline", return_value=fake_summary) as mocked,
            redirect_stdout(buf),
        ):
            rc = cli.main(
                [
                    "ablate",
                    "--baseline-run",
                    "D:/tmp/base",
                    "--out-dir",
                    "D:/tmp/out",
                    "--workers",
                    "3",
                    "--resume",
                ]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["evaluated_artifacts"], 1)
        mocked.assert_called_once()


if __name__ == "__main__":
    unittest.main()
