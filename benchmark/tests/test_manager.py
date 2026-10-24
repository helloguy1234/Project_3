"""Core unit/integration tests; external tools are mocked only where stated."""
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from benchmark.core.compiler import compiler_command, validate_elf
from benchmark.core.config import load_config, merge, tool_path
from benchmark.core.evaluator import metric
from benchmark.core.ghidra import ghidra_command
from benchmark.core.models import BenchmarkError, RunConfig, RunResult
from benchmark.core.paths import ROOT, workspace_root
from benchmark.core.process import invoke
from benchmark.core.reports import comparison_rows, csv_export
from benchmark.core.runner import BenchmarkRunner
from benchmark.core.storage import list_results, new_run, read_json, sha, write_json
from benchmark.core.testcase import archive_testcase, clone_testcase, get_testcase, list_testcases, save_testcase, validate
from benchmark.tests.test_benchmark_contract import scratch


def source_manifest(identifier='sample'):
    return {'schema_version': 1, 'id': identifier, 'name': 'sample', 'kind': 'source', 'source': 'source.c',
            'site': '0x10000', 'ground_truth': {'kind': 'UNKNOWN', 'type': 'addresses', 'targets': []},
            'compilers': ['gcc', 'clang'], 'optimizations': ['O0', 'O2'], 'tags': []}


class ManagerUnit(unittest.TestCase):
    def test_root_discovery_independent_of_cwd(self):
        self.assertEqual(workspace_root(ROOT / 'project/src'), ROOT)

    def test_recursive_config_precedence_and_no_mutation(self):
        base = {'tools': {'gcc': 'old', 'readelf': 'keep'}, 'timeout': 1}
        result = merge(base, {'tools': {'gcc': 'new'}, 'timeout': 3})
        self.assertEqual(result, {'tools': {'gcc': 'new', 'readelf': 'keep'}, 'timeout': 3})
        self.assertEqual(base['tools']['gcc'], 'old')
        with scratch() as tmp:
            configs = tmp / 'configs'; configs.mkdir()
            write_json(configs / 'defaults.json', {'tools': {'gcc': 'default', 'readelf': 'keep'}, 'timeout': 1})
            write_json(configs / 'benchmark.local.json', {'tools': {'gcc': 'local'}, 'timeout': 2})
            profile = tmp / 'profile.json'; write_json(profile, {'timeout': 3})
            with patch('benchmark.core.config.CONFIGS', configs), patch.dict('os.environ', {}, clear=True):
                loaded = load_config(str(profile), {'timeout': 4})
            self.assertEqual(loaded['timeout'], 4)
            self.assertEqual(loaded['tools'], {'gcc': 'local', 'readelf': 'keep'})

    def test_manifest_discovery_validation_and_no_traversal(self):
        self.assertTrue({'T0_table', 'T1_phi2', 'T2_phi3', 'T3_nested', 'T4_phi3_affine', 'T7_unknown'} <= {c.id for c in list_testcases()})
        for field, value in [('id', '../bad'), ('source', '../escape.c'), ('site', '0x10001')]:
            data = source_manifest(); data[field] = value
            with self.assertRaises(ValueError): validate(data)
        data = source_manifest(); data['ground_truth'] = {'kind': 'FINITE', 'type': 'addresses', 'targets': []}
        with self.assertRaises(ValueError): validate(data)

    def test_create_clone_edit_delete_preserves_runs_and_requires_confirmation(self):
        with scratch() as tmp, patch('benchmark.core.testcase.CASES', tmp / 'cases'):
            history = tmp / 'history.json'; history.write_text('evidence')
            case = save_testcase(source_manifest(), 'int _start(void) { return 0; }')
            self.assertTrue(case.source.exists())
            clone = clone_testcase('sample', 'copy')
            self.assertEqual(clone.source.read_text(), case.source.read_text())
            with self.assertRaises(ValueError): archive_testcase('sample')
            archived = archive_testcase('sample', confirmed=True)
            self.assertTrue((archived / 'testcase.json').is_file())
            self.assertEqual(history.read_text(), 'evidence')

    def test_compiler_commands_are_rv32i_and_keep_paths_with_spaces(self):
        for compiler in ('gcc', 'clang'):
            command = compiler_command('compiler with spaces', compiler, 'source with spaces.c', 'out with spaces.elf', 'O2', ['-g'])
            self.assertIn('-march=rv32i', command)
            self.assertIn('-mabi=ilp32', command)
            self.assertIn('-O2', command)
            self.assertIn('source with spaces.c', command)
            self.assertEqual('--target=riscv32-unknown-elf' in command, compiler == 'clang')
        with self.assertRaises(BenchmarkError): compiler_command('gcc', 'gcc', 'x.c', 'out', extra_flags=['-oevil'])

    def test_ghidra_command_preserves_baseline_options_and_optional_site(self):
        command = ghidra_command(Path('home'), Path('run with spaces'), 'binary/*.elf', 'script path', '0x1002c')
        self.assertIn('RISCV:LE:32:default', command)
        self.assertIn('run with spaces', ' '.join(command))
        self.assertEqual(command[command.index('-postScript') + 1:command.index('-log')], ['DumpRecovery.java', str(Path('run with spaces/raw')), '0x1002c'])

    def test_metrics_and_unknown_ground_truth(self):
        case = {'ground_truth_kind': 'FINITE', 'ground_truth': ['0x10', '0x20', '0x30']}
        value = metric(case, {0x10, 0x20, 0x40})
        self.assertEqual((value['tp'], value['fp'], value['fn']), (2, 1, 1))
        self.assertAlmostEqual(value['f1'], 2/3)
        self.assertEqual(value['missed'], ['0x30'])
        self.assertIsNone(metric({'ground_truth_kind': 'UNKNOWN'}, set())['recall'])

    def test_run_directories_do_not_overwrite_or_write_inputs(self):
        with scratch() as tmp:
            first, second = new_run(None, 'test', tmp), new_run(None, 'test', tmp)
            self.assertNotEqual(first, second)
            with self.assertRaises(FileExistsError): new_run(first)
        for value in ('project/build/run', 'research/run', 'benchmark/testcases/run', 'benchmark/reference/run'):
            with self.assertRaises(ValueError): new_run(ROOT / value)

    def test_serialization_and_failure_logs(self):
        result = RunResult('test', 'directory', config=asdict(RunConfig(testcase='T3_nested')))
        with scratch() as tmp:
            write_json(tmp / 'run.json', result.to_dict())
            self.assertEqual(RunResult.from_dict(read_json(tmp / 'run.json')), result)
            with self.assertRaises(BenchmarkError) as ctx:
                invoke([sys.executable, '-c', 'import sys; print("out"); print("err", file=sys.stderr); sys.exit(2)'], tmp, 'bad', 10, 'COMPILE_FAILED')
            self.assertEqual(ctx.exception.info.category, 'COMPILE_FAILED')
            self.assertIn('out', (tmp / ctx.exception.info.stdout).read_text())
            self.assertIn('err', (tmp / ctx.exception.info.stderr).read_text())

    def test_timeout_is_structured(self):
        with scratch() as tmp, patch('benchmark.core.process.subprocess.run', side_effect=subprocess.TimeoutExpired(['tool'], 1)):
            with self.assertRaises(BenchmarkError) as ctx: invoke(['tool'], tmp, 'slow', 1, 'GHIDRA_FAILED')
            self.assertEqual(ctx.exception.info.category, 'TIMEOUT')

    def test_missing_tool_and_invalid_elf(self):
        with self.assertRaises(BenchmarkError) as ctx: tool_path({'tools': {'gcc': 'surely-no-such-compiler'}}, 'gcc', required=True)
        self.assertEqual(ctx.exception.info.category, 'MISSING_COMPILER')
        with scratch() as tmp:
            invalid = tmp / 'bad.elf'; invalid.write_bytes(b'not an ELF')
            with self.assertRaises(BenchmarkError) as ctx: validate_elf(invalid)
            self.assertEqual(ctx.exception.info.category, 'INVALID_ELF')


