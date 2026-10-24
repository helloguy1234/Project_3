from pathlib import PureWindowsPath
import subprocess
import unittest
from unittest.mock import patch

from benchmark.core.config import doctor, tool_path
from benchmark.tests.test_benchmark_contract import scratch
from benchmark.core.models import BenchmarkError
from benchmark.core.toolchain import backend, tool_command, wsl_path


class ToolchainCommands(unittest.TestCase):
    def test_native_argv_unchanged(self):
        self.assertEqual(tool_command({}, ['gcc', 'a b.c']), ['gcc', 'a b.c'])

    def test_wsl_distribution_paths_and_metacharacters_remain_arguments(self):
        config = {'toolchain': {'backend': 'wsl', 'distribution': 'test-linux'}}
        def convert(config, value):
            text = str(value)
            return '/mnt/' + PureWindowsPath(text).drive[0].lower() + '/' + '/'.join(PureWindowsPath(text).parts[1:]) if ':/' in text or ':\\' in text else text
        with patch('benchmark.core.toolchain.wsl_prefix', return_value=['wsl.exe', '--distribution', 'test-linux']), \
             patch('benchmark.core.toolchain.wsl_path', side_effect=convert):
            command = tool_command(config, ['/usr/bin/gcc', 'D:/source with spaces/a.c', '-ID:/include with spaces', 'literal;$(do-not-run)'])
        self.assertEqual(command[:3], ['wsl.exe', '--distribution', 'test-linux'])
        self.assertIn('--exec', command)
        self.assertIn('/mnt/d/source with spaces/a.c', command)
        self.assertIn('-I/mnt/d/include with spaces', command)
        self.assertEqual(command[-1], 'literal;$(do-not-run)')
        self.assertNotIn('sh', command)

    def test_wslpath_failure_is_structured(self):
        with patch('benchmark.core.toolchain.wsl_prefix', return_value=['wsl']), \
             patch('benchmark.core.toolchain.subprocess.run', return_value=subprocess.CompletedProcess([], 1, '', 'Access denied')):
            with self.assertRaises(BenchmarkError) as ctx:
                wsl_path({'toolchain': {'backend': 'wsl'}}, 'D:/source.c')
        self.assertEqual(ctx.exception.info.category, 'MISSING_TOOL')

    def test_linux_tool_paths_do_not_use_windows_lookup(self):
        config = {'toolchain': {'backend': 'wsl'}, 'tools': {'gcc': '/usr/bin/cross-gcc'}}
        with patch('benchmark.core.config.find_wsl_tool', return_value='/usr/bin/cross-gcc'), \
             patch('benchmark.core.config.shutil.which', side_effect=AssertionError('Windows lookup is inappropriate')):
            self.assertEqual(tool_path(config, 'gcc', required=True), '/usr/bin/cross-gcc')

    def test_invalid_backend_rejected(self):
        with self.assertRaises(BenchmarkError): backend({'toolchain': {'backend': 'unknown'}})

    def test_doctor_probes_selected_backend_and_checks_output_access(self):
        with scratch() as tmp, \
             patch('benchmark.core.config.tool_path', return_value='/usr/bin/tool'), \
             patch('benchmark.core.config.version_text', return_value='test version'), \
             patch('benchmark.core.config.probe', return_value=subprocess.CompletedProcess([], 0, 'riscv32-unknown-elf', '')) as command_probe, \
             patch('benchmark.core.config.ghidra_home', return_value=tmp), \
             patch('benchmark.core.config.ghidra_installations', return_value={}):
            report = doctor({'toolchain': {'backend': 'wsl', 'distribution': 'example'}, 'runs_dir': str(tmp)})
        checks = {item['check']: item for item in report['checks']}
        self.assertTrue(checks['gcc']['ok'])
        self.assertTrue(checks['objdump']['ok'])
        self.assertTrue(checks['run directory writable']['ok'])
        self.assertEqual(command_probe.call_count, 2)
