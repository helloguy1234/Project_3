"""Standalone artifact tests: no benchmark package or Ghidra required."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from riscv_recovery.finite_set import evaluate, BlockMemory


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

    def test_load_from_rodata_memory(self):
        # Base table at 0x11000 with 2 target entries
        graph = {'root': 5, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x11000)},
            {'id': 2, 'size': 4, 'constant': str(0x11004)},
            {'id': 3, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [1, 2]},
            {'id': 4, 'size': 4, 'constant': '0'},
            {'id': 5, 'size': 4, 'opcode': 'LOAD', 'inputs': [4, 3]}]}
        memory = {0x11000: 0x10060, 0x11004: 0x10080}
        res = evaluate(graph, memory=memory)
        self.assertEqual(res['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res['targets'], ['0x10060', '0x10080'])

    def test_load_with_phi_index_and_scaling(self):
        # Base 0x11000 + phi(0, 1) * 4 -> LOAD
        graph = {'root': 7, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': '4'},
            {'id': 2, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': str(0x11000)},
            {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [3, 2]},
            {'id': 5, 'size': 4, 'constant': '0'},
            {'id': 6, 'size': 4, 'constant': '0'},
            {'id': 7, 'size': 4, 'opcode': 'LOAD', 'inputs': [6, 4]}]}
        memory = {0x11000: 0x10060, 0x11004: 0x10080}
        res = evaluate(graph, memory=memory)
        self.assertEqual(res['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res['targets'], ['0x10060', '0x10080'])

    def test_load_unsafe_writable_memory_refusal(self):
        # Load from address 0x12000 in .data (writable segment)
        graph = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x12000)},
            {'id': 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 1]}]}
        memory = {'rodata': {'start': 0x11000, 'bytes': b'\x00' * 0x100},
                  'data': {'start': 0x12000, 'end': 0x13000}}
        res = evaluate(graph, memory=memory)
        self.assertEqual(res['status'], 'REFUSED')
        self.assertEqual(res['reason'], 'UNSAFE_MEMORY_LOAD')

    def test_load_unaligned_memory_refusal(self):
        # Load from unaligned address 0x11001
        graph = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x11001)},
            {'id': 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 1]}]}
        memory = {0x11000: 0x10060}
        res = evaluate(graph, memory=memory)
        self.assertEqual(res['status'], 'REFUSED')
        self.assertEqual(res['reason'], 'RV32I_ALIGNMENT')

    def test_load_set_limit_refusal(self):
        # Set limit k=1 on multi-target load
        graph = {'root': 4, 'nodes': [
            {'id': 0, 'size': 4, 'constant': str(0x11000)},
            {'id': 1, 'size': 4, 'constant': str(0x11004)},
            {'id': 2, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '0'},
            {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [3, 2]}]}
        memory = {0x11000: 0x10060, 0x11004: 0x10080}
        res = evaluate(graph, k=1, memory=memory)
        self.assertEqual(res['status'], 'REFUSED')
        self.assertEqual(res['reason'], 'SET_LIMIT')

    def test_ram_storage_input_node_resolution_and_refusal(self):
        # Valid RAM storage input from rodata
        graph_valid = {'root': 0, 'nodes': [
            {'id': 0, 'size': 4, 'storage': '(ram, 0x11000, 4)', 'opcode': 'INPUT'}]}
        memory = {0x11000: 0x10060}
        self.assertEqual(evaluate(graph_valid, memory=memory)['targets'], ['0x10060'])

        # Unsafe RAM storage input from writable data
        graph_unsafe = {'root': 0, 'nodes': [
            {'id': 0, 'size': 4, 'storage': '(ram, 0x12000, 4)', 'opcode': 'INPUT'}]}
        mem_unsafe = {'rodata': {'start': 0x11000, 'bytes': b'\x00' * 0x100},
                      'data': {'start': 0x12000, 'end': 0x13000}}
        self.assertEqual(evaluate(graph_unsafe, memory=mem_unsafe)['reason'], 'UNSAFE_MEMORY_LOAD')


if __name__ == '__main__':
    unittest.main()
