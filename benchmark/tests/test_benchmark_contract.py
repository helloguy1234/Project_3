"""Protect reproducibility, unknown handling and file-offset interchange."""
from pathlib import Path
from contextlib import contextmanager
import json
import shutil
import subprocess
import sys
import uuid
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'project/src')]
from benchmark.harness.cfr import classify, export_suite, validate_export, va_to_offset
from benchmark.harness.runner import SUITE, cases_at, measure, new_run, replay_raw, sha
from benchmark.harness.verify_rv32i import verify_suite
from riscv_recovery.finite_set import evaluate

@contextmanager
def scratch():
    # Python 3.14's mode-0700 TemporaryDirectory conflicts with some Windows
    # managed-workspace ACLs. Keep ordinary test directories inside runs/.
    parent = (ROOT / 'runs').resolve()
    parent.mkdir(exist_ok=True)
    path = (parent / ('contract-test-' + uuid.uuid4().hex)).resolve()
    if not path.is_relative_to(parent):
        raise ValueError('Outside test output directory')
    path.mkdir()
    try:
        yield path
    finally:
        if not path.resolve().is_relative_to(parent):
            raise ValueError('Refusing cleanup outside runs/')
        shutil.rmtree(path)

class BenchmarkContract(unittest.TestCase):
    def test_generator_reproduces_pinned_binary_bytes(self):
        with scratch() as tmp:
            output = Path(tmp) / 'rebuilt'
            subprocess.run([sys.executable, str(ROOT / 'benchmark/generators/rv32i_edgecases.py'), '--output', str(output)], check=True, capture_output=True)
            self.assertEqual(cases_at(SUITE), cases_at(output))
            refused = subprocess.run([sys.executable, str(ROOT / 'benchmark/generators/rv32i_edgecases.py'), '--output', str(output)], capture_output=True)
            self.assertNotEqual(refused.returncode, 0)

    def test_independent_bytes_prove_missing_nested_target_and_unknown(self):
        with scratch() as tmp:
            results = verify_suite(SUITE, Path(tmp) / 'verification.json')
        nested = next(r for r in results if r['name'] == 'T3_nested')
        witness = next(w for w in nested['witnesses'] if w['target'] == '0x10060')
        self.assertEqual(witness['input'], [1, 0])
        self.assertEqual(nested['runs'], 25)
        self.assertEqual(results[-1]['status'], 'UNKNOWN_NOT_EMPTY_GROUND_TRUTH')

    def test_nested_recovery_and_refusals_on_both_real_exports(self):
        for version in ('12.0.4', '12.1.4'):
            base = ROOT / 'benchmark/reference' / ('ghidra-' + version)
            graph = json.loads((base / 'T3_nested.elf.target.json').read_text())
            self.assertEqual(graph['highOpcode'], 'CALLIND')
            self.assertEqual(evaluate(graph)['targets'], ['0x10060', '0x10080', '0x100a0'])
            self.assertEqual(evaluate(graph, k=2)['reason'], 'SET_LIMIT')
            self.assertEqual(evaluate(graph, budget=1)['reason'], 'BUDGET')
            unknown = json.loads((base / 'T7_unknown.elf.target.json').read_text())
            self.assertEqual(evaluate(unknown)['status'], 'REFUSED')
        cycle = {'root': 0, 'nodes': [{'id': 0, 'size': 4, 'opcode': 'COPY', 'inputs': [0]}]}
        self.assertEqual(evaluate(cycle)['reason'], 'CYCLE')

    def test_cfr_uses_offsets_and_excludes_unknown_ground_truth(self):
        with scratch() as tmp:
            output = Path(tmp) / 'cfr'
            report = export_suite(SUITE, output)
            self.assertEqual(len(report['included']), 5)
            self.assertEqual(report['excluded'][0]['case'], 'T7_unknown')
            cfr = json.loads((output / 'T3_nested-cfr.json').read_text())
            self.assertIn("file offset '0x102c'", cfr['question'])
            self.assertEqual(cfr['groundtruth'], ['0x1060', '0x1080', '0x10a0'])
            self.assertFalse((output / 'T7_unknown-cfr.json').exists())
            cfr['groundtruth'].remove('0x1060')
            (output / 'T3_nested-cfr.json').write_text(json.dumps(cfr))
            with self.assertRaisesRegex(ValueError, 'differs from the verified manifest'):
                validate_export(output)

    def test_elf_mapping_does_not_accept_unmapped_or_unbacked_targets(self):
        data = (SUITE / 'T3_nested.elf').read_bytes()
        self.assertEqual(va_to_offset(data, 0x10060), 0x1060)
        for address in (0x1060, 0x11000, 0xfffffff0):
            with self.assertRaises(ValueError):
                va_to_offset(data, address)

    def test_missing_export_is_a_failure_not_a_skipped_case(self):
        with scratch() as tmp:
            run = Path(tmp)
            shutil.copytree(SUITE, run / 'fixtures')
            raw, _ = replay_raw('12.1.4', run)
            (raw / 'T3_nested.elf.target.json').unlink()
            with self.assertRaisesRegex(FileNotFoundError, 'T3_nested'):
                measure(cases_at(SUITE), raw, run, '12.1.4', 8, 200)

    def test_corrupted_reference_is_rejected(self):
        with scratch() as tmp:
            root = Path(tmp)
            ref = root / 'references'
            ref.mkdir()
            (ref / 'bad.txt').write_text('changed')
            (ref / 'manifest.json').write_text(json.dumps({'versions': {'test': {'directory': str(ref), 'revision': 'test', 'files': {'bad.txt': '0' * 64}}}}))
            with patch('benchmark.harness.runner.REFERENCES', ref):
                with self.assertRaisesRegex(ValueError, 'Changed reference export'):
                    replay_raw('test', root)

    def test_existing_output_and_source_directories_are_protected(self):
        with scratch() as tmp:
            marker = Path(tmp) / 'preserve.txt'
            marker.write_text('preserved')
            with self.assertRaises(FileExistsError):
                new_run(tmp, 'test')
            self.assertEqual(marker.read_text(), 'preserved')
        with self.assertRaises(ValueError):
            new_run(str(SUITE / 'new-output'), 'test')

    def test_set_categories_distinguish_over_under_other_and_empty(self):
        for answer, result in (({1, 2}, 'Correct'), ({1}, 'Under'), ({1, 2, 3}, 'Over'), ({1, 3}, 'Other'), (set(), 'Empty')):
            self.assertEqual(classify({1, 2}, answer), result)

    def test_negative_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate({'root': 0, 'nodes': []}, k=0)

if __name__ == '__main__':
    unittest.main()
