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


if __name__ == "__main__":
    unittest.main()