class ManagerIntegration(unittest.TestCase):
    def test_source_pipeline_with_mock_compiler_and_real_elf_parser_evaluator(self):
        # This verifies integration boundaries, not real compiler-produced code.
        from benchmark.harness.runner import replay_raw
        with scratch() as tmp, patch('benchmark.core.testcase.CASES', tmp / 'cases'):
            manifest = source_manifest()
            manifest.update(site_type='label', site='jump_site')
            manifest['ground_truth'] = {'kind': 'FINITE', 'type': 'labels', 'targets': ['a', 'b', 'c']}
            save_testcase(manifest, 'void _start(void) {}')
            def compiled(settings, case, run, *args):
                binary = run / 'fixtures/sample.elf'
                shutil.copy2(ROOT / 'benchmark/rv32i-edgecases/T3_nested.elf', binary)
                return binary, {'executable': 'MOCK_COMPILER', 'version': 'test-only', 'flags': []}
            def analyzed(home, run, timeout, site):
                self.assertEqual(site, '0x1002c')
                raw, info = replay_raw('12.1.4', run)
                for suffix in ('.target.json', '.dump.txt'):
                    shutil.copy2(raw / ('T3_nested.elf' + suffix), raw / ('sample.elf' + suffix))
                return raw, info
            with patch('benchmark.core.runner.ghidra_home', return_value=Path('home')), \
                 patch('benchmark.core.runner.tool_path', return_value='tool'), \
                 patch('benchmark.core.runner.validate_disassembler', return_value='objdump'), \
                 patch('benchmark.core.runner.compile_source', side_effect=compiled), \
                 patch('benchmark.core.runner.symbols', return_value={'jump_site': 0x1002c, 'a': 0x10060, 'b': 0x10080, 'c': 0x100a0}), \
                 patch('benchmark.core.runner.invoke', return_value='mock disassembly'), \
                 patch('benchmark.core.runner.tool_command', side_effect=lambda config, argv: argv), \
                 patch('benchmark.core.runner.analyze', side_effect=analyzed):
                result = BenchmarkRunner().run(RunConfig(testcase='sample', output=str(tmp / 'run')))
            self.assertEqual(result.status, 'PASS', result.failure)
            self.assertEqual(result.cases[0]['ground_truth'], ['0x10060', '0x10080', '0x100a0'])
            self.assertEqual(result.cases[0]['finite_set']['targets'], ['0x10060', '0x10080', '0x100a0'])

    def test_replay_single_and_full_preserves_source_and_ground_truth(self):
        case = get_testcase('T3_nested')
        before = sha(case.manifest), sha(case.source)
        with scratch() as tmp:
            result = BenchmarkRunner().run(RunConfig(mode='replay', testcase='T3_nested', output=str(tmp / 'single'), expect_reference=True))
            self.assertEqual(result.status, 'PASS', result.failure)
            row = result.cases[0]
            self.assertEqual(row['baseline']['targets'], ['0x10080', '0x100a0'])
            self.assertEqual(row['finite_set']['targets'], ['0x10060', '0x10080', '0x100a0'])
            self.assertEqual(row['baseline']['f1'], 0.8)
            self.assertTrue((Path(result.directory) / 'testcases/T3_nested/testcase.json').exists())
            full = BenchmarkRunner().run(RunConfig(mode='replay', output=str(tmp / 'full')))
            self.assertEqual(full.status, 'PARTIAL')
            refused = next(c for c in full.cases if c['case'] == 'T0_table')
            self.assertEqual(refused['project_failure']['category'], 'ANALYSIS_REJECTED')
            self.assertIsNone(refused['finite_set']['recall'])
            self.assertEqual(len(list_results(tmp)), 2)
            self.assertIn('baseline recall', csv_export(comparison_rows([result.to_dict()])))
        self.assertEqual(before, (sha(case.manifest), sha(case.source)))

    def test_missing_ghidra_fails_before_generator_and_persists_record(self):
        with scratch() as tmp, patch('benchmark.core.runner.adapters.build_and_verify') as builder:
            result = BenchmarkRunner().run(RunConfig(ghidra_home=str(tmp / 'missing'), output=str(tmp / 'run')))
            self.assertEqual(result.failure.category, 'MISSING_GHIDRA')
            builder.assert_not_called()
            self.assertEqual(read_json(Path(result.directory) / 'run.json')['status'], 'FAIL')

    def test_parser_failure_is_not_an_empty_answer(self):
        with scratch() as tmp, patch('benchmark.core.runner.adapters.measure', side_effect=ValueError('malformed export')):
            result = BenchmarkRunner().run(RunConfig(mode='replay', output=str(tmp / 'run')))
            self.assertEqual(result.failure.category, 'PARSER_FAILED')
            self.assertEqual(result.cases, [])

    def test_baseline_mode_does_not_run_project_evaluator(self):
        with scratch() as tmp, patch('benchmark.harness.runner.evaluate', side_effect=AssertionError('project must not run')):
            result = BenchmarkRunner().run(RunConfig(mode='replay', testcase='T3_nested', analysis_mode='baseline', output=str(tmp / 'run')))
            self.assertEqual(result.status, 'PASS', result.failure)
            self.assertEqual(result.cases[0]['finite_set']['status'], 'NOT_REQUESTED')

    def test_source_missing_compiler_and_user_manifest_are_preserved(self):
        with scratch() as tmp, patch('benchmark.core.testcase.CASES', tmp / 'cases'):
            case = save_testcase(source_manifest(), 'void _start(void) {}')
            before = sha(case.manifest)
            with patch('benchmark.core.runner.ghidra_home', return_value=Path('home')):
                with patch('benchmark.core.runner.tool_path', side_effect=BenchmarkError('MISSING_COMPILER', 'no cross compiler')):
                    result = BenchmarkRunner().run(RunConfig(testcase='sample', compiler='gcc', output=str(tmp / 'run')))
            self.assertEqual(result.failure.category, 'MISSING_COMPILER')
            self.assertEqual(sha(case.manifest), before)


if __name__ == '__main__':
    unittest.main()
