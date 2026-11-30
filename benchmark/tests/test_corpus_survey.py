"""Unit tests for the RV32I/RV32IC empirical corpus survey pipeline."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmark.tests.test_benchmark_contract import scratch


class CorpusSurveyTests(unittest.TestCase):
    def test_default_repos_pre_registered_groups(self):
        from benchmark.corpus_survey.registry import default_repos

        batch1 = default_repos(batch=1)
        self.assertEqual([r.id for r in batch1], ["embench-iot", "coremark", "coremqtt"])

        batch2 = default_repos(batch=2)
        self.assertEqual(
            [r.id for r in batch2],
            ["zlib", "picohttpparser", "lua_switch", "lua_jumptable", "freertos_kernel", "mbedtls"],
        )

        primary = default_repos()
        self.assertEqual(len(primary), 9)
        self.assertEqual(
            {r.group for r in primary},
            {"embedded_rtos", "parser_compression", "vm_interpreter", "callback_security"},
        )
        self.assertNotIn("mongoose", {r.id for r in primary})

        lua_entries = {r.id: r for r in batch2 if r.id.startswith("lua_")}
        self.assertEqual(lua_entries["lua_switch"].url, lua_entries["lua_jumptable"].url)
        self.assertEqual(lua_entries["lua_switch"].repo_dir_name, "lua")
        self.assertEqual(lua_entries["lua_jumptable"].repo_dir_name, "lua")
        self.assertNotEqual(lua_entries["lua_switch"].variant, lua_entries["lua_jumptable"].variant)

        with_fallbacks = default_repos(include_fallbacks=True)
        mongoose = next((r for r in with_fallbacks if r.id == "mongoose"), None)
        self.assertIsNotNone(mongoose)
        self.assertEqual(mongoose.fallback_for, "mbedtls")

    def test_build_matrix_excludes_O0_and_generates_unique_ids(self):
        from benchmark.corpus_survey.registry import default_build_matrix

        full_cells = default_build_matrix("full")
        self.assertEqual(len(full_cells), 12)
        self.assertEqual({c.arch for c in full_cells}, {"rv32i", "rv32imac"})
        self.assertEqual({c.compiler for c in full_cells}, {"gcc", "clang"})
        self.assertEqual({(c.opt, c.pic) for c in full_cells}, {("O2", False), ("Os", False), ("O2", True)})
        self.assertTrue(all(c.opt != "O0" and "O0" not in c.cell_id for c in full_cells))
        self.assertEqual(len({c.cell_id for c in full_cells}), 12)

        pilot_cells = default_build_matrix("pilot")
        self.assertEqual(len(pilot_cells), 6)
        self.assertEqual({c.arch for c in pilot_cells}, {"rv32imac"})
        self.assertEqual(len({c.cell_id for c in pilot_cells}), 6)

        with self.assertRaises(ValueError):
            default_build_matrix("invalid")

    def test_lockfile_roundtrip_and_missing_tool_fails_preflight(self):
        from benchmark.corpus_survey import SCHEMA_VERSION
        from benchmark.corpus_survey.fetcher import fetch_repos
        from benchmark.corpus_survey.registry import RepoSpec, run_preflight
        from benchmark.core.storage import read_json

        with scratch() as tmp:
            corpus_root = tmp / "corpus"
            lock_path = corpus_root / "manifest.lock.json"
            specs = [
                RepoSpec("lua_switch", "vm_interpreter", 2, "https://github.com/lua/lua", variant="switch", clone_subdir="lua"),
                RepoSpec("lua_jumptable", "vm_interpreter", 2, "https://github.com/lua/lua", variant="jumptable", clone_subdir="lua"),
                RepoSpec("coremark", "embedded_rtos", 1, "https://github.com/eembc/coremark"),
            ]
            git_calls = []

            def fake_git(cmd, capture_output=True, text=True, errors="replace", timeout=None, cwd=None, check=False):
                git_calls.append(cmd)
                if "clone" in cmd:
                    dest = Path(cmd[-1])
                    (dest / ".git").mkdir(parents=True, exist_ok=True)
                    return subprocess.CompletedProcess(cmd, 0, "", "")
                if "rev-parse" in cmd:
                    repo_dir = Path(cmd[cmd.index("-C") + 1]).name
                    sha = "a" * 40 if repo_dir == "lua" else "b" * 40
                    return subprocess.CompletedProcess(cmd, 0, sha + "\n", "")
                raise AssertionError(f"Unexpected command: {cmd}")

            with patch("benchmark.corpus_survey.fetcher.subprocess.run", side_effect=fake_git):
                lock_data = fetch_repos(specs, corpus_root, lock_path)

            self.assertEqual(lock_data["schema_version"], SCHEMA_VERSION)
            self.assertEqual(lock_data["repos"]["lua_switch"]["commit_sha"], "a" * 40)
            self.assertEqual(lock_data["repos"]["lua_jumptable"]["commit_sha"], "a" * 40)
            self.assertEqual(lock_data["repos"]["lua_switch"]["dir"], "lua")
            self.assertEqual(lock_data["repos"]["coremark"]["commit_sha"], "b" * 40)
            self.assertEqual(sum(1 for c in git_calls if "clone" in c), 2)

            reloaded = read_json(lock_path)
            self.assertEqual(reloaded, lock_data)

            # Re-running fetch_repos on existing .git dirs must be idempotent (no new clones).
            git_calls.clear()
            with patch("benchmark.corpus_survey.fetcher.subprocess.run", side_effect=fake_git):
                lock_data_2 = fetch_repos(specs, corpus_root, lock_path)
            self.assertEqual(sum(1 for c in git_calls if "clone" in c), 0)
            self.assertEqual(lock_data_2["repos"]["coremark"]["commit_sha"], "b" * 40)

            native_cfg = {
                "toolchain": {"backend": "native"},
                "ghidra_version": "12.1.4",
                "tools": {
                    "git": "/usr/bin/git",
                    "gcc": "/usr/bin/riscv64-unknown-elf-gcc",
                    "clang": "/usr/bin/clang",
                    "addr2line": "/usr/bin/riscv64-unknown-elf-addr2line",
                    "readelf": "/usr/bin/readelf",
                    "objdump": "/usr/bin/riscv64-unknown-elf-objdump",
                },
            }

            def fake_which(name):
                return str(name)

            def fake_probe_missing_sysroot(cfg, cmd):
                cmd_str = " ".join(str(x) for x in cmd)
                if "clang" in str(cmd[0]) and "string.h" in cmd_str:
                    return subprocess.CompletedProcess(cmd, 1, "", "fatal error: 'string.h' file not found")
                if "-dumpmachine" in cmd_str:
                    return subprocess.CompletedProcess(cmd, 0, "riscv64-unknown-elf\n", "")
                if Path(str(cmd[0])).name.endswith("objdump"):
                    return subprocess.CompletedProcess(cmd, 0, "elf32-littleriscv\n", "")
                return subprocess.CompletedProcess(cmd, 0, "tool version 1.0\n", "")

            with patch("benchmark.corpus_survey.registry.shutil.which", side_effect=fake_which), \
                 patch("benchmark.core.config.shutil.which", side_effect=fake_which), \
                 patch("benchmark.corpus_survey.registry.probe", side_effect=fake_probe_missing_sysroot), \
                 patch("benchmark.corpus_survey.registry.ghidra_home", return_value=tmp):
                report = run_preflight(native_cfg)

            self.assertFalse(report["ok"])
            checks = {c["check"]: c for c in report["checks"]}
            self.assertIn("clang_sysroot", checks)
            self.assertFalse(checks["clang_sysroot"]["ok"])
            self.assertIn("string.h", checks["clang_sysroot"]["detail"])
            self.assertTrue(checks["git"]["ok"])
            self.assertTrue(checks["addr2line"]["ok"])

            def fake_probe_all_ok(cfg, cmd):
                cmd_str = " ".join(str(x) for x in cmd)
                if "clang" in str(cmd[0]) and "string.h" in cmd_str:
                    return subprocess.CompletedProcess(
                        cmd, 0, '# 1 "/usr/riscv64-unknown-elf/include/string.h" 1 3\n', ""
                    )
                return fake_probe_missing_sysroot(cfg, cmd)

            with patch("benchmark.corpus_survey.registry.shutil.which", side_effect=fake_which), \
                 patch("benchmark.core.config.shutil.which", side_effect=fake_which), \
                 patch("benchmark.corpus_survey.registry.probe", side_effect=fake_probe_all_ok), \
                 patch("benchmark.corpus_survey.registry.ghidra_home", return_value=tmp):
                ok_report = run_preflight(native_cfg)

            self.assertTrue(ok_report["ok"])
            ok_checks = {c["check"]: c for c in ok_report["checks"]}
            for required in ("git", "gcc", "clang", "clang_sysroot", "addr2line", "readelf", "objdump", "ghidra"):
                self.assertTrue(ok_checks[required]["ok"], f"Expected {required} ok: {ok_checks[required]}")

    def test_cli_fetch_repos_validation_errors(self):
        from benchmark.corpus_survey import cli

        native_cfg = {"toolchain": {"backend": "native"}, "tools": {"git": "git"}}
        invalid_invocations = [
            (["fetch", "--repos", ""], "--repos must specify at least one repo id"),
            (["fetch", "--repos", " , "], "--repos must specify at least one repo id"),
            (["fetch", "--repos", "nonexistent_repo"], "Unknown or out-of-scope repo id(s)"),
            (["fetch", "--repos", "mongoose"], "Unknown or out-of-scope repo id(s)"),
            (["fetch", "--batch", "1", "--repos", "zlib"], "Unknown or out-of-scope repo id(s)"),
            (["fetch", "--repos", "coremark,nonexistent_repo"], "Unknown or out-of-scope repo id(s)"),
        ]

        for argv, expected_msg in invalid_invocations:
            with self.subTest(argv=argv):
                stdout_buf = io.StringIO()
                stderr_buf = io.StringIO()
                with patch.object(cli, "load_config", return_value=native_cfg), \
                     patch.object(cli, "fetch_repos") as mock_fetch, \
                     redirect_stdout(stdout_buf), \
                     redirect_stderr(stderr_buf):
                    rc = cli.main(argv)

                self.assertEqual(rc, 1)
                self.assertIn("FAIL: ValueError:", stderr_buf.getvalue())
                self.assertIn(expected_msg, stderr_buf.getvalue())
                mock_fetch.assert_not_called()

        # Valid subset invocation succeeds and forwards matching specs in order.
        fetched_ids = []
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        with scratch() as tmp, \
             patch.object(cli, "ROOT", tmp), \
             patch.object(cli, "load_config", return_value=native_cfg), \
             patch.object(
                 cli,
                 "fetch_repos",
                 side_effect=lambda specs, *a, **kw: fetched_ids.extend(s.id for s in specs) or {"schema_version": 1, "repos": {}},
             ), \
             redirect_stdout(stdout_buf), \
             redirect_stderr(stderr_buf):
            rc = cli.main(["fetch", "--repos", "coremark,lua_switch"])

        self.assertEqual(rc, 0)
        self.assertEqual(fetched_ids, ["coremark", "lua_switch"])

    def test_fetcher_timeout_raises_benchmark_error_and_cli_exits_1(self):
        from benchmark.core.models import BenchmarkError
        from benchmark.corpus_survey import cli
        from benchmark.corpus_survey.fetcher import _run_git

        native_cfg = {"toolchain": {"backend": "native"}, "tools": {"git": "git"}}

        with patch(
            "benchmark.corpus_survey.fetcher.subprocess.run",
            side_effect=subprocess.TimeoutExpired(["git", "clone"], 300, output=b"partial", stderr=b"stalled"),
        ):
            with self.assertRaises(BenchmarkError) as ctx:
                _run_git(native_cfg, "git", ["clone", "https://example.com/repo.git", "/tmp/repo"])

        self.assertEqual(ctx.exception.info.category, "TIMEOUT")
        self.assertIn("timed out after 300s", ctx.exception.info.message)
        self.assertEqual(ctx.exception.info.stdout, "partial")
        self.assertEqual(ctx.exception.info.stderr, "stalled")

        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        with scratch() as tmp, \
             patch.object(cli, "ROOT", tmp), \
             patch.object(cli, "load_config", return_value=native_cfg), \
             patch(
                 "benchmark.corpus_survey.fetcher.subprocess.run",
                 side_effect=subprocess.TimeoutExpired(["git"], 300),
             ), \
             redirect_stdout(stdout_buf), \
             redirect_stderr(stderr_buf):
            rc = cli.main(["fetch", "--batch", "1"])

        self.assertEqual(rc, 1)
        self.assertIn("FAIL: BenchmarkError:", stderr_buf.getvalue())
        self.assertIn("timed out after 300s", stderr_buf.getvalue())

    def test_registry_and_fetcher_defensive_edge_cases(self):
        from benchmark.core.storage import write_json
        from benchmark.corpus_survey.fetcher import fetch_repos
        from benchmark.corpus_survey.registry import RepoSpec, default_repos, resolve_tool

        for bad_batch in (True, False, 0, 3, -1, "1"):
            with self.subTest(bad_batch=bad_batch):
                with self.assertRaises(ValueError):
                    default_repos(batch=bad_batch)

        with patch("benchmark.corpus_survey.registry.shutil.which", return_value="/usr/bin/git"):
            resolved = resolve_tool({"toolchain": {"backend": "native"}, "tools": None}, "git", ["git"])
        self.assertEqual(resolved, "/usr/bin/git")

        with scratch() as tmp:
            corpus_root = tmp / "corpus"
            lock_path = corpus_root / "manifest.lock.json"
            write_json(lock_path, {"schema_version": 1, "repos": None})
            (corpus_root / "coremark" / ".git").mkdir(parents=True, exist_ok=True)
            specs = [RepoSpec("coremark", "embedded_rtos", 1, "https://github.com/eembc/coremark")]

            with patch(
                "benchmark.corpus_survey.fetcher.subprocess.run",
                return_value=subprocess.CompletedProcess(["git"], 0, "c" * 40 + "\n", ""),
            ):
                lock_data = fetch_repos(specs, corpus_root, lock_path)

            self.assertEqual(lock_data["repos"]["coremark"]["commit_sha"], "c" * 40)

            conflict_specs = [
                RepoSpec("r1", "vm_interpreter", 2, "https://example.com/a.git", clone_subdir="shared"),
                RepoSpec("r2", "vm_interpreter", 2, "https://example.com/b.git", clone_subdir="shared"),
            ]
            (corpus_root / "shared" / ".git").mkdir(parents=True, exist_ok=True)
            with patch(
                "benchmark.corpus_survey.fetcher.subprocess.run",
                return_value=subprocess.CompletedProcess(["git"], 0, "d" * 40 + "\n", ""),
            ):
                with self.assertRaises(ValueError):
                    fetch_repos(conflict_specs, corpus_root, lock_path)

    @staticmethod
    def _make_elf32(
        segments: list[tuple[int, bytes, int, int]],
        *,
        e_flags: int = 0,
        e_machine: int = 243,
    ) -> bytes:
        import struct

        phoff = 52
        phdr_size = 32 * len(segments)
        cur_offset = phoff + phdr_size
        phdrs = bytearray()
        payloads = bytearray()
        for p_vaddr, payload, p_memsz, p_flags in segments:
            phdrs.extend(
                struct.pack("<8I", 1, cur_offset, p_vaddr, p_vaddr, len(payload), p_memsz, p_flags, 4)
            )
            payloads.extend(payload)
            cur_offset += len(payload)

        entry = segments[0][0] if segments else 0
        ehdr = (
            b"\x7fELF\x01\x01\x01"
            + b"\x00" * 9
            + struct.pack(
                "<HHIIIIIHHHHHH",
                2,
                e_machine,
                1,
                entry,
                phoff,
                0,
                e_flags,
                52,
                32,
                len(segments),
                40,
                0,
                0,
            )
        )
        return bytes(ehdr + phdrs + payloads)

    def test_clang_argv_includes_newlib_sysroot_and_pic(self):
        from benchmark.corpus_survey.builder import BuildRecipe, compile_object_argv
        from benchmark.corpus_survey.registry import BuildCell, SYSROOT_DIR, SYSROOT_INCLUDE_DIR

        cell = BuildCell("rv32imac", "clang", "Os", True)
        argv = compile_object_argv(
            "/usr/bin/clang",
            cell,
            "/mnt/d/repo/foo.c",
            "/mnt/d/out/foo.o",
            ["/mnt/d/repo/inc"],
            ["NDEBUG"],
            ["-Wall"],
        )
        self.assertEqual(argv[0], "/usr/bin/clang")
        self.assertIn("--target=riscv32-unknown-elf", argv)
        self.assertIn("-march=rv32imac", argv)
        self.assertIn("-mabi=ilp32", argv)
        self.assertIn(f"--sysroot={SYSROOT_DIR}", argv)
        isystem_idx = argv.index("-isystem")
        self.assertEqual(argv[isystem_idx + 1], SYSROOT_INCLUDE_DIR)
        self.assertIn("-Os", argv)
        self.assertIn("-fPIC", argv)
        self.assertIn("-g", argv)
        self.assertIn("-c", argv)
        self.assertIn("-I/mnt/d/repo/inc", argv)
        self.assertIn("-DNDEBUG", argv)
        self.assertIn("-Wall", argv)
        o_idx = argv.index("-o")
        self.assertEqual(argv[o_idx - 1], "/mnt/d/repo/foo.c")
        self.assertEqual(argv[o_idx + 1], "/mnt/d/out/foo.o")

        gcc_argv = compile_object_argv(
            "/usr/bin/riscv64-unknown-elf-gcc",
            BuildCell("rv32i", "gcc", "O2", False),
            "/mnt/d/repo/foo.c",
            "/mnt/d/out/foo.o",
            [],
            [],
            [],
        )
        self.assertNotIn("--target=riscv32-unknown-elf", gcc_argv)
        self.assertNotIn("-isystem", gcc_argv)
        self.assertNotIn("-fPIC", gcc_argv)
        self.assertIn("-march=rv32i", gcc_argv)
        self.assertIn("-O2", gcc_argv)

        # Backward-compatible 7-arg BuildRecipe keeps artifact_id == repo_id.
        legacy_recipe = BuildRecipe("coremark", ["a.c"], ["."], [], [], {}, "")
        self.assertEqual(legacy_recipe.artifact_id, "coremark")

    def test_validate_elf_pair_detects_vma_mismatch(self):
        from benchmark.corpus_survey.builder import validate_elf_pair

        native_cfg = {
            "toolchain": {"backend": "native"},
            "tools": {
                "gcc": "/usr/bin/riscv64-unknown-elf-gcc",
                "readelf": "/usr/bin/readelf",
                "addr2line": "/usr/bin/riscv64-unknown-elf-addr2line",
            },
        }
        with scratch() as tmp:
            dbg = tmp / "a.debug.elf"
            strip_vma = tmp / "a.stripped.vma.elf"
            strip_bytes = tmp / "a.stripped.bytes.elf"

            dbg.write_bytes(self._make_elf32([(0x80000000, b"\x13\x00\x00\x00" * 4, 16, 5)]))
            strip_vma.write_bytes(self._make_elf32([(0x80000040, b"\x13\x00\x00\x00" * 4, 16, 5)]))
            strip_bytes.write_bytes(self._make_elf32([(0x80000000, b"\x93\x00\x00\x00" * 4, 16, 5)]))

            res_vma = validate_elf_pair(dbg, strip_vma, "/mnt/d/corpus/coremark", native_cfg)
            self.assertFalse(res_vma.ok)
            self.assertEqual(res_vma.reason, "VMA_MISMATCH")

            res_bytes = validate_elf_pair(dbg, strip_bytes, "/mnt/d/corpus/coremark", native_cfg)
            self.assertFalse(res_bytes.ok)
            self.assertEqual(res_bytes.reason, "VMA_MISMATCH")

            corrupt = tmp / "corrupt.elf"
            corrupt.write_bytes(b"not-an-elf")
            res_corrupt = validate_elf_pair(dbg, corrupt, "/mnt/d/corpus/coremark", native_cfg)
            self.assertFalse(res_corrupt.ok)
            self.assertEqual(res_corrupt.reason, "VMA_MISMATCH")

    def test_validate_elf_pair_detects_empty_corpus_symbols(self):
        from benchmark.corpus_survey.builder import validate_elf_pair

        native_cfg = {
            "toolchain": {"backend": "native"},
            "tools": {
                "gcc": "/usr/bin/riscv64-unknown-elf-gcc",
                "readelf": "/usr/bin/readelf",
                "addr2line": "/usr/bin/riscv64-unknown-elf-addr2line",
            },
        }
        readelf_out = (
            "Symbol table '.symtab' contains 3 entries:\n"
            "   Num:    Value  Size Type    Bind   Vis      Ndx Name\n"
            "     1: 80000000    16 FUNC    GLOBAL DEFAULT    1 _start\n"
            "     2: 80000010    16 FUNC    GLOBAL DEFAULT    1 memset\n"
            "     3: 80000020     8 FUNC    GLOBAL DEFAULT    1 main\n"
        )
        addr2line_out = (
            "0x80000000\n"
            "_start\n"
            "/build/picolibc/crt0.S:10\n"
            "0x80000010\n"
            "memset\n"
            "??:?\n"
            "0x80000020\n"
            "main\n"
            "/mnt/d/corpus/coremark/_build/entry_stub.c:2\n"
        )

        with scratch() as tmp:
            dbg = tmp / "cell.debug.elf"
            strip = tmp / "cell.stripped.elf"
            elf_bytes = self._make_elf32([(0x80000000, b"\x13\x00\x00\x00" * 16, 64, 5)])
            dbg.write_bytes(elf_bytes)
            strip.write_bytes(elf_bytes)

            def fake_run(cmd, capture_output=True, text=True, errors="replace", timeout=None, input=None):
                if "-sW" in cmd:
                    return subprocess.CompletedProcess(cmd, 0, readelf_out, "")
                if "-e" in cmd:
                    return subprocess.CompletedProcess(cmd, 0, addr2line_out, "")
                raise AssertionError(f"Unexpected cmd: {cmd}")

            with patch("benchmark.corpus_survey.registry.shutil.which", side_effect=lambda x: str(x)), \
                 patch("benchmark.core.config.shutil.which", side_effect=lambda x: str(x)), \
                 patch("benchmark.corpus_survey.builder.subprocess.run", side_effect=fake_run):
                check = validate_elf_pair(dbg, strip, "/mnt/d/corpus/coremark", native_cfg)

        self.assertFalse(check.ok)
        self.assertEqual(check.reason, "EMPTY_CORPUS")
        self.assertEqual(check.corpus_symbol_count, 0)

    def test_validate_elf_pair_accepts_matching_pair_and_detects_rvc_flag(self):
        from benchmark.corpus_survey.builder import validate_elf_pair

        native_cfg = {
            "toolchain": {"backend": "native"},
            "tools": {
                "gcc": "/usr/bin/riscv64-unknown-elf-gcc",
                "readelf": "/usr/bin/readelf",
                "addr2line": "/usr/bin/riscv64-unknown-elf-addr2line",
            },
        }
        # Duplicate static symbol names (`helper`) at distinct addresses + save/restore alias.
        readelf_out = (
            "Symbol table '.symtab' contains 5 entries:\n"
            "   Num:    Value  Size Type    Bind   Vis      Ndx Name\n"
            "     1: 80000000    16 FUNC    GLOBAL DEFAULT    1 _start\n"
            "     2: 80000010    16 FUNC    LOCAL  DEFAULT    1 helper\n"
            "     3: 80000020    16 FUNC    LOCAL  DEFAULT    1 helper\n"
            "     4: 80000020    16 FUNC    LOCAL  DEFAULT    1 helper_alias\n"
            "     5: 00000000     0 FUNC    GLOBAL DEFAULT  UND external_undef\n"
        )
        addr2line_out = (
            "0x80000000\n"
            "_start\n"
            "??:?\n"
            "0x80000010\n"
            "helper\n"
            "/mnt/d/corpus/coremark/core_list_join.c:42 (discriminator 1)\n"
            "0x80000020\n"
            "helper\n"
            "/mnt/d/corpus/coremark/core_state.c:99\n"
        )

        with scratch() as tmp:
            dbg = tmp / "rvc.debug.elf"
            strip = tmp / "rvc.stripped.elf"
            # Includes PF_X (5) and -fPIC PF_R|PF_W (6) segment.
            elf_bytes = self._make_elf32(
                [
                    (0x80000000, b"\x01\x00\x01\x00" * 16, 64, 5),
                    (0x80001000, b"\x10\x00\x00\x80", 4, 6),
                ],
                e_flags=0x1,
            )
            dbg.write_bytes(elf_bytes)
            strip.write_bytes(elf_bytes)

            captured_inputs = []

            def fake_run(cmd, capture_output=True, text=True, errors="replace", timeout=None, input=None):
                if "-sW" in cmd:
                    return subprocess.CompletedProcess(cmd, 0, readelf_out, "")
                if "-e" in cmd:
                    captured_inputs.append(input)
                    return subprocess.CompletedProcess(cmd, 0, addr2line_out, "")
                raise AssertionError(f"Unexpected cmd: {cmd}")

            with patch("benchmark.corpus_survey.registry.shutil.which", side_effect=lambda x: str(x)), \
                 patch("benchmark.core.config.shutil.which", side_effect=lambda x: str(x)), \
                 patch("benchmark.corpus_survey.builder.subprocess.run", side_effect=fake_run):
                check = validate_elf_pair(dbg, strip, "/mnt/d/corpus/coremark", native_cfg)

        self.assertTrue(check.ok)
        self.assertIsNone(check.reason)
        self.assertTrue(check.is_rvc)
        self.assertEqual(check.corpus_symbol_count, 2)
        self.assertEqual(len(check.load_segments), 2)
        self.assertEqual(len(check.text_sha256), 64)
        self.assertEqual(captured_inputs[0], "0x80000000\n0x80000010\n0x80000020\n")

    def test_batch1_recipes_resolve_sources(self):
        from benchmark.corpus_survey.recipes import get_recipes

        with scratch() as tmp:
            corpus = tmp / "corpus"
            # 1. embench-iot with 2 sub-benchmarks + support/beebsc.c + support/main.c + test/
            (corpus / "embench-iot" / "src" / "aha-mont64").mkdir(parents=True)
            (corpus / "embench-iot" / "src" / "aha-mont64" / "mont64.c").write_text("int benchmark(void){return 0;}\n", encoding="utf-8")
            (corpus / "embench-iot" / "src" / "aha-mont64" / "test").mkdir()
            (corpus / "embench-iot" / "src" / "aha-mont64" / "test" / "t.c").write_text("int t=0;\n", encoding="utf-8")
            (corpus / "embench-iot" / "src" / "crc32").mkdir(parents=True)
            (corpus / "embench-iot" / "src" / "crc32" / "crc_32.c").write_text("int benchmark(void){return 0;}\n", encoding="utf-8")
            (corpus / "embench-iot" / "support").mkdir(parents=True)
            (corpus / "embench-iot" / "support" / "beebsc.c").write_text("int rand_beebs(void){return 1;}\n", encoding="utf-8")
            (corpus / "embench-iot" / "support" / "main.c").write_text("int main(void){return 0;}\n", encoding="utf-8")

            # 2. coremark
            (corpus / "coremark").mkdir(parents=True)
            for name in ("core_list_join.c", "core_matrix.c", "core_state.c", "core_util.c", "core_main.c"):
                (corpus / "coremark" / name).write_text("void f(void){}\n", encoding="utf-8")

            # 3. coremqtt
            (corpus / "coremqtt" / "source" / "include").mkdir(parents=True)
            (corpus / "coremqtt" / "source" / "interface").mkdir(parents=True)
            (corpus / "coremqtt" / "source" / "core_mqtt.c").write_text("void m(void){}\n", encoding="utf-8")
            (corpus / "coremqtt" / "source" / "core_mqtt_serializer.c").write_text("void s(void){}\n", encoding="utf-8")
            (corpus / "coremqtt" / "source" / "core_mqtt_test.c").write_text("void t(void){}\n", encoding="utf-8")

            emb = get_recipes("embench-iot", corpus)
            self.assertEqual(len(emb), 2)
            self.assertEqual([r.sub_name for r in emb], ["aha-mont64", "crc32"])
            self.assertEqual([r.artifact_id for r in emb], ["embench-iot/aha-mont64", "embench-iot/crc32"])
            for r in emb:
                basenames = [Path(p).name for p in r.c_files]
                self.assertIn("beebsc.c", basenames)
                self.assertNotIn("main.c", basenames)
                self.assertNotIn("t.c", basenames)
                self.assertIn("boardsupport.h", r.generated_headers)

            cm = get_recipes("coremark", corpus)
            self.assertEqual(len(cm), 1)
            self.assertEqual(
                [Path(p).name for p in cm[0].c_files],
                ["core_list_join.c", "core_matrix.c", "core_state.c", "core_util.c"],
            )
            self.assertIn("core_portme.h", cm[0].generated_headers)

            mqtt = get_recipes("coremqtt", corpus)
            self.assertEqual(len(mqtt), 1)
            self.assertEqual(
                [Path(p).name for p in mqtt[0].c_files],
                ["core_mqtt.c", "core_mqtt_serializer.c"],
            )
            self.assertIn("MQTT_DO_NOT_USE_CUSTOM_CONFIG", mqtt[0].defines)

            with self.assertRaises(ValueError):
                get_recipes("unknown_repo", corpus)

    def test_build_cell_structured_errors_and_ar_resolution(self):
        from benchmark.core.models import BenchmarkError
        from benchmark.corpus_survey.builder import BuildRecipe, build_cell
        from benchmark.corpus_survey.registry import BuildCell

        native_cfg = {
            "toolchain": {"backend": "native"},
            "tools": {
                "gcc": "/usr/bin/riscv64-unknown-elf-gcc",
                "clang": "/usr/bin/clang",
                "readelf": "/usr/bin/readelf",
            },
        }
        cell = BuildCell("rv32imac", "gcc", "O2", False)

        with scratch() as tmp:
            corpus = tmp / "corpus"
            run_dir = tmp / "run"
            (corpus / "coremark").mkdir(parents=True)
            src = corpus / "coremark" / "core_util.c"
            src.write_text("int f(void){return 1;}\n", encoding="utf-8")

            empty_recipe = BuildRecipe("coremark", [], [], [], [], {}, "")
            empty_art = build_cell(native_cfg, empty_recipe, cell, corpus, run_dir)
            self.assertEqual(empty_art.status, "EMPTY_CORPUS")

            recipe = BuildRecipe("coremark", [str(src)], [str(corpus / "coremark")], [], [], {}, "")

            # Missing ar yields structured MISSING_TOOL status.
            with patch("benchmark.corpus_survey.builder.tool_path", return_value="/usr/bin/riscv64-unknown-elf-gcc"), \
                 patch("benchmark.corpus_survey.builder.resolve_tool", return_value=None):
                missing_ar_art = build_cell(native_cfg, recipe, cell, corpus, run_dir)
            self.assertEqual(missing_ar_art.status, "MISSING_TOOL")
            self.assertIn("ar unavailable", missing_ar_art.error or "")

            # Compile failure yields structured COMPILE_FAILED status and derives -ar from gcc prefix.
            resolved_calls = []

            def fake_resolve(cfg, name, candidates=None):
                resolved_calls.append((name, list(candidates or [])))
                return "/usr/bin/riscv64-unknown-elf-ar"

            with patch("benchmark.corpus_survey.builder.tool_path", return_value="/usr/bin/riscv64-unknown-elf-gcc"), \
                 patch("benchmark.corpus_survey.builder.resolve_tool", side_effect=fake_resolve), \
                 patch(
                     "benchmark.corpus_survey.builder.invoke",
                     side_effect=BenchmarkError("COMPILE_FAILED", "cc failed"),
                 ):
                fail_art = build_cell(native_cfg, recipe, cell, corpus, run_dir)

            self.assertEqual(fail_art.status, "COMPILE_FAILED")
            self.assertEqual(resolved_calls[0][0], "ar")
            self.assertEqual(resolved_calls[0][1][0], "/usr/bin/riscv64-unknown-elf-ar")
            self.assertTrue((run_dir / "build" / "coremark" / cell.cell_id / "entry_stub.c").is_file())

    def test_cli_build_writes_manifest_and_status_without_run_json(self):
        from benchmark.corpus_survey import cli
        from benchmark.corpus_survey.builder import BuildArtifact, BuildRecipe, ElfPairCheck
        from benchmark.core.storage import read_json

        native_cfg = {"toolchain": {"backend": "native"}}
        with scratch() as tmp:
            stdout_buf = io.StringIO()
            stderr_buf = io.StringIO()
            fake_recipe = BuildRecipe("coremark", ["a.c"], ["."], [], [], {}, "", recipe_id="coremark")

            def fake_build(cfg, recipe, cell, corpus_root, run_dir):
                return BuildArtifact(
                    repo_id=recipe.repo_id,
                    cell_id=cell.cell_id,
                    status="OK",
                    debug_elf=run_dir / f"{cell.cell_id}.debug.elf",
                    stripped_elf=run_dir / f"{cell.cell_id}.stripped.elf",
                    check=ElfPairCheck(True, None, "0" * 64, [(0x80000000, 16, 16, 5)], 3, True),
                    error=None,
                    recipe_id=recipe.recipe_id,
                )

            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value=native_cfg), \
                 patch.object(cli, "get_recipes", return_value=[fake_recipe]), \
                 patch.object(cli, "build_cell", side_effect=fake_build), \
                 redirect_stdout(stdout_buf), \
                 redirect_stderr(stderr_buf):
                rc = cli.main(["build", "--repos", "coremark", "--matrix", "pilot", "--run-id", "test-b1"])

            self.assertEqual(rc, 0)
            run_dir = tmp / "benchmark/runs/corpus-survey-test-b1"
            self.assertFalse((run_dir / "run.json").exists())
            self.assertTrue((run_dir / "build_status.jsonl").is_file())
            manifest = read_json(run_dir / "build_manifest.json")
            self.assertEqual(manifest["summary"], {"total": 6, "ok": 6, "failed": 0})
            lines = (run_dir / "build_status.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 6)

            # Invalid --configs fails with exit code 1.
            err_buf = io.StringIO()
            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value=native_cfg), \
                 redirect_stderr(err_buf):
                bad_rc = cli.main(["build", "--repos", "coremark", "--configs", "nonexistent_cell"])
            self.assertEqual(bad_rc, 1)
            self.assertIn("Unknown or out-of-scope cell_id(s)", err_buf.getvalue())

    def test_ghidra_runner_command_uses_corpus_survey_scan_and_timeout(self):
        from benchmark.corpus_survey.ghidra_runner import build_scan_command

        with scratch() as tmp:
            home = tmp / "ghidra_12.1.4_PUBLIC"
            elf = tmp / "coremark.stripped.elf"
            work_dir = tmp / "ghidra_work/coremark_1234"
            out_dir = tmp / "scan_out"
            log_prefix = out_dir / "logs/ghidra_coremark"
            cmd = build_scan_command(home, elf, work_dir, out_dir, log_prefix, analysis_timeout=180)
            joined = " ".join(cmd)
            self.assertIn("AnalyzeHeadless", joined)
            self.assertIn("-postScript CorpusSurveyScan.java", joined)
            self.assertIn("-processor RISCV:LE:32:default", joined)
            self.assertIn("-analysisTimeoutPerFile 180", joined)
            self.assertNotIn("DumpRecovery.java", joined)

    def test_ghidra_runner_maps_timeout_to_structured_status(self):
        from benchmark.core.models import BenchmarkError
        from benchmark.corpus_survey import ghidra_runner

        with scratch() as tmp:
            home = tmp / "ghidra_12.1.4_PUBLIC"
            home.mkdir()
            elf = tmp / "sample.stripped.elf"
            elf.write_bytes(b"\x7fELF")
            out_dir = tmp / "scan_out"
            cfg = {"ghidra_home": str(home), "ghidra_version": "12.1.4"}

            with patch.object(ghidra_runner, "ghidra_home", return_value=home), \
                 patch.object(
                     ghidra_runner,
                     "invoke",
                     side_effect=BenchmarkError("TIMEOUT", "ghidra timed out"),
                 ):
                outcome = ghidra_runner.scan_elf(cfg, elf, out_dir, timeout=45)

            self.assertEqual(outcome.status, "GHIDRA_TIMEOUT")
            self.assertIsNone(outcome.survey_json)
            self.assertIn("timed out", outcome.error or "")
            self.assertFalse((out_dir / "ghidra_work").exists())

            # Missing/malformed JSON after successful invoke yields GHIDRA_FAILED.
            with patch.object(ghidra_runner, "ghidra_home", return_value=home), \
                 patch.object(ghidra_runner, "invoke", return_value=""):
                missing_outcome = ghidra_runner.scan_elf(cfg, elf, out_dir, timeout=45)
            self.assertEqual(missing_outcome.status, "GHIDRA_FAILED")
            self.assertIsNone(missing_outcome.survey_json)

            bad_json = out_dir / f"{elf.name}.survey.json"

            def write_corrupt(*_args, **_kwargs):
                bad_json.write_text("{not-json", encoding="utf-8")
                return ""

            with patch.object(ghidra_runner, "ghidra_home", return_value=home), \
                 patch.object(ghidra_runner, "invoke", side_effect=write_corrupt):
                corrupt_outcome = ghidra_runner.scan_elf(cfg, elf, out_dir, timeout=45)
            self.assertEqual(corrupt_outcome.status, "GHIDRA_FAILED")
            self.assertIsNone(corrupt_outcome.survey_json)

    def test_dwarf_mapper_filters_newlib_and_crt_sites(self):
        from benchmark.corpus_survey import dwarf_mapper

        native_cfg = {
            "toolchain": {"backend": "native"},
            "tools": {"gcc": "/usr/bin/riscv64-unknown-elf-gcc", "addr2line": "/usr/bin/riscv64-unknown-elf-addr2line"},
        }
        with scratch() as tmp:
            corpus_dir = tmp / "corpus/coremark"
            corpus_dir.mkdir(parents=True)
            core_state = corpus_dir / "core_state.c"
            core_state.write_text(
                "\n".join(
                    [
                        "int step(int x) {",
                        "  switch (x) {",
                        "    case 0: return 1;",
                        "    case 1: return 2;",
                        "    default: return 0;",
                        "  }",
                        "}",
                        "int tail_cb(struct ctx *c) {",
                        "  return c->cb(1);",
                        "}",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            debug_elf = tmp / "coremark.debug.elf"
            debug_elf.write_bytes(b"\x7fELF")

            corpus_wsl = "/mnt/d/fake_workspace/.local/corpus/coremark"
            fake_a2l_out = "\n".join(
                [
                    "0x80000100",
                    "step",
                    f"{corpus_wsl}/core_state.c:2:3 (discriminator 1)",
                    "0x80000200",
                    "memset",
                    "/build/newlib/libc/machine/riscv/memset.S:45",
                    "0x80000300",
                    "_cstart",
                    "??:0",
                    "0x80000400",
                    "main",
                    "/mnt/d/fake_workspace/benchmark/runs/pilot/entry_stub.c:2",
                    "0x80000500",
                    "tail_cb",
                    f"{corpus_wsl}/core_state.c:9",
                    "0x80000600",
                    "direct_tail",
                    f"{corpus_wsl}/core_state.c:9",
                ]
            )
            sites = [
                {"site": "0x80000100", "mnemonic": "c.jr", "is_direct_auipc_jr": False},
                {"site": "0x80000200", "mnemonic": "jr", "is_direct_auipc_jr": False},
                {"site": "0x80000300", "mnemonic": "jr", "is_direct_auipc_jr": False},
                {"site": "0x80000400", "mnemonic": "jr", "is_direct_auipc_jr": False},
                {"site": "0x80000500", "mnemonic": "jr", "is_direct_auipc_jr": False},
                {"site": "0x80000600", "mnemonic": "jr", "is_direct_auipc_jr": True},
            ]

            fake_proc = MagicMock(returncode=0, stdout=fake_a2l_out, stderr="")
            with patch.object(dwarf_mapper, "tool_path", return_value="/usr/bin/riscv64-unknown-elf-gcc"), \
                 patch.object(dwarf_mapper, "_resolve_prefixed_tool", return_value="/usr/bin/riscv64-unknown-elf-addr2line"), \
                 patch.object(dwarf_mapper.subprocess, "run", return_value=fake_proc) as mock_run:
                mapped = dwarf_mapper.map_sites_with_dwarf(
                    native_cfg,
                    debug_elf,
                    sites,
                    corpus_wsl,
                    local_corpus_dir=corpus_dir,
                )

            called_cmd = mock_run.call_args.args[0]
            self.assertIn("-f", called_cmd)
            self.assertIn("-i", called_cmd)
            self.assertIn("-a", called_cmd)

            self.assertTrue(mapped[0]["is_corpus_source"])
            self.assertEqual(mapped[0]["source_file"], f"{corpus_wsl}/core_state.c")
            self.assertEqual(mapped[0]["source_line"], 2)
            self.assertEqual(mapped[0]["source_construct"], "switch")
            self.assertIn("switch (x)", mapped[0]["source_snippet"])

            self.assertFalse(mapped[1]["is_corpus_source"])
            self.assertFalse(mapped[2]["is_corpus_source"])
            self.assertEqual(mapped[2]["source_construct"], "unresolved")
            self.assertFalse(mapped[3]["is_corpus_source"])

            self.assertTrue(mapped[4]["is_corpus_source"])
            self.assertEqual(mapped[4]["source_construct"], "tail_call_fp")

            # Direct auipc+jr must NEVER be classified as tail_call_fp.
            self.assertTrue(mapped[5]["is_corpus_source"])
            self.assertEqual(mapped[5]["source_construct"], "other")

    def test_classifier_separates_tail_call_6b_from_switch(self):
        from riscv_recovery.finite_set import BlockMemory
        from benchmark.corpus_survey.classifier import classify_site

        mem = BlockMemory(rodata_blocks=[(0x10000, struct.pack("<II", 0x20000, 0x20004))])
        tail_site = {
            "site": "0x20010",
            "mnemonic": "jr",
            "is_direct_auipc_jr": False,
            "high_opcode": "BRANCHIND",
            "downgraded_to_callind": False,
            "has_jumptable_warning": False,
            "pdb_computed_jump_targets": [],
            "hf_jumptable_targets": [],
            "graph_truncated": False,
            "source_construct": "tail_call_fp",
            "graph": {
                "program": "p",
                "site": "0x20010",
                "alignment": 4,
                "root": 0,
                "nodes": [
                    {"id": 0, "size": 4, "storage": "(register, 0x28, 4)", "opcode": "INPUT"},
                ],
            },
        }
        res = classify_site(tail_site, mem, alignment=4)
        self.assertEqual(res["taxonomy_class"], "6b_tailcall")
        self.assertEqual(res["finite_set_result"]["status"], "REFUSED")
        self.assertEqual(res["ghidra_status"], "DECOMPILER_FAILED")

    def test_classifier_covers_all_8_taxonomy_classes(self):
        from riscv_recovery.finite_set import BlockMemory
        from benchmark.corpus_survey.classifier import classify_site

        mem = BlockMemory(
            rodata_blocks=[
                (0x10000, struct.pack("<IIII", 0x20000, 0x20004, 0x20008, 0x2000C)),
                (0x10010, struct.pack("<iiii", 0x100, 0x104, 0x108, 0x10C)),
            ],
            writable_blocks=[(0x30000, 0x30100)],
        )

        def make_site(nodes: list[dict], source_construct: str = "switch") -> dict:
            return {
                "site": "0x20000",
                "mnemonic": "jr",
                "is_direct_auipc_jr": False,
                "high_opcode": "CALLIND",
                "downgraded_to_callind": True,
                "has_jumptable_warning": True,
                "pdb_computed_jump_targets": [],
                "hf_jumptable_targets": [],
                "graph_truncated": False,
                "source_construct": source_construct,
                "graph": {"program": "p", "site": "0x20000", "alignment": 4, "root": 0, "nodes": nodes},
            }

        cases = {
            "0": make_site(
                [
                    {"id": 0, "size": 4, "storage": "r", "opcode": "INT_ADD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "c", "constant": str(0x20000)},
                    {"id": 2, "size": 4, "storage": "s", "opcode": "INT_SEXT", "inputs": [3]},
                    {"id": 3, "size": 4, "storage": "l", "opcode": "LOAD", "inputs": [4, 5]},
                    {"id": 4, "size": 4, "storage": "sp", "constant": "0"},
                    {"id": 5, "size": 4, "storage": "a", "opcode": "INT_ADD", "inputs": [6, 7]},
                    {"id": 6, "size": 4, "storage": "b", "constant": str(0x10010)},
                    {"id": 7, "size": 4, "storage": "sh", "opcode": "INT_LEFT", "inputs": [8, 9]},
                    {"id": 8, "size": 4, "storage": "(register, 0x28, 4)", "opcode": "INPUT"},
                    {"id": 9, "size": 4, "storage": "c2", "constant": "2"},
                ]
            ),
            "1": make_site(
                [
                    {"id": 0, "size": 4, "storage": "l", "opcode": "LOAD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "sp", "constant": "0"},
                    {"id": 2, "size": 4, "storage": "a", "opcode": "INT_ADD", "inputs": [3, 4]},
                    {"id": 3, "size": 4, "storage": "b", "constant": str(0x10000)},
                    {"id": 4, "size": 4, "storage": "sh", "opcode": "INT_LEFT", "inputs": [5, 6]},
                    {"id": 5, "size": 4, "storage": "(register, 0x28, 4)", "opcode": "INPUT"},
                    {"id": 6, "size": 4, "storage": "c2", "constant": "2"},
                ]
            ),
            "2a": make_site(
                [
                    {"id": 0, "size": 4, "storage": "r", "opcode": "INT_ADD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "m", "opcode": "MULTIEQUAL", "inputs": [3, 4]},
                    {"id": 2, "size": 4, "storage": "b", "constant": str(0x20000)},
                    {"id": 3, "size": 4, "storage": "c0", "constant": "0"},
                    {"id": 4, "size": 4, "storage": "c4", "constant": "4"},
                ]
            ),
            "2b": make_site(
                [
                    {"id": 0, "size": 4, "storage": "r", "opcode": "INT_ADD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "b", "constant": str(0x20000)},
                    {"id": 2, "size": 4, "storage": "sh", "opcode": "INT_LEFT", "inputs": [3, 4]},
                    {"id": 3, "size": 4, "storage": "(register, 0x28, 4)", "opcode": "INPUT"},
                    {"id": 4, "size": 4, "storage": "c2", "constant": "2"},
                ]
            ),
            "3": make_site(
                [
                    {"id": 0, "size": 4, "storage": "r", "opcode": "INT_ADD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "b", "constant": str(0x20000)},
                    {"id": 2, "size": 4, "storage": "s", "opcode": "INT_SEXT", "inputs": [3]},
                    {"id": 3, "size": 4, "storage": "l", "opcode": "LOAD", "inputs": [4, 5]},
                    {"id": 4, "size": 4, "storage": "sp", "constant": "0"},
                    {"id": 5, "size": 4, "storage": "p", "constant": str(0x10010)},
                ]
            ),
            "4": make_site(
                [
                    {"id": 0, "size": 4, "storage": "r", "opcode": "INT_ADD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "b", "constant": str(0x20000)},
                    {"id": 2, "size": 4, "storage": "off", "constant": "16"},
                ]
            ),
            "5": make_site(
                [
                    {"id": 0, "size": 4, "storage": "l", "opcode": "LOAD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "sp", "constant": "0"},
                    {"id": 2, "size": 4, "storage": "p", "constant": str(0x10000)},
                ]
            ),
            "6a": make_site(
                [
                    {"id": 0, "size": 4, "storage": "m", "opcode": "MULTIEQUAL", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "c0", "constant": str(0x20000)},
                    {"id": 2, "size": 4, "storage": "c1", "constant": str(0x20004)},
                ],
                source_construct="computed_goto",
            ),
            "6b_other": make_site(
                [
                    {"id": 0, "size": 4, "storage": "l", "opcode": "LOAD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "sp", "constant": "0"},
                    {"id": 2, "size": 4, "storage": "w", "constant": str(0x30000)},
                ],
                source_construct="other",
            ),
            "7": make_site(
                [
                    {"id": 0, "size": 4, "storage": "c", "constant": str(0x20000)},
                ],
                source_construct="other",
            ),
        }

        for expected_cls, site in cases.items():
            with self.subTest(expected_cls=expected_cls):
                out = classify_site(site, mem, alignment=4)
                self.assertEqual(out["taxonomy_class"], expected_cls)

        self.assertEqual(classify_site(cases["2a"], mem, 4)["finite_set_result"]["targets"], ["0x20000", "0x20004"])
        self.assertEqual(classify_site(cases["3"], mem, 4)["finite_set_result"]["targets"], ["0x20100"])
        self.assertEqual(classify_site(cases["5"], mem, 4)["finite_set_result"]["targets"], ["0x20000"])
        self.assertEqual(classify_site(cases["6b_other"], mem, 4)["finite_set_result"]["reason"], "UNSAFE_MEMORY_LOAD")

    def test_classifier_passes_explicit_block_memory_without_benchmark_discovery(self):
        from riscv_recovery.finite_set import BlockMemory
        from benchmark.corpus_survey.classifier import classify_site

        mem = BlockMemory(rodata_blocks=[(0x10000, struct.pack("<I", 0x20004))])
        site = {
            "site": "0x20000",
            "mnemonic": "jr",
            "is_direct_auipc_jr": False,
            "high_opcode": "CALLIND",
            "downgraded_to_callind": True,
            "has_jumptable_warning": True,
            "pdb_computed_jump_targets": ["0x20004"],
            "hf_jumptable_targets": [],
            "graph_truncated": False,
            "source_construct": "switch",
            "graph": {
                "program": "nonexistent_corpus_elf",
                "site": "0x20000",
                "alignment": 4,
                "root": 0,
                "nodes": [
                    {"id": 0, "size": 4, "storage": "l", "opcode": "LOAD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "sp", "constant": "0"},
                    {"id": 2, "size": 4, "storage": "p", "constant": str(0x10000)},
                ],
            },
        }
        import riscv_recovery.finite_set as finite_set_mod

        self.assertFalse(hasattr(finite_set_mod, "_discover_elf_memory"))
        out = classify_site(site, mem, alignment=4)
        self.assertEqual(out["finite_set_result"]["status"], "FINITE_UNDER_MODEL")
        self.assertEqual(out["finite_set_result"]["targets"], ["0x20004"])

    def test_classifier_guards_truncated_graph_pic_pflags6_and_auipc_jr(self):
        from riscv_recovery.finite_set import BlockMemory
        from benchmark.corpus_survey.classifier import classify_site

        mem = BlockMemory(writable_blocks=[(0x800014E8, 0x80001824)])

        # 1. Truncated/missing graph skips evaluate() (M0 Trap #6).
        trunc_site = {
            "site": "0x80000100",
            "mnemonic": "c.jr",
            "is_direct_auipc_jr": False,
            "high_opcode": "CALLIND",
            "downgraded_to_callind": True,
            "has_jumptable_warning": True,
            "pdb_computed_jump_targets": ["0x80000120"],
            "hf_jumptable_targets": [],
            "graph_truncated": True,
            "graph": {"program": "p", "site": "0x80000100", "alignment": 2, "root": 0, "nodes": []},
        }
        trunc_out = classify_site(trunc_site, mem, alignment=2)
        self.assertEqual(trunc_out["taxonomy_class"], "UNCLASSIFIED")
        self.assertEqual(trunc_out["finite_set_result"]["status"], "SKIPPED")
        self.assertEqual(trunc_out["ghidra_status"], "PARTIAL_PDB")

        # 2. Direct auipc+jr folded to CALL is class 7 and RECOVERED_CLEAN.
        auipc_site = {
            "site": "0x80000736",
            "mnemonic": "jr",
            "is_direct_auipc_jr": True,
            "high_opcode": "CALL",
            "downgraded_to_callind": False,
            "has_jumptable_warning": False,
            "pdb_computed_jump_targets": [],
            "hf_jumptable_targets": [],
            "graph_truncated": False,
            "graph": None,
        }
        auipc_out = classify_site(auipc_site, mem, alignment=2)
        self.assertEqual(auipc_out["taxonomy_class"], "7")
        self.assertEqual(auipc_out["ghidra_status"], "RECOVERED_CLEAN")
        self.assertEqual(auipc_out["finite_set_result"]["reason"], "DIRECT_AUIPC_JR")

        # 3. -fPIC p_flags==6 merged .rodata keeps C2=True via rodata_ranges and flags pic_rodata_merged_refusal.
        pic_site = {
            "site": "0x80000200",
            "mnemonic": "c.jr",
            "is_direct_auipc_jr": False,
            "high_opcode": "CALLIND",
            "downgraded_to_callind": True,
            "has_jumptable_warning": True,
            "pdb_computed_jump_targets": ["0x80000210"],
            "hf_jumptable_targets": [],
            "graph_truncated": False,
            "source_construct": "switch",
            "graph": {
                "program": "p",
                "site": "0x80000200",
                "alignment": 2,
                "root": 0,
                "nodes": [
                    {"id": 0, "size": 4, "storage": "l", "opcode": "LOAD", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "sp", "constant": "0"},
                    {"id": 2, "size": 4, "storage": "p", "constant": str(0x80001500)},
                ],
            },
        }
        pic_out = classify_site(pic_site, mem, alignment=2, rodata_ranges=[(0x800014E8, 0x800017BC)])
        self.assertEqual(pic_out["taxonomy_class"], "5")
        self.assertTrue(pic_out["pic_rodata_merged_refusal"])
        self.assertEqual(pic_out["finite_set_result"]["reason"], "UNSAFE_MEMORY_LOAD")

    def test_cli_scan_and_classify_with_resume_and_spot_check(self):
        from benchmark.corpus_survey import cli
        from benchmark.corpus_survey.ghidra_runner import ScanOutcome

        native_cfg = {"toolchain": {"backend": "native"}}
        with scratch() as tmp:
            run_dir = tmp / "benchmark/runs/corpus-survey-pilot-test"
            build_dir = run_dir / "build/coremark/rv32imac_gcc_O2"
            build_dir.mkdir(parents=True)
            dbg_elf = build_dir / "rv32imac_gcc_O2.debug.elf"
            stp_elf = build_dir / "rv32imac_gcc_O2.stripped.elf"
            minimal_elf = b"\x7fELF\x01\x01\x01" + b"\x00" * 45
            dbg_elf.write_bytes(minimal_elf)
            stp_elf.write_bytes(minimal_elf)
            manifest = {
                "schema_version": 1,
                "run_id": "pilot-test",
                "artifacts": [
                    {
                        "repo_id": "coremark",
                        "recipe_id": "coremark",
                        "artifact_id": "coremark",
                        "cell_id": "rv32imac_gcc_O2",
                        "status": "OK",
                        "debug_elf": str(dbg_elf),
                        "stripped_elf": str(stp_elf),
                        "check": {"is_rvc": True},
                        "error": None,
                    }
                ],
            }
            (run_dir / "build_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

            scan_calls = []

            def fake_scan(cfg, stripped_elf, out_dir, timeout=300):
                scan_calls.append(stripped_elf)
                out_dir.mkdir(parents=True, exist_ok=True)
                sjson = out_dir / f"{stripped_elf.name}.survey.json"
                sjson.write_text(
                    json.dumps(
                        {
                            "schema_version": 1,
                            "sites": [
                                {
                                    "site": "0x80000100",
                                    "mnemonic": "c.jr",
                                    "instr_len": 2,
                                    "is_direct_auipc_jr": False,
                                    "high_opcode": "CALLIND",
                                    "downgraded_to_callind": True,
                                    "has_jumptable_warning": True,
                                    "pdb_computed_jump_targets": [],
                                    "hf_jumptable_targets": [],
                                    "graph_truncated": False,
                                    "graph": {
                                        "program": "p",
                                        "site": "0x80000100",
                                        "alignment": 2,
                                        "root": 0,
                                        "nodes": [
                                            {"id": 0, "size": 4, "storage": "(register, 0x28, 4)", "opcode": "INPUT"}
                                        ],
                                    },
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                return ScanOutcome(stripped_elf, "OK", sjson, 0.5, None)

            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value=native_cfg), \
                 patch.object(cli, "scan_elf", side_effect=fake_scan), \
                 redirect_stdout(io.StringIO()):
                rc1 = cli.main(["scan", "--run-id", "pilot-test"])
                rc2 = cli.main(["scan", "--run-id", "pilot-test", "--resume"])

            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)
            self.assertEqual(len(scan_calls), 1)
            self.assertFalse((run_dir / "run.json").exists())

            def fake_dwarf(cfg, debug_elf, raw_sites, corpus_repo_wsl, local_corpus_dir=None):
                return [
                    {
                        **raw_sites[0],
                        "source_file": f"{corpus_repo_wsl}/core_util.c",
                        "source_line": 46,
                        "source_func": "get_seed_32",
                        "inlined_frames": [],
                        "is_corpus_source": True,
                        "source_snippet": ">    46:   switch (val) {",
                        "source_construct": "switch",
                    }
                ]

            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value=native_cfg), \
                 patch.object(cli, "map_sites_with_dwarf", side_effect=fake_dwarf), \
                 redirect_stdout(io.StringIO()):
                rc3 = cli.main(["classify", "--run-id", "pilot-test"])

            self.assertEqual(rc3, 0)
            self.assertTrue((run_dir / "sites.jsonl").is_file())
            self.assertTrue((run_dir / "spot_check_sample.md").is_file())
            spot_text = (run_dir / "spot_check_sample.md").read_text(encoding="utf-8")
            self.assertIn("DECOMPILER_FAILED", spot_text)
            self.assertIn("switch (val)", spot_text)
            self.assertIn("ghidra_disasm_missed=", spot_text)
            self.assertIn("graph_source=", spot_text)
            self.assertIn("folded_partial_slice=", spot_text)

    def test_classifier_remediation_raw_graph_taint_isolation_and_folded_partial(self):
        from riscv_recovery.finite_set import BlockMemory
        from benchmark.corpus_survey.classifier import classify_site

        mem = BlockMemory(
            rodata_blocks=[
                (0x80001800, struct.pack("<IIII", 0x80000100, 0x80000110, 0x80000120, 0x80000130)),
            ],
            writable_blocks=[(0x80002200, 0x80003000)],
        )

        # 1. RECOVERED_CLEAN uses raw_graph for (C1, C2, C3) and skips finite_set (GHIDRA_SELECTOR_REWRITTEN).
        # Also exercises INT_ADD/INT_SUB/INT_LEFT/INT_NEGATE/INT_AND raw P-code evaluation.
        clean_site = {
            "site": "0x80000592",
            "mnemonic": "jr",
            "is_direct_auipc_jr": False,
            "ghidra_disasm_missed": False,
            "high_opcode": "BRANCHIND",
            "downgraded_to_callind": False,
            "has_jumptable_warning": False,
            "pdb_computed_jump_targets": ["0x80000100", "0x80000110"],
            "hf_jumptable_targets": ["0x80000100", "0x80000110"],
            "graph_truncated": False,
            "source_construct": "switch",
            "graph": {
                "program": "p",
                "site": "0x80000592",
                "alignment": 2,
                "root": 0,
                "nodes": [{"id": 0, "size": 1, "storage": "(register, 0x28, 1)", "opcode": "INPUT"}],
            },
            "raw_graph_truncated": False,
            "raw_graph": {
                "program": "p",
                "site": "0x80000592",
                "alignment": 2,
                "root": 0,
                "nodes": [
                    {"id": 0, "size": 4, "storage": "t0", "opcode": "INT_AND", "inputs": [1, 2]},
                    {"id": 1, "size": 4, "storage": "a5", "opcode": "INT_ADD", "inputs": [3, 4]},
                    {"id": 2, "size": 4, "storage": "mask", "opcode": "INT_NEGATE", "inputs": [5]},
                    {"id": 3, "size": 4, "storage": "ld", "opcode": "LOAD", "inputs": [6, 7]},
                    {"id": 4, "size": 4, "storage": "base", "opcode": "INT_ADD", "inputs": [8, 9]},
                    {"id": 5, "size": 4, "storage": "c1", "constant": "1"},
                    {"id": 6, "size": 8, "storage": "sp", "constant": "417"},
                    {"id": 7, "size": 4, "storage": "ea", "opcode": "INT_ADD", "inputs": [10, 4]},
                    {"id": 8, "size": 4, "storage": "auipc", "opcode": "INT_ADD", "inputs": [11, 12]},
                    {"id": 9, "size": 4, "storage": "imm", "constant": str(0xFFFFF800)},
                    {"id": 10, "size": 4, "storage": "sh", "opcode": "INT_LEFT", "inputs": [13, 14]},
                    {"id": 11, "size": 4, "storage": "immU", "opcode": "INT_LEFT", "inputs": [15, 16]},
                    {"id": 12, "size": 4, "storage": "pc", "constant": str(0x80000000)},
                    {"id": 13, "size": 4, "storage": "(register, 0x28, 4)", "opcode": "INPUT"},
                    {"id": 14, "size": 4, "storage": "c2", "constant": "2"},
                    {"id": 15, "size": 4, "storage": "c2_u", "constant": "2"},
                    {"id": 16, "size": 4, "storage": "c12", "constant": "12"},
                ],
            },
        }
        clean_out = classify_site(clean_site, mem, alignment=2)
        self.assertEqual(clean_out["ghidra_status"], "RECOVERED_CLEAN")
        self.assertEqual(clean_out["classification_graph_source"], "raw_pcode")
        self.assertEqual(clean_out["taxonomy_class"], "0")
        self.assertEqual(clean_out["finite_set_result"]["status"], "SKIPPED")
        self.assertEqual(clean_out["finite_set_result"]["reason"], "GHIDRA_SELECTOR_REWRITTEN")
        self.assertFalse(clean_out["folded_partial_slice"])

        # RECOVERED_CLEAN with explicit null raw_graph must NOT classify on rewritten High P-code graph.
        clean_missing_raw = {**clean_site, "raw_graph": None, "raw_graph_truncated": False}
        clean_missing_out = classify_site(clean_missing_raw, mem, alignment=2)
        self.assertEqual(clean_missing_out["taxonomy_class"], "UNCLASSIFIED")
        self.assertEqual(clean_missing_out["classification_graph_source"], "none")
        self.assertEqual(clean_missing_out["finite_set_result"]["reason"], "GHIDRA_SELECTOR_REWRITTEN")

        # 2. Nested LOAD / INDIRECT .rodata constant taint isolation: must NOT trigger C2=True!
        nested_taint_site = {
            "site": "0x80000600",
            "mnemonic": "jr",
            "is_direct_auipc_jr": False,
            "high_opcode": "CALLIND",
            "downgraded_to_callind": True,
            "has_jumptable_warning": True,
            "pdb_computed_jump_targets": [],
            "hf_jumptable_targets": [],
            "graph_truncated": False,
            "source_construct": "other",
            "graph": {
                "program": "p",
                "site": "0x80000600",
                "alignment": 2,
                "root": 0,
                "nodes": [
                    {"id": 0, "size": 4, "storage": "w_ld", "opcode": "LOAD", "inputs": [1, 2]},
                    {"id": 1, "size": 8, "storage": "sp", "constant": "0"},
                    {"id": 2, "size": 4, "storage": "ea", "opcode": "INT_ADD", "inputs": [3, 4]},
                    {"id": 3, "size": 4, "storage": "ind", "opcode": "INDIRECT", "inputs": [5]},
                    {"id": 4, "size": 4, "storage": "data_base", "opcode": "INT_ADD", "inputs": [6, 7]},
                    {"id": 5, "size": 4, "storage": "inner_ld", "opcode": "LOAD", "inputs": [1, 8]},
                    {"id": 6, "size": 4, "storage": "lui_hi", "opcode": "INT_LEFT", "inputs": [9, 10]},
                    {"id": 7, "size": 4, "storage": "lo", "constant": str(0x400)},
                    {"id": 8, "size": 4, "storage": "ro_const", "constant": str(0x80001800)},
                    {"id": 9, "size": 4, "storage": "hi", "constant": str(0x80002)},
                    {"id": 10, "size": 4, "storage": "c12", "constant": "12"},
                ],
            },
        }
        nested_out = classify_site(nested_taint_site, mem, alignment=2, rodata_ranges=[(0x80001800, 0x80002100)])
        # Note: lui 0x80002 -> 0x80002000 overlaps rodata_ranges, while 0x80002400 is in writable .data,
        # AND inner LOAD from 0x80001800 is behind INDIRECT! Neither may falsely mark outer LOAD as .rodata!
        self.assertFalse(nested_out["stage_c2"])
        self.assertEqual(nested_out["taxonomy_class"], "2b")

        # 3. Downstream/sibling MULTIEQUAL taint when C2=True.
        sibling_phi_site = {
            "site": "0x80000700",
            "mnemonic": "jr",
            "is_direct_auipc_jr": False,
            "high_opcode": "CALLIND",
            "downgraded_to_callind": True,
            "has_jumptable_warning": True,
            "pdb_computed_jump_targets": [],
            "hf_jumptable_targets": [],
            "graph_truncated": False,
            "source_construct": "other",
            "graph": {
                "program": "p",
                "site": "0x80000700",
                "alignment": 2,
                "root": 0,
                "nodes": [
                    {"id": 0, "size": 4, "storage": "phi", "opcode": "MULTIEQUAL", "inputs": [1, 4]},
                    {"id": 1, "size": 4, "storage": "ld", "opcode": "LOAD", "inputs": [2, 3]},
                    {"id": 2, "size": 8, "storage": "sp", "constant": "0"},
                    {"id": 3, "size": 4, "storage": "ro", "constant": str(0x80001800)},
                    {"id": 4, "size": 4, "storage": "(register, 0x28, 4)", "opcode": "INPUT"},
                ],
            },
        }
        sibling_out = classify_site(sibling_phi_site, mem, alignment=2)
        self.assertTrue(sibling_out["stage_c2"])
        self.assertTrue(sibling_out["stage_c1"])
        self.assertEqual(sibling_out["taxonomy_class"], "1")

        # 4. folded_partial_slice=True on 1-target PARTIAL_PDB + ghidra_disasm_missed=True -> DECOMPILER_FAILED.
        folded_site = {
            "site": "0x80000a3a",
            "mnemonic": "jr",
            "is_direct_auipc_jr": False,
            "ghidra_disasm_missed": False,
            "high_opcode": "CALLIND",
            "downgraded_to_callind": True,
            "has_jumptable_warning": True,
            "pdb_computed_jump_targets": ["0x80000100", "0x80000110"],
            "hf_jumptable_targets": [],
            "graph_truncated": False,
            "source_construct": "switch",
            "graph": {
                "program": "p",
                "site": "0x80000a3a",
                "alignment": 2,
                "root": 0,
                "nodes": [
                    {"id": 0, "size": 4, "storage": "ld", "opcode": "LOAD", "inputs": [1, 2]},
                    {"id": 1, "size": 8, "storage": "sp", "constant": "0"},
                    {"id": 2, "size": 4, "storage": "ro", "constant": str(0x80001800)},
                ],
            },
        }
        folded_out = classify_site(folded_site, mem, alignment=2)
        self.assertEqual(folded_out["ghidra_status"], "PARTIAL_PDB")
        self.assertEqual(folded_out["finite_set_result"]["targets"], ["0x80000100"])
        self.assertTrue(folded_out["folded_partial_slice"])

        missed_site = {
            "site": "0x8000112c",
            "mnemonic": "jr",
            "is_direct_auipc_jr": False,
            "ghidra_disasm_missed": True,
            "high_opcode": "UNDISASSEMBLED",
            "downgraded_to_callind": False,
            "has_jumptable_warning": False,
            "pdb_computed_jump_targets": ["0x80000100"],
            "hf_jumptable_targets": [],
            "graph_truncated": False,
            "graph": None,
            "raw_graph_truncated": False,
            "raw_graph": clean_site["raw_graph"],
            "source_construct": "switch",
        }
        missed_out = classify_site(missed_site, mem, alignment=2)
        self.assertEqual(missed_out["ghidra_status"], "DECOMPILER_FAILED")
        self.assertEqual(missed_out["classification_graph_source"], "raw_pcode")
        self.assertEqual(missed_out["taxonomy_class"], "0")
        self.assertEqual(missed_out["finite_set_result"]["reason"], "GRAPH_TRUNCATED_OR_MISSING")

    def test_dwarf_mapper_tautology_inlined_switch_and_multiframe(self):
        from benchmark.corpus_survey import dwarf_mapper

        c_lines = [
            "int f(int x) {",                      # 1
            "  switch (x) {",                      # 2
            "    case 0: return 1;",               # 3
            "    case 1: return helper_fn(x);",      # 4
            "    case 2:",                         # 5
            "      do_something();",               # 6
            "      return helper_fn(x);",          # 7 (4 lines below case, inside switch braces)
            "    default: return 0;",              # 8
            "  }",                                 # 9
            "}",                                   # 10
            "void g(void (*fp)(void)) {",          # 11
            "  fp();",                             # 12 (fp() after closed switch -> must be 'other')
            "}",                                   # 13
            "static inline int nextMarker(void) {",# 14
            "  while (1) {",                       # 15
            "    break;",                          # 16
            "  }",                                 # 17
            "}",                                   # 18
            "int processMarkers(int c) {",         # 19
            "  int m = nextMarker();",             # 20
            "  switch (c) {",                      # 21
            "    case 1: return m;",               # 22
            "  }",                                 # 23
            "  return 0;",                         # 24
            "}",                                   # 25
        ]
        # Case 1: fp() after closed switch f() -> must NOT match f's switch!
        self.assertEqual(
            dwarf_mapper._detect_source_construct(c_lines, 12, True, "a.c", False, source_func="g"),
            "other",
        )
        # Case 2: return helper_fn(x) inside switch case 2 -> must be 'switch', NOT 'tail_call_fp'!
        self.assertEqual(
            dwarf_mapper._detect_source_construct(c_lines, 7, True, "a.c", False, source_func="f"),
            "switch",
        )
        # Case 3: Clang-inlined nextMarker() closing brace at line 17 attributed to processMarkers switch at line 21!
        self.assertEqual(
            dwarf_mapper._detect_source_construct(c_lines, 17, True, "a.c", False, source_func="processMarkers"),
            "switch",
        )

        # Multi-frame -f -i -a parsing: non-corpus outer frame falls back to corpus inner frame ONLY when outer file is None,
        # whereas known non-corpus file (/usr/...) stays non-corpus.
        corpus_wsl = "/mnt/d/fake_workspace/.local/corpus/coremark"
        multi_out = "\n".join(
            [
                "0x80000100",
                "inlined_unknown",
                "??:0",
                "processMarkers",
                f"{corpus_wsl}/libpicojpeg.c:17 (discriminator 2)",
                "0x80000200",
                "libc_wrapper",
                "/usr/riscv64-unknown-elf/include/string.h:10",
                "corpus_caller",
                f"{corpus_wsl}/core_util.c:5",
            ]
        )
        parsed = dwarf_mapper._parse_addr2line_frames(multi_out, corpus_wsl)
        p1 = dwarf_mapper._select_primary_frame(parsed[0x80000100])
        self.assertIsNotNone(p1)
        self.assertTrue(p1["is_corpus_source"])
        self.assertEqual(p1["function"], "processMarkers")
        p2 = dwarf_mapper._select_primary_frame(parsed[0x80000200])
        self.assertIsNotNone(p2)
        self.assertFalse(p2["is_corpus_source"])

    def test_dwarf_mapper_single_line_closed_switch_before_fp_returns_other(self):
        from benchmark.corpus_survey import dwarf_mapper

        lines = [
            "void f(int x) { switch (x) { case 0: break; } }",
            "void g(void (*fp)(void)) {",
            "  fp();",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(lines, 3, True, "a.c", False, source_func="g"),
            "other",
        )
        # Single-line switch on the target line itself remains 'switch'.
        self.assertEqual(
            dwarf_mapper._detect_source_construct(lines, 1, True, "a.c", False, source_func="f"),
            "switch",
        )

    def test_dwarf_mapper_closed_switch_followed_by_if_block_returns_other(self):
        from benchmark.corpus_survey import dwarf_mapper

        lines = [
            "void f(int x, void (*fp)(void)) {",
            "  switch (x) {",
            "    case 0: break;",
            "  }",
            "  if (x > 10) {",
            "    fp();",
            "  }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(lines, 6, True, "a.c", False, source_func="f"),
            "other",
        )
        # Nested if inside an open switch remains 'switch'.
        nested = [
            "void f(int x, int y) {",
            "  switch (x) {",
            "    case 0:",
            "      if (y) {",
            "        do_a();",
            "      }",
            "      break;",
            "    case 1:",
            "      do_b();",
            "      break;",
            "  }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(nested, 9, True, "a.c", False, source_func="f"),
            "switch",
        )

    def test_dwarf_mapper_return_helper_after_closed_switch_returns_tail_call_fp(self):
        from benchmark.corpus_survey import dwarf_mapper

        lines = [
            "int f(int x) {",
            "  switch (x) {",
            "    case 0: break;",
            "  }",
            "  return helper();",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(lines, 5, True, "a.c", False, source_func="f"),
            "tail_call_fp",
        )
        # return helper() inside an open switch case remains 'switch'.
        inside_case = [
            "int f(int x) {",
            "  switch (x) {",
            "    case 0:",
            "      return helper();",
            "  }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(inside_case, 4, True, "a.c", False, source_func="f"),
            "switch",
        )

    def test_dwarf_mapper_downward_cross_function_and_forward_decl_isolation(self):
        from benchmark.corpus_survey import dwarf_mapper

        single_line_g = [
            "void g(void (*fp)(void)) { fp(); }",
            "void h(int x) {",
            "  switch (x) { case 0: break; }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(single_line_g, 1, True, "a.c", False, source_func="g"),
            "other",
        )

        indented_close = [
            "void g(void (*fp)(void)) {",
            "  fp();",
            "  }",
            "void h(int x) {",
            "  switch (x) { case 0: break; }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(indented_close, 2, True, "a.c", False, source_func="g"),
            "other",
        )

        forward_decl = [
            "void helper(void (*fp)(void)) {",
            "  fp();",
            "}",
            "int processMarkers(int c);",
            "int unrelated(int x) {",
            "  switch (x) { case 0: break; }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                forward_decl, 2, True, "a.c", False, source_func="processMarkers"
            ),
            "other",
        )

    def test_dwarf_mapper_fp_param_declarations_vs_real_indirect_calls(self):
        from benchmark.corpus_survey import dwarf_mapper

        # Multi-line typed FP parameters and GNU/Allman headers must not trigger tail_call_fp.
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void g(int a,", "    void (*cb)(int)) { cb(); }"],
                2,
                True,
                "a.c",
                False,
                source_func="g",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                [
                    "void g(int a,",
                    "    void (*cb)(int)) {",
                    "  switch (a) {",
                    "    case 0: break;",
                    "  }",
                    "}",
                ],
                2,
                True,
                "a.c",
                False,
                source_func="g",
            ),
            "switch",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                [
                    "int mbedtls_foo(int (*f_rng)(void *, unsigned char *, size_t),",
                    "                int x)",
                    "{",
                    "  switch (x) { case 0: break; }",
                    "}",
                ],
                1,
                True,
                "a.c",
                False,
                source_func="mbedtls_foo",
            ),
            "switch",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void register_and_run(int (*cb)(int x))", "{", "    if (cb) return;", "}"],
                1,
                True,
                "a.c",
                False,
                source_func="register_and_run",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                [
                    "void dispatch(int mode, int (*cb)(int))",
                    "{",
                    "    switch (mode) {",
                    "        case 0: break;",
                    "    }",
                    "}",
                ],
                1,
                True,
                "a.c",
                False,
                source_func="dispatch",
            ),
            "switch",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void) {", "  void (*fp)(int) = get_cb();", "}"],
                2,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "other",
        )

        # Real indirect calls & tail calls remain tail_call_fp.
        positive_cases = [
            (["int g(int (*fp)(void)) { return (*fp)(); }"], 1, "g"),
            (["int g(int (*fn_ptr)(void)) { return fn_ptr(); }"], 1, "g"),
            (["void g(void (*fp)(void)) { (*fp)(); }"], 1, "g"),
            (["int g(int a,", "    int (*cb)(void)) { return cb(); }"], 2, "g"),
            (["int g(int a,", "    int (*cb)(void))", "{ return cb(); }"], 2, "g"),
            (["void f(struct ops *o, int x) {", "  o->cb(x);", "}"], 2, "f"),
            (["void f(fn_t *tbl, int i, int x) {", "  (*tbl[i])(x);", "}"], 2, "f"),
            (["void f(fn_t *tbl, int i, int x) {", "  tbl[i](x);", "}"], 2, "f"),
            (
                [
                    "int f(int op, struct ops *ops) {",
                    "  switch (op) {",
                    "    case 1:",
                    "      return ops->handle(op);",
                    "  }",
                    "}",
                ],
                4,
                "f",
            ),
        ]
        for lines, ln, fn in positive_cases:
            with self.subTest(lines=lines):
                self.assertEqual(
                    dwarf_mapper._detect_source_construct(lines, ln, True, "a.c", False, source_func=fn),
                    "tail_call_fp",
                )

    def test_dwarf_mapper_comments_strings_and_computed_goto_boundaries(self):
        from benchmark.corpus_survey import dwarf_mapper

        # Comments & string/char literals never trigger false positives.
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void (*fp)(void)) {", "  // goto *table[idx];", "  fp();", "}"],
                3,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void helper(int (*fp)(void)) {", "    /* goto *disptab[op]; */", "    int x = 1;", "}"],
                3,
                True,
                "a.c",
                False,
                source_func="helper",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void) {", "  do_work(); // return o->cb();", "}"],
                2,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void) {", '  const char *p = "o->cb()";', "}"],
                2,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void (*fp)(void)) {", "  /*", "    switch (x) {", "  */", "  fp();", "}"],
                5,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "other",
        )
        # Char literal inside switch still preserves switch detection.
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["int f(int c) {", "  switch (c) {", "    case ':':", "      return 1;", "  }", "}"],
                4,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "switch",
        )

        # Computed goto precedence & function-boundary bleed isolation.
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void **table, int idx) { goto *table[idx]; }", "void g(void (*fp)(void)) {", "  fp();", "}"],
                3,
                True,
                "a.c",
                False,
                source_func="g",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void **t, int i, int x) {", "  if (i >= 0) goto *t[i];", "  switch (x) { case 0: break; }", "}"],
                3,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "switch",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void **t, int i) {", "  goto *t[i];", "}"],
                2,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "computed_goto",
        )

    def test_dwarf_mapper_nested_switch_same_line_close_allman_and_attributes(self):
        from benchmark.corpus_survey import dwarf_mapper

        # Nested outer switch remains visible after closed inner switch.
        nested_sw = [
            "int eval(int a, int b) {",
            "    switch (a) {",
            "        case 0:",
            "            switch (b) { case 1: return 10; }",
            "            break;",
            "        case 2:",
            "            return 20;",
            "    }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(nested_sw, 6, True, "a.c", False, source_func="eval"),
            "switch",
        )

        # Leading '} if (y) { fp(); }' exits switch, whereas trailing 'case 1: x = 2; }' stays inside switch.
        same_line_exit = [
            "void f(int x, int y, void (*fp)(void)) {",
            "  switch (x) {",
            "    case 0: break;",
            "  } if (y) { fp(); }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(same_line_exit, 4, True, "a.c", False, source_func="f"),
            "other",
        )
        trailing_close = [
            "int f(int x) {",
            "    switch (x) {",
            "        case 0: return 1;",
            "        case 1: x = 2; }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(trailing_close, 4, True, "a.c", False, source_func="f"),
            "switch",
        )

        # Indented Allman function downward close does not bleed into following function's switch.
        allman_indented = [
            "  static void f(int x)",
            "  {",
            "      return;",
            "  }",
            "  static void g(int y)",
            "  {",
            "      switch (y) { case 0: break; }",
            "  }",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(allman_indented, 1, True, "a.c", False, source_func="f"),
            "other",
        )
        allman_mixed = [
            "void g(void (*fp)(void))",
            "  {",
            "    fp();",
            "  }",
            "void h(int x) {",
            "  switch (x) { case 0: break; }",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(allman_mixed, 1, True, "a.c", False, source_func="g"),
            "other",
        )

        # __attribute__((always_inline)) on source_func header still resolves downstream switch.
        attr_fn = [
            "void caller(void) {",
            "  foo(1);",
            "}",
            "__attribute__((always_inline)) static inline int foo(int x) {",
            "  switch (x) { case 0: return 1; }",
            "  return 0;",
            "}",
        ]
        self.assertEqual(
            dwarf_mapper._detect_source_construct(attr_fn, 2, True, "a.c", False, source_func="foo"),
            "switch",
        )

    def test_cli_run_batch_resume_subset_preserves_other_repos(self):
        from benchmark.corpus_survey import cli
        from benchmark.corpus_survey.builder import BuildArtifact, BuildRecipe, ElfPairCheck
        from benchmark.corpus_survey.ghidra_runner import ScanOutcome
        from benchmark.core.storage import read_json

        native_cfg = {"toolchain": {"backend": "native"}}
        with scratch() as tmp:
            corpus = tmp / ".local/corpus"
            (corpus / "coremark").mkdir(parents=True)
            (corpus / "coremqtt").mkdir(parents=True)
            minimal_elf = self._make_elf32([(0x80000000, b"\x13\x00\x00\x00" * 4, 16, 5)], e_flags=1)

            def fake_get_recipes(repo_id, corpus_root):
                return [BuildRecipe(repo_id, ["a.c"], ["."], [], [], {}, "", recipe_id=repo_id)]

            def fake_build(cfg, recipe, cell, corpus_root, run_dir):
                out_dir = run_dir / "build" / recipe.repo_id / cell.cell_id
                out_dir.mkdir(parents=True, exist_ok=True)
                dbg = out_dir / f"{cell.cell_id}.debug.elf"
                stp = out_dir / f"{cell.cell_id}.stripped.elf"
                dbg.write_bytes(minimal_elf)
                stp.write_bytes(minimal_elf)
                return BuildArtifact(
                    repo_id=recipe.repo_id,
                    cell_id=cell.cell_id,
                    status="OK",
                    debug_elf=dbg,
                    stripped_elf=stp,
                    check=ElfPairCheck(True, None, "0" * 64, [(0x80000000, 16, 16, 5)], 1, True),
                    error=None,
                    recipe_id=recipe.recipe_id,
                )

            def fake_scan(cfg, stripped_elf, out_dir, timeout=300):
                out_dir.mkdir(parents=True, exist_ok=True)
                sjson = out_dir / f"{stripped_elf.name}.survey.json"
                sjson.write_text(
                    json.dumps(
                        {
                            "schema_version": 1,
                            "sites": [
                                {
                                    "site": "0x80000010",
                                    "mnemonic": "jr",
                                    "instr_len": 4,
                                    "is_direct_auipc_jr": True,
                                    "ghidra_disasm_missed": False,
                                    "high_opcode": "CALL",
                                    "downgraded_to_callind": False,
                                    "has_jumptable_warning": False,
                                    "pdb_computed_jump_targets": [],
                                    "hf_jumptable_targets": [],
                                    "graph_truncated": False,
                                    "graph": None,
                                    "raw_graph_truncated": False,
                                    "raw_graph": None,
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                return ScanOutcome(stripped_elf, "OK", sjson, 0.1, None)

            def fake_dwarf(cfg, debug_elf, raw_sites, corpus_repo_wsl, local_corpus_dir=None):
                return [
                    {
                        **raw_sites[0],
                        "source_file": f"{corpus_repo_wsl}/src.c",
                        "source_line": 10,
                        "source_func": "fn",
                        "inlined_frames": [],
                        "is_corpus_source": True,
                        "source_snippet": "",
                        "source_construct": "other",
                    }
                ]

            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value=native_cfg), \
                 patch.object(cli, "get_recipes", side_effect=fake_get_recipes), \
                 patch.object(cli, "build_cell", side_effect=fake_build), \
                 patch.object(cli, "scan_elf", side_effect=fake_scan), \
                 patch.object(cli, "map_sites_with_dwarf", side_effect=fake_dwarf), \
                 redirect_stdout(io.StringIO()):
                rc1 = cli.main(
                    [
                        "run-batch",
                        "--repos",
                        "coremark,coremqtt",
                        "--configs",
                        "rv32imac_gcc_O2",
                        "--run-id",
                        "resume-merge",
                    ]
                )
                rc2 = cli.main(
                    [
                        "run-batch",
                        "--repos",
                        "coremark",
                        "--configs",
                        "rv32imac_gcc_O2",
                        "--run-id",
                        "resume-merge",
                        "--resume",
                    ]
                )

            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)
            run_dir = tmp / "benchmark/runs/corpus-survey-resume-merge"
            manifest = read_json(run_dir / "build_manifest.json")
            self.assertEqual(manifest["summary"]["total"], 2)
            self.assertEqual({a["repo_id"] for a in manifest["artifacts"]}, {"coremark", "coremqtt"})
            self.assertEqual(set(manifest["repos"]), {"coremark", "coremqtt"})
            scan_rows = [json.loads(line) for line in (run_dir / "scan_status.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual({r["repo_id"] for r in scan_rows}, {"coremark", "coremqtt"})
            site_rows = [json.loads(line) for line in (run_dir / "sites.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual({r["repo_id"] for r in site_rows}, {"coremark", "coremqtt"})

    def test_dwarf_mapper_m4_hardening_items(self):
        from riscv_recovery.finite_set import BlockMemory
        from benchmark.corpus_survey import classifier, dwarf_mapper

        # Item 1: Preprocessor lines (#ifdef/#endif/continued #if) skipped in prev_ctx.
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(struct ctx *ctx, int x) {", "#ifdef USE_FAST", "  (*ctx->fn)(x);", "#endif", "}"],
                3,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "tail_call_fp",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                [
                    "void f(struct ctx *ctx, int x) {",
                    "#if defined(A) \\",
                    "    && defined(B)",
                    "  (*ctx->fn)(x);",
                    "#endif",
                    "}",
                ],
                4,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "tail_call_fp",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["static void", "#ifdef FOO", "#endif", "(*fp)(int);"],
                4,
                True,
                "a.c",
                False,
                source_func="fp",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["int f(struct ctx *ctx, int x) {", "  return", "#ifdef FOO", "  (*ctx->fn)(x);", "#endif", "}"],
                4,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "tail_call_fp",
        )

        # Item 2: Multi-dimensional array calls & indexed struct member calls.
        for lines, ln in (
            (["void f(fn_t **tbl, int i, int j, int x) {", "  tbl[i][j](x);", "}"], 2),
            (["void f(fn_t ***tbl, int i, int j, int k, int x) {", "  tbl[i][j][k](x);", "}"], 2),
            (["void f(struct ops *arr, int i, int x) {", "  arr[i]->cb(x);", "}"], 2),
            (["void f(struct ops *obj, int i, int j, int x) {", "  obj->tbl[i][j](x);", "}"], 2),
        ):
            with self.subTest(lines=lines):
                self.assertEqual(
                    dwarf_mapper._detect_source_construct(lines, ln, True, "a.c", False, source_func="f"),
                    "tail_call_fp",
                )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void (*tbl[2][2])(int);"],
                1,
                True,
                "a.c",
                False,
                source_func="tbl",
            ),
            "other",
        )

        # Item 3: _starts_func_def_header checks _CASE_RE only before '{'.
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                [
                    "int proto(int c);",
                    "void h(int x) { switch (x) { case 0: break; } }",
                ],
                1,
                True,
                "a.c",
                False,
                source_func="proto",
            ),
            "other",
        )
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                [
                    "int f(int x) {",
                    "  switch (x) {",
                    "    case 0: { return 1; }",
                    "  }",
                    "}",
                ],
                3,
                True,
                "a.c",
                False,
                source_func="f",
            ),
            "switch",
        )

        # Item 4: Cast-style indirect calls & strict is_direct_auipc_jr Class '7' isolation.
        cast_positives = [
            (["typedef int (*fn_t)(int);", "int f(void *p, int x) { return ((fn_t)p)(x); }"], 2),
            (["void f(void *p, int x) { ((fn_t)p)(x); }"], 1),
            (["void f(void *p, int x) { ((void (*)(int))p)(x); }"], 1),
            (["void f(void *p, int x) { (*(fn_t)p)(x); }"], 1),
            (["void f(void *p, int x) { (*((fn_t)p))(x); }"], 1),
            (["void f(char *a, int x) { ((void (*)(int))(a + 4))(x); }"], 1),
            (["void f(int c, void *p, int x) {", "  if (c) { ((fn_t)p)(x); return; }", "}"], 2),
        ]
        for lines, ln in cast_positives:
            with self.subTest(cast_pos=lines):
                self.assertEqual(
                    dwarf_mapper._detect_source_construct(lines, ln, True, "a.c", False, source_func="f"),
                    "tail_call_fp",
                )

        cast_negatives = [
            (["void f(void *p) {", "  fn_t q = (fn_t)p;", "}"], 2),
            (["void f(char *a) {", "  void (*q)(int) = (void (*)(int))(a + 4);", "}"], 2),
            (["void f(void *p) {", "  ((fn_t)p);", "}"], 2),
            (["int (*(*cb)(int))(int);"], 1),
        ]
        for lines, ln in cast_negatives:
            with self.subTest(cast_neg=lines):
                self.assertEqual(
                    dwarf_mapper._detect_source_construct(lines, ln, True, "a.c", False, source_func="f"),
                    "other",
                )

        # Verify is_direct_auipc_jr remains strictly Class '7' even on cast-style line.
        self.assertEqual(
            dwarf_mapper._detect_source_construct(
                ["void f(void *p, int x) { ((fn_t)p)(x); }"],
                1,
                True,
                "a.c",
                True,
                source_func="f",
            ),
            "other",
        )
        mem = BlockMemory(rodata_blocks=[], writable_blocks=[])
        direct_cls = classifier.classify_site(
            {
                "site": "0x80000100",
                "mnemonic": "jr",
                "is_direct_auipc_jr": True,
                "high_opcode": "CALL",
                "source_construct": "tail_call_fp",
            },
            mem,
            alignment=2,
        )
        self.assertEqual(direct_cls["taxonomy_class"], "7")
        cast_cls = classifier.classify_site(
            {
                "site": "0x80000104",
                "mnemonic": "c.jr",
                "is_direct_auipc_jr": False,
                "high_opcode": "CALLIND",
                "downgraded_to_callind": True,
                "source_construct": "tail_call_fp",
                "graph": {
                    "program": "p",
                    "site": "0x80000104",
                    "alignment": 2,
                    "root": 0,
                    "nodes": [{"id": 0, "size": 4, "storage": "(register, 0x28, 4)", "opcode": "INPUT"}],
                },
            },
            mem,
            alignment=2,
        )
        self.assertEqual(cast_cls["taxonomy_class"], "6b_tailcall")

    def test_batch2_recipes_include_lua_dual_modes_and_fallback_mongoose(self):
        from benchmark.corpus_survey.recipes import get_recipes

        with scratch() as tmp:
            corpus = tmp / "corpus"

            # zlib
            (corpus / "zlib" / "test").mkdir(parents=True)
            for name in ("adler32.c", "inflate.c", "gzlib.c", "gzread.c"):
                (corpus / "zlib" / name).write_text("int z(void){return 0;}\n", encoding="utf-8")
            (corpus / "zlib" / "test" / "example.c").write_text("int main(void){return 0;}\n", encoding="utf-8")

            # picohttpparser
            (corpus / "picohttpparser").mkdir(parents=True)
            for name in ("picohttpparser.c", "bench.c", "test.c"):
                (corpus / "picohttpparser" / name).write_text("int p(void){return 0;}\n", encoding="utf-8")

            # lua shared directory
            (corpus / "lua").mkdir(parents=True)
            for name in ("lapi.c", "lvm.c", "lua.c", "luac.c", "onelua.c", "ltests.c", "loslib.c", "liolib.c", "loadlib.c", "linit.c"):
                (corpus / "lua" / name).write_text("int l(void){return 0;}\n", encoding="utf-8")

            # freertos_kernel
            (corpus / "freertos_kernel" / "include").mkdir(parents=True)
            (corpus / "freertos_kernel" / "portable" / "GCC" / "RISC-V" / "chip_specific_extensions" / "RV32I_CLINT_no_extensions").mkdir(parents=True)
            (corpus / "freertos_kernel" / "portable" / "MemMang").mkdir(parents=True)
            for name in ("tasks.c", "queue.c", "list.c", "timers.c", "event_groups.c", "stream_buffer.c"):
                (corpus / "freertos_kernel" / name).write_text("void f(void){}\n", encoding="utf-8")
            (corpus / "freertos_kernel" / "portable" / "GCC" / "RISC-V" / "port.c").write_text("void p(void){}\n", encoding="utf-8")
            (corpus / "freertos_kernel" / "portable" / "MemMang" / "heap_4.c").write_text("void *pvPortMalloc(unsigned s){return 0;}\n", encoding="utf-8")

            # mbedtls
            (corpus / "mbedtls" / "library").mkdir(parents=True)
            (corpus / "mbedtls" / "include" / "mbedtls").mkdir(parents=True)
            for name in ("ssl_tls.c", "x509.c", "net_sockets.c", "timing.c"):
                (corpus / "mbedtls" / "library" / name).write_text("int m(void){return 0;}\n", encoding="utf-8")

            # mongoose fallback
            (corpus / "mongoose").mkdir(parents=True)
            (corpus / "mongoose" / "mongoose.c").write_text("void mg_mgr_init(void){}\n", encoding="utf-8")

            z = get_recipes("zlib", corpus)
            self.assertEqual([Path(p).name for p in z[0].c_files], ["adler32.c", "inflate.c"])

            pico = get_recipes("picohttpparser", corpus)
            self.assertEqual([Path(p).name for p in pico[0].c_files], ["picohttpparser.c"])

            l_sw = get_recipes("lua_switch", corpus)
            l_jt = get_recipes("lua_jumptable", corpus)
            self.assertEqual(l_sw[0].artifact_id, "lua_switch")
            self.assertEqual(l_jt[0].artifact_id, "lua_jumptable")
            self.assertEqual([Path(p).name for p in l_sw[0].c_files], ["lapi.c", "lvm.c"])
            self.assertEqual(l_sw[0].defines, ["LUA_USE_JUMPTABLE=0"])
            self.assertEqual(l_jt[0].defines, ["LUA_USE_JUMPTABLE=1"])

            fr = get_recipes("freertos_kernel", corpus)
            fr_names = [Path(p).name for p in fr[0].c_files]
            self.assertIn("tasks.c", fr_names)
            self.assertIn("port.c", fr_names)
            self.assertIn("heap_4.c", fr_names)
            self.assertIn("FreeRTOSConfig.h", fr[0].generated_headers)
            self.assertIn("xPortStartFirstTask", fr[0].extra_stub_c)

            mb = get_recipes("mbedtls", corpus)
            self.assertEqual([Path(p).name for p in mb[0].c_files], ["ssl_tls.c", "x509.c"])
            self.assertIn("mbedtls_config.h", mb[0].generated_headers)
            self.assertIn("mbedtls/mbedtls_config.h", mb[0].generated_headers)

            mg = get_recipes("mongoose", corpus)
            self.assertEqual([Path(p).name for p in mg[0].c_files], ["mongoose.c"])
            self.assertIn("MG_ARCH=MG_ARCH_NEWLIB", mg[0].defines)
            self.assertIn("gettimeofday", mg[0].extra_stub_c)

    def test_cli_resume_skips_completed_cells(self):
        from benchmark.corpus_survey import cli
        from benchmark.corpus_survey.builder import BuildArtifact, BuildRecipe, ElfPairCheck
        from benchmark.corpus_survey.ghidra_runner import ScanOutcome
        from benchmark.core.storage import read_json

        native_cfg = {"toolchain": {"backend": "native"}}
        with scratch() as tmp:
            minimal_elf = self._make_elf32([(0x80000000, b"\x13\x00\x00\x00" * 4, 16, 5)], e_flags=1)
            fail_once = {"coremqtt": True}
            build_calls = []
            scan_calls = []
            dwarf_calls = []

            def fake_get_recipes(repo_id, corpus_root):
                return [BuildRecipe(repo_id, ["a.c"], ["."], [], [], {}, "", recipe_id=repo_id)]

            def fake_build(cfg, recipe, cell, corpus_root, run_dir):
                build_calls.append((recipe.repo_id, cell.cell_id))
                if recipe.repo_id == "coremqtt" and fail_once["coremqtt"]:
                    fail_once["coremqtt"] = False
                    return BuildArtifact(recipe.repo_id, cell.cell_id, "COMPILE_FAILED", None, None, None, "err", recipe_id=recipe.recipe_id)
                out_dir = run_dir / "build" / recipe.repo_id / cell.cell_id
                out_dir.mkdir(parents=True, exist_ok=True)
                dbg = out_dir / f"{cell.cell_id}.debug.elf"
                stp = out_dir / f"{cell.cell_id}.stripped.elf"
                dbg.write_bytes(minimal_elf)
                stp.write_bytes(minimal_elf)
                return BuildArtifact(
                    repo_id=recipe.repo_id,
                    cell_id=cell.cell_id,
                    status="OK",
                    debug_elf=dbg,
                    stripped_elf=stp,
                    check=ElfPairCheck(True, None, f"sha_{recipe.repo_id}", [(0x80000000, 16, 16, 5)], 1, True),
                    error=None,
                    recipe_id=recipe.recipe_id,
                )

            def fake_scan(cfg, stripped_elf, out_dir, timeout=300):
                scan_calls.append(stripped_elf.parent.parent.name)
                out_dir.mkdir(parents=True, exist_ok=True)
                sjson = out_dir / f"{stripped_elf.name}.survey.json"
                sjson.write_text(
                    json.dumps(
                        {
                            "schema_version": 1,
                            "sites": [
                                {
                                    "site": "0x80000010",
                                    "mnemonic": "jr",
                                    "instr_len": 4,
                                    "is_direct_auipc_jr": True,
                                    "ghidra_disasm_missed": False,
                                    "high_opcode": "CALL",
                                    "downgraded_to_callind": False,
                                    "has_jumptable_warning": False,
                                    "pdb_computed_jump_targets": [],
                                    "hf_jumptable_targets": [],
                                    "graph_truncated": False,
                                    "graph": None,
                                    "raw_graph_truncated": False,
                                    "raw_graph": None,
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                return ScanOutcome(stripped_elf, "OK", sjson, 0.1, None)

            def fake_dwarf(cfg, debug_elf, raw_sites, corpus_repo_wsl, local_corpus_dir=None):
                dwarf_calls.append(debug_elf.parent.parent.name)
                return [
                    {
                        **raw_sites[0],
                        "source_file": f"{corpus_repo_wsl}/src.c",
                        "source_line": 10,
                        "source_func": "fn",
                        "inlined_frames": [],
                        "is_corpus_source": True,
                        "source_snippet": "",
                        "source_construct": "other",
                    }
                ]

            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value=native_cfg), \
                 patch.object(cli, "get_recipes", side_effect=fake_get_recipes), \
                 patch.object(cli, "build_cell", side_effect=fake_build), \
                 patch.object(cli, "scan_elf", side_effect=fake_scan), \
                 patch.object(cli, "map_sites_with_dwarf", side_effect=fake_dwarf), \
                 redirect_stdout(io.StringIO()):
                rc1 = cli.main(
                    ["run-batch", "--repos", "coremark,coremqtt", "--configs", "rv32imac_gcc_O2", "--run-id", "skip-test"]
                )
                self.assertEqual(rc1, 1)
                self.assertEqual(build_calls, [("coremark", "rv32imac_gcc_O2"), ("coremqtt", "rv32imac_gcc_O2")])
                self.assertEqual(scan_calls, ["coremark"])
                self.assertEqual(dwarf_calls, ["coremark"])

                rc2 = cli.main(
                    ["run-batch", "--repos", "coremark,coremqtt", "--configs", "rv32imac_gcc_O2", "--run-id", "skip-test", "--resume"]
                )
                self.assertEqual(rc2, 0)
                self.assertEqual(build_calls.count(("coremark", "rv32imac_gcc_O2")), 1)
                self.assertEqual(build_calls.count(("coremqtt", "rv32imac_gcc_O2")), 2)
                self.assertEqual(scan_calls, ["coremark", "coremqtt"])
                self.assertEqual(dwarf_calls, ["coremark", "coremqtt"])

            run_dir = tmp / "benchmark/runs/corpus-survey-skip-test"
            manifest = read_json(run_dir / "build_manifest.json")
            self.assertEqual(manifest["summary"], {"total": 2, "ok": 2, "failed": 0})
            site_rows = [json.loads(line) for line in (run_dir / "sites.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual({r["repo_id"] for r in site_rows}, {"coremark", "coremqtt"})
            self.assertTrue((run_dir / "classify_status.jsonl").is_file())

    def test_cli_partial_resume_preserves_full_matrix_and_stale_manifest_overlay(self):
        from benchmark.corpus_survey import cli
        from benchmark.corpus_survey.builder import BuildArtifact, BuildRecipe, ElfPairCheck
        from benchmark.corpus_survey.ghidra_runner import ScanOutcome
        from benchmark.core.storage import read_json

        native_cfg = {"toolchain": {"backend": "native"}}
        with scratch() as tmp:
            minimal_elf = self._make_elf32([(0x80000000, b"\x13\x00\x00\x00" * 4, 16, 5)], e_flags=1)

            def fake_get_recipes(repo_id, corpus_root):
                return [BuildRecipe(repo_id, ["a.c"], ["."], [], [], {}, "", recipe_id=repo_id)]

            def fake_build(cfg, recipe, cell, corpus_root, run_dir):
                out_dir = run_dir / "build" / recipe.repo_id / cell.cell_id
                out_dir.mkdir(parents=True, exist_ok=True)
                dbg = out_dir / f"{cell.cell_id}.debug.elf"
                stp = out_dir / f"{cell.cell_id}.stripped.elf"
                dbg.write_bytes(minimal_elf)
                stp.write_bytes(minimal_elf)
                return BuildArtifact(
                    repo_id=recipe.repo_id,
                    cell_id=cell.cell_id,
                    status="OK",
                    debug_elf=dbg,
                    stripped_elf=stp,
                    check=ElfPairCheck(True, None, f"sha_{recipe.repo_id}_{cell.cell_id}", [(0x80000000, 16, 16, 5)], 1, True),
                    error=None,
                    recipe_id=recipe.recipe_id,
                )

            def fake_scan(cfg, stripped_elf, out_dir, timeout=300):
                out_dir.mkdir(parents=True, exist_ok=True)
                sjson = out_dir / f"{stripped_elf.name}.survey.json"
                sjson.write_text(json.dumps({"schema_version": 1, "sites": [{"site": "0x80000010", "mnemonic": "jr", "is_direct_auipc_jr": True}]}), encoding="utf-8")
                return ScanOutcome(stripped_elf, "OK", sjson, 0.1, None)

            def fake_dwarf(cfg, debug_elf, raw_sites, corpus_repo_wsl, local_corpus_dir=None):
                return [
                    {
                        **raw_sites[0],
                        "source_file": f"{corpus_repo_wsl}/src.c",
                        "source_line": 5,
                        "source_func": "fn",
                        "inlined_frames": [],
                        "is_corpus_source": True,
                        "source_snippet": "",
                        "source_construct": "other",
                    }
                ]

            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value=native_cfg), \
                 patch.object(cli, "get_recipes", side_effect=fake_get_recipes), \
                 patch.object(cli, "build_cell", side_effect=fake_build), \
                 patch.object(cli, "scan_elf", side_effect=fake_scan), \
                 patch.object(cli, "map_sites_with_dwarf", side_effect=fake_dwarf), \
                 redirect_stdout(io.StringIO()):
                # Initial full-matrix run on coremark for rv32i_gcc_O2.
                rc1 = cli.main(
                    ["run-batch", "--repos", "coremark", "--matrix", "full", "--configs", "rv32i_gcc_O2", "--run-id", "full-resume"]
                )
                self.assertEqual(rc1, 0)

                # Simulate crash during build leaving newer row in build_status.jsonl while build_manifest.json is stale.
                run_dir = tmp / "benchmark/runs/corpus-survey-full-resume"
                stale_manifest = read_json(run_dir / "build_manifest.json")
                self.assertEqual(stale_manifest["matrix"], "full")

                # Partial build --resume omitting --matrix, adding mongoose on rv32i_gcc_O2.
                rc2 = cli.main(
                    [
                        "build",
                        "--repos",
                        "mongoose",
                        "--include-fallbacks",
                        "--configs",
                        "rv32i_gcc_O2",
                        "--run-id",
                        "full-resume",
                        "--resume",
                    ]
                )
                self.assertEqual(rc2, 0)

                # Verify _load_build_artifacts overlays build_status.jsonl onto stale build_manifest.json.
                stale_manifest["artifacts"] = [a for a in stale_manifest["artifacts"] if a["repo_id"] == "coremark"]
                (run_dir / "build_manifest.json").write_text(json.dumps(stale_manifest), encoding="utf-8")
                overlaid = cli._load_build_artifacts(run_dir)
                self.assertEqual({a["repo_id"] for a in overlaid}, {"coremark", "mongoose"})

                # Partial scan & classify --resume for mongoose preserves coremark in sites.jsonl and matrix=="full".
                rc3 = cli.main(["scan", "--run-id", "full-resume", "--repos", "mongoose", "--resume"])
                rc4 = cli.main(["classify", "--run-id", "full-resume", "--repos", "mongoose", "--resume"])
                self.assertEqual(rc3, 0)
                self.assertEqual(rc4, 0)

            site_rows = [json.loads(line) for line in (run_dir / "sites.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual({r["repo_id"] for r in site_rows}, {"coremark", "mongoose"})
            # Re-check build_manifest.json matrix after partial build --resume.
            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value=native_cfg), \
                 patch.object(cli, "get_recipes", side_effect=fake_get_recipes), \
                 patch.object(cli, "build_cell", side_effect=fake_build), \
                 redirect_stdout(io.StringIO()):
                rc5 = cli.main(["build", "--repos", "coremark", "--configs", "rv32i_gcc_O2", "--run-id", "full-resume", "--resume"])
            self.assertEqual(rc5, 0)
            self.assertEqual(read_json(run_dir / "build_manifest.json")["matrix"], "full")

    def test_wilson_ci_known_values(self):
        from benchmark.corpus_survey.aggregator import wilson_ci

        # Zero-denominator and out-of-range guards
        self.assertEqual(wilson_ci(0, 0), (0.0, 0.0))
        self.assertEqual(wilson_ci(3, -5), (0.0, 0.0))

        # wilson_ci(0, 10, z=1.96): [0.0, 0.277532...]
        lo0, hi0 = wilson_ci(0, 10)
        self.assertAlmostEqual(lo0, 0.0, delta=1e-4)
        self.assertAlmostEqual(hi0, 0.277532, delta=1e-4)

        # wilson_ci(50, 100, z=1.96): [0.403831..., 0.596169...]
        lo50, hi50 = wilson_ci(50, 100)
        self.assertAlmostEqual(lo50, 0.403831, delta=1e-4)
        self.assertAlmostEqual(hi50, 0.596169, delta=1e-4)

        # wilson_ci(10, 10, z=1.96): [0.722468..., 1.0]
        lo10, hi10 = wilson_ci(10, 10)
        self.assertAlmostEqual(lo10, 0.722468, delta=1e-4)
        self.assertAlmostEqual(hi10, 1.0, delta=1e-4)

        # Clamping when successes > total or < 0
        self.assertEqual(wilson_ci(15, 10), wilson_ci(10, 10))
        self.assertEqual(wilson_ci(-2, 10), wilson_ci(0, 10))

    def test_aggregator_separates_configs_and_reports_macro_vs_micro(self):
        from benchmark.corpus_survey.aggregator import BASELINE_CELL_ID, aggregate_run

        def _make_site(
            repo_id: str,
            cell_id: str,
            idx: int,
            taxonomy_class: str,
            ghidra_status: str = "DECOMPILER_FAILED",
            fs_status: str = "REFUSED",
            fs_reason: str | None = "UNSUPPORTED_INPUT",
            source_construct: str = "switch",
            high_opcode: str = "CALLIND",
            disasm_missed: bool = False,
            folded: bool = False,
        ) -> dict:
            is_auipc = taxonomy_class == "7"
            return {
                "repo_id": repo_id,
                "recipe_id": repo_id,
                "artifact_id": repo_id,
                "cell_id": cell_id,
                "site": f"0x8000{idx:04x}",
                "mnemonic": "jr",
                "instr_len": 2,
                "is_rvc": True,
                "is_direct_auipc_jr": is_auipc,
                "ghidra_disasm_missed": disasm_missed,
                "ghidra_status": ghidra_status,
                "high_opcode": high_opcode,
                "classification_graph_source": "raw_graph",
                "stage_c1": taxonomy_class in {"0", "1", "2a", "2b", "3"},
                "stage_c2": taxonomy_class in {"0", "1"},
                "stage_c3": taxonomy_class == "0",
                "taxonomy_class": taxonomy_class,
                "is_corpus_source": True,
                "source_file": f"/corpus/{repo_id}/main.c",
                "source_func": f"fn_{repo_id}",
                "source_line": idx + 10,
                "source_construct": source_construct,
                "source_snippet": "switch (x) { case 0: break; }",
                "folded_partial_slice": folded,
                "pic_rodata_merged_refusal": False,
                "finite_set_result": {
                    "status": fs_status,
                    "reason": fs_reason,
                    "targets": ["0x80001000"] if fs_status == "FINITE_UNDER_MODEL" else [],
                },
            }

        with scratch() as tmp:
            run_dir = tmp / "corpus-survey-synthetic"
            run_dir.mkdir(parents=True, exist_ok=True)
            rows = []
            # Repo A (coremark): 90 class '1' intra + 10 '6b_tailcall' in baseline, repeated in Os.
            for cell_id in (BASELINE_CELL_ID, "rv32imac_gcc_Os"):
                for i in range(90):
                    rows.append(_make_site("coremark", cell_id, i, "1", ghidra_status="DECOMPILER_FAILED"))
                for i in range(90, 100):
                    rows.append(
                        _make_site(
                            "coremark",
                            cell_id,
                            i,
                            "6b_tailcall",
                            ghidra_status="DECOMPILER_FAILED",
                            source_construct="tail_call_fp",
                        )
                    )
            # Repo B (zlib): 10 class '0' intra (RECOVERED_CLEAN) in baseline, repeated in Os.
            for cell_id in (BASELINE_CELL_ID, "rv32imac_gcc_Os"):
                for i in range(10):
                    rows.append(
                        _make_site(
                            "zlib",
                            cell_id,
                            1000 + i,
                            "0",
                            ghidra_status="RECOVERED_CLEAN",
                            fs_status="SKIPPED",
                            fs_reason="GHIDRA_SELECTOR_REWRITTEN",
                            high_opcode="BRANCHIND",
                        )
                    )
            # Add 2 non-corpus libc sites that must be excluded from corpus denominators.
            rows.append(
                {
                    **_make_site("zlib", BASELINE_CELL_ID, 9999, "6b_other"),
                    "is_corpus_source": False,
                    "source_file": "/usr/riscv64-unknown-elf/include/string.h",
                }
            )
            (run_dir / "sites.jsonl").write_text(
                "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
            )

            summary = aggregate_run(run_dir)

            # Baseline isolation: only rv32imac_gcc_O2 counted (110 corpus sites, NOT 220)
            base = summary["baseline_summary"]
            self.assertEqual(base["baseline_cell_id"], BASELINE_CELL_ID)
            self.assertEqual(base["baseline_unique_sites"], 110)
            self.assertEqual(base["baseline_non_auipc_sites"], 110)
            self.assertEqual(base["baseline_tailcall_6b_sites"], 10)
            self.assertEqual(base["baseline_intraprocedural_sites"], 100)

            # Tail-call 6b separated from intraprocedural denominator (all cells: 200 intra + 20 tailcall)
            all_scope = summary["scope_splits"]
            self.assertEqual(all_scope["corpus_sites"], 220)
            self.assertEqual(all_scope["non_corpus_sites"], 1)
            self.assertEqual(all_scope["tailcall_6b"]["count"], 20)
            self.assertEqual(all_scope["intraprocedural"]["count"], 200)
            self.assertEqual(all_scope["intra_total"], 200)

            # Micro vs Macro by repo on intraprocedural class '1' vs '0':
            # Micro: 180/200 = 90% class '1', 20/200 = 10% class '0'
            # Macro (2 repos equal weight): 50% class '1', 50% class '0'
            micro = summary["macro_vs_micro"]["all_cells"]["micro_average"]
            macro = summary["macro_vs_micro"]["all_cells"]["macro_average_by_repo"]
            self.assertAlmostEqual(micro["intra_taxonomy"]["1"]["rate"], 0.9, places=4)
            self.assertAlmostEqual(micro["intra_taxonomy"]["0"]["rate"], 0.1, places=4)
            self.assertEqual(macro["repo_count"], 2)
            self.assertAlmostEqual(macro["intra_taxonomy_shares"]["1"]["rate"], 0.5, places=4)
            self.assertAlmostEqual(macro["intra_taxonomy_shares"]["0"]["rate"], 0.5, places=4)

            # Zero-division safety: zlib has 0 non-clean sites, coremark has 180 non-clean sites
            zlib_row = next(r for r in summary["by_repo"] if r["repo_id"] == "zlib")
            self.assertEqual(zlib_row["ghidra_non_clean"]["count"], 0)
            self.assertEqual(zlib_row["non_clean_taxonomy"]["class_0_1"]["rate"], 0.0)
            self.assertEqual(zlib_row["non_clean_taxonomy"]["class_0_1"]["ci_lo"], 0.0)
            self.assertEqual(zlib_row["non_clean_taxonomy"]["class_0_1"]["ci_hi"], 0.0)

    def test_cli_report_generates_four_clean_outputs(self):
        from benchmark.corpus_survey import cli
        from benchmark.corpus_survey.aggregator import BASELINE_CELL_ID
        from benchmark.core.storage import read_json, write_json

        with scratch() as tmp:
            run_id = "unit-rpt"
            run_dir = tmp / "benchmark/runs" / f"corpus-survey-{run_id}"
            run_dir.mkdir(parents=True, exist_ok=True)
            corpus_dir = tmp / ".local/corpus"
            corpus_dir.mkdir(parents=True, exist_ok=True)
            lock_path = corpus_dir / "manifest.lock.json"
            write_json(
                lock_path,
                {
                    "schema_version": 1,
                    "repos": {
                        "embench-iot": {"commit_sha": "1" * 40, "group": "embedded_rtos", "batch": 1},
                        "coremark": {"commit_sha": "2" * 40, "group": "embedded_rtos", "batch": 1},
                        "lua_jumptable": {"commit_sha": "3" * 40, "group": "vm_interpreter", "batch": 2},
                        "mongoose": {"commit_sha": "4" * 40, "group": "callback_security", "batch": 2},
                        "mbedtls": {"commit_sha": "5" * 40, "group": "callback_security", "batch": 2},
                    },
                    "fallback_substitutions": {
                        "mbedtls": {
                            "substituted_by": "mongoose",
                            "reason": "missing tf-psa-crypto",
                            "recorded_at": "2026-11-24T00:00:00Z",
                        }
                    },
                },
            )

            build_rows = [
                {"repo_id": "embench-iot", "artifact_id": "embench-iot/picojpeg", "cell_id": BASELINE_CELL_ID, "status": "OK"},
                {"repo_id": "coremark", "artifact_id": "coremark", "cell_id": "rv32imac_gcc_Os", "status": "OK"},
                {"repo_id": "lua_jumptable", "artifact_id": "lua_jumptable", "cell_id": "rv32imac_clang_O2_pic", "status": "OK"},
                {"repo_id": "mongoose", "artifact_id": "mongoose", "cell_id": BASELINE_CELL_ID, "status": "OK"},
                {"repo_id": "mbedtls", "artifact_id": "mbedtls", "cell_id": BASELINE_CELL_ID, "status": "COMPILE_FAILED", "error": "missing header"},
            ]
            (run_dir / "build_status.jsonl").write_text("\n".join(json.dumps(r) for r in build_rows) + "\n", encoding="utf-8")
            scan_rows = [
                {**r, "duration_sec": 5.0} if r["status"] == "OK" else {**r, "status": "SKIPPED_BUILD_COMPILE_FAILED", "duration_sec": 0.0}
                for r in build_rows
            ]
            (run_dir / "scan_status.jsonl").write_text("\n".join(json.dumps(r) for r in scan_rows) + "\n", encoding="utf-8")

            sites = []
            # 25 failed sites in embench-iot (if unstratified, would monopolize 30-site spot check!)
            for i in range(25):
                sites.append(
                    {
                        "repo_id": "embench-iot",
                        "artifact_id": "embench-iot/picojpeg",
                        "cell_id": BASELINE_CELL_ID,
                        "site": f"0x8000{i:04x}",
                        "mnemonic": "jr",
                        "instr_len": 2,
                        "is_rvc": True,
                        "is_direct_auipc_jr": False,
                        "ghidra_disasm_missed": i < 5,
                        "ghidra_status": "DECOMPILER_FAILED",
                        "high_opcode": "UNDISASSEMBLED" if i < 5 else "CALLIND",
                        "classification_graph_source": "raw_graph",
                        "stage_c1": True,
                        "stage_c2": True,
                        "stage_c3": True,
                        "taxonomy_class": "0",
                        "is_corpus_source": True,
                        "source_file": "/corpus/embench-iot/picojpeg.c",
                        "source_func": "transform",
                        "source_line": 100 + i,
                        "source_construct": "switch",
                        "source_snippet": "switch (code) { case 0: break; }",
                        "folded_partial_slice": False,
                        "pic_rodata_merged_refusal": False,
                        "finite_set_result": {
                            "status": "SKIPPED" if i < 5 else "REFUSED",
                            "reason": "GRAPH_TRUNCATED_OR_MISSING" if i < 5 else "UNSUPPORTED_CALL",
                            "targets": [],
                        },
                    }
                )
            # Edge cases in coremark, lua_jumptable (Clang line-0 + vmbreak), mongoose (6b_tailcall + clean)
            sites.extend(
                [
                    {
                        "repo_id": "coremark",
                        "artifact_id": "coremark",
                        "cell_id": "rv32imac_gcc_Os",
                        "site": "0x80010000",
                        "mnemonic": "c.jr",
                        "instr_len": 2,
                        "is_rvc": True,
                        "is_direct_auipc_jr": False,
                        "ghidra_disasm_missed": False,
                        "ghidra_status": "PARTIAL_PDB",
                        "high_opcode": "CALLIND",
                        "classification_graph_source": "raw_graph",
                        "stage_c1": True,
                        "stage_c2": True,
                        "stage_c3": True,
                        "taxonomy_class": "0",
                        "is_corpus_source": True,
                        "source_file": "/corpus/coremark/core_state.c",
                        "source_func": "core_state_transition",
                        "source_line": 230,
                        "source_construct": "switch",
                        "source_snippet": "switch (state) { case 0: break; }",
                        "folded_partial_slice": True,
                        "pic_rodata_merged_refusal": False,
                        "finite_set_result": {"status": "FINITE_UNDER_MODEL", "reason": None, "targets": ["0x80010004"]},
                    },
                    {
                        "repo_id": "coremark",
                        "artifact_id": "coremark",
                        "cell_id": "rv32imac_clang_O2_pic",
                        "site": "0x80010100",
                        "mnemonic": "jr",
                        "instr_len": 4,
                        "is_rvc": False,
                        "is_direct_auipc_jr": False,
                        "ghidra_disasm_missed": False,
                        "ghidra_status": "PARTIAL_PDB",
                        "high_opcode": "CALLIND",
                        "classification_graph_source": "raw_graph",
                        "stage_c1": True,
                        "stage_c2": True,
                        "stage_c3": True,
                        "taxonomy_class": "0",
                        "is_corpus_source": True,
                        "source_file": "/corpus/coremark/core_state.c",
                        "source_func": "core_state_transition",
                        "source_line": None,
                        "source_construct": "unresolved",
                        "source_snippet": "",
                        "folded_partial_slice": False,
                        "pic_rodata_merged_refusal": True,
                        "finite_set_result": {"status": "REFUSED", "reason": "UNSAFE_MEMORY_LOAD", "targets": []},
                    },
                    {
                        "repo_id": "lua_jumptable",
                        "artifact_id": "lua_jumptable",
                        "cell_id": "rv32imac_clang_O2_pic",
                        "site": "0x80020000",
                        "mnemonic": "jr",
                        "instr_len": 4,
                        "is_rvc": False,
                        "is_direct_auipc_jr": False,
                        "ghidra_disasm_missed": False,
                        "ghidra_status": "DECOMPILER_FAILED",
                        "high_opcode": "MISSING_HIGH",
                        "classification_graph_source": "raw_graph",
                        "stage_c1": True,
                        "stage_c2": False,
                        "stage_c3": True,
                        "taxonomy_class": "2b",
                        "is_corpus_source": True,
                        "source_file": "/corpus/lua/lvm.c",
                        "source_func": "luaV_execute",
                        "source_line": 1200,
                        "source_construct": "other",
                        "source_snippet": "vmbreak;",
                        "folded_partial_slice": False,
                        "pic_rodata_merged_refusal": False,
                        "finite_set_result": {"status": "SKIPPED", "reason": "GRAPH_TRUNCATED_OR_MISSING", "targets": []},
                    },
                    {
                        "repo_id": "mongoose",
                        "artifact_id": "mongoose",
                        "cell_id": BASELINE_CELL_ID,
                        "site": "0x80030000",
                        "mnemonic": "jr",
                        "instr_len": 2,
                        "is_rvc": True,
                        "is_direct_auipc_jr": False,
                        "ghidra_disasm_missed": False,
                        "ghidra_status": "DECOMPILER_FAILED",
                        "high_opcode": "CALLIND",
                        "classification_graph_source": "raw_graph",
                        "stage_c1": False,
                        "stage_c2": False,
                        "stage_c3": False,
                        "taxonomy_class": "6b_tailcall",
                        "is_corpus_source": True,
                        "source_file": "/corpus/mongoose/mongoose.c",
                        "source_func": "mg_call",
                        "source_line": 440,
                        "source_construct": "tail_call_fp",
                        "source_snippet": "return fn(arg);",
                        "folded_partial_slice": False,
                        "pic_rodata_merged_refusal": False,
                        "finite_set_result": {"status": "REFUSED", "reason": "UNSUPPORTED_INPUT", "targets": []},
                    },
                    {
                        "repo_id": "mongoose",
                        "artifact_id": "mongoose",
                        "cell_id": BASELINE_CELL_ID,
                        "site": "0x80030020",
                        "mnemonic": "jr",
                        "instr_len": 2,
                        "is_rvc": True,
                        "is_direct_auipc_jr": True,
                        "ghidra_disasm_missed": False,
                        "ghidra_status": "RECOVERED_CLEAN",
                        "high_opcode": "CALLIND",
                        "classification_graph_source": "raw_graph",
                        "stage_c1": False,
                        "stage_c2": False,
                        "stage_c3": False,
                        "taxonomy_class": "7",
                        "is_corpus_source": True,
                        "source_file": "/corpus/mongoose/mongoose.c",
                        "source_func": "mg_mgr_poll",
                        "source_line": 900,
                        "source_construct": "other",
                        "source_snippet": "mg_timer_poll();",
                        "folded_partial_slice": False,
                        "pic_rodata_merged_refusal": False,
                        "finite_set_result": {"status": "SKIPPED", "reason": "DIRECT_AUIPC_JR", "targets": []},
                    },
                ]
            )
            (run_dir / "sites.jsonl").write_text("\n".join(json.dumps(r) for r in sites) + "\n", encoding="utf-8")

            stdout_buf = io.StringIO()
            with patch.object(cli, "ROOT", tmp), \
                 patch.object(cli, "load_config", return_value={"toolchain": {"backend": "native"}}), \
                 redirect_stdout(stdout_buf):
                rc = cli.main(["report", "--run-id", run_id, "--spot-check-max", "30"])
            self.assertEqual(rc, 0)

            report_dir = run_dir / "report"
            summary_json = report_dir / "summary.json"
            tables_csv = report_dir / "tables.csv"
            spot_md = report_dir / "spot_check_sample.md"
            survey_md = report_dir / "SURVEY_REPORT.md"
            for artifact in (summary_json, tables_csv, spot_md, survey_md):
                self.assertTrue(artifact.is_file(), f"Missing {artifact}")
                self.assertNotIn("NaN", artifact.read_text(encoding="utf-8"))

            loaded = read_json(summary_json)
            self.assertEqual(loaded["run_meta"]["corpus_sites"], 30)
            self.assertEqual(loaded["execution_hygiene"]["build_status_counts"]["COMPILE_FAILED"], 1)
            self.assertIn("mbedtls", loaded["run_meta"]["fallback_substitutions"])

            spot_text = spot_md.read_text(encoding="utf-8")
            for repo_name in ("embench-iot", "coremark", "lua_jumptable", "mongoose"):
                self.assertIn(repo_name, spot_text)

            report_text = survey_md.read_text(encoding="utf-8")
            self.assertIn("Experiment fact", report_text)
            self.assertIn("Inference", report_text)
            self.assertIn("Hướng A", report_text)
            self.assertIn("Hướng B", report_text)
            self.assertIn("95%", report_text)


if __name__ == "__main__":
    unittest.main()
