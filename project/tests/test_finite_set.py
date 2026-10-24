"""Standalone artifact tests: no benchmark package or Ghidra required."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from riscv_recovery.finite_set import evaluate


class FiniteSetArtifact(unittest.TestCase):
    def test_phi_arithmetic_and_set_limit(self):
        graph = {'root': 4, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '65536'},
            {'id': 1, 'size': 4, 'constant': '65540'},
            {'id': 2, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '4'},
            {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [2, 3]}]}
        self.assertEqual(evaluate(graph)['targets'], ['0x10004', '0x10008'])
        self.assertEqual(evaluate(graph, k=1)['reason'], 'SET_LIMIT')

    def test_unknown_and_cycle_refuse(self):
        self.assertEqual(evaluate({'root': 0, 'nodes': [{'id': 0, 'size': 4, 'opcode': 'INPUT'}]})['reason'], 'UNSUPPORTED_INPUT')
        self.assertEqual(evaluate({'root': 0, 'nodes': [{'id': 0, 'size': 4, 'opcode': 'COPY', 'inputs': [0]}]})['reason'], 'CYCLE')
