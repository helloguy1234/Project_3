"""Unit tests for the RV32I/RV32IC empirical corpus survey pipeline."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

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

            for batch2_id in ("zlib", "picohttpparser", "lua_switch", "lua_jumptable", "freertos_kernel", "mbedtls", "mongoose"):
                with self.subTest(batch2_id=batch2_id):
                    with self.assertRaises(NotImplementedError):
                        get_recipes(batch2_id, corpus)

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


if __name__ == "__main__":
    unittest.main()
