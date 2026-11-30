"""Standalone artifact tests: no benchmark package or Ghidra required."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import riscv_recovery.finite_set as finite_set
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
        self.assertEqual(res['reason'], 'RV32_ALIGNMENT')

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

    def test_rv32c_alignment_support(self):
        # 0x10062 is a 2-byte aligned RV32C address, not 4-byte aligned
        graph = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': str(0x10060)},
            {'id': 1, 'size': 4, 'constant': '2'},
            {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]}]}

        # 2-byte alignment explicitly passed -> passes
        res_2 = evaluate(graph, alignment=2)
        self.assertEqual(res_2['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_2['targets'], ['0x10062'])

        # 2-byte alignment via graph attribute -> passes
        graph_rvc = dict(graph, alignment=2)
        res_graph = evaluate(graph_rvc)
        self.assertEqual(res_graph['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_graph['targets'], ['0x10062'])

        # 4-byte alignment (default or explicit) -> fails for 0x10062
        res_4 = evaluate(graph, alignment=4)
        self.assertEqual(res_4['status'], 'REFUSED')
        self.assertEqual(res_4['reason'], 'RV32_ALIGNMENT')
        self.assertEqual(evaluate(graph)['reason'], 'RV32_ALIGNMENT')

        # Odd address (0x10063) fails for both 2-byte and 4-byte alignment
        graph_odd = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': str(0x10060)},
            {'id': 1, 'size': 4, 'constant': '3'},
            {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]}]}
        res_odd_2 = evaluate(graph_odd, alignment=2)
        self.assertEqual(res_odd_2['status'], 'REFUSED')
        self.assertEqual(res_odd_2['reason'], 'RV32_ALIGNMENT')
        res_odd_4 = evaluate(graph_odd, alignment=4)
        self.assertEqual(res_odd_4['status'], 'REFUSED')
        self.assertEqual(res_odd_4['reason'], 'RV32_ALIGNMENT')

    def test_int_notequal_transfer_function(self):
        # Test INT_NOTEQUAL boolean evaluation: (a != b) -> 1 if true, 0 if false
        # Multiplied by 4 and added to 0x10060 to produce valid aligned targets:
        # For inputs 0 and 1 compared to 0:
        # 0 != 0 -> 0 -> target 0x10060
        # 1 != 0 -> 1 -> target 0x10064
        graph = {'root': 8, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': '1'},
            {'id': 2, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '0'},
            {'id': 4, 'size': 1, 'opcode': 'INT_NOTEQUAL', 'inputs': [2, 3]},
            {'id': 5, 'size': 4, 'constant': '4'},
            {'id': 6, 'size': 4, 'opcode': 'INT_MULT', 'inputs': [4, 5]},
            {'id': 7, 'size': 4, 'constant': str(0x10060)},
            {'id': 8, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [7, 6]}]}
        res = evaluate(graph)
        self.assertEqual(res['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res['targets'], ['0x10060', '0x10064'])

        # Deterministic single comparison: 10 != 20 -> 1 -> 0x10060 + 1 * 4 = 0x10064
        graph_true = {'root': 6, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '10'},
            {'id': 1, 'size': 4, 'constant': '20'},
            {'id': 2, 'size': 1, 'opcode': 'INT_NOTEQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '4'},
            {'id': 4, 'size': 4, 'opcode': 'INT_MULT', 'inputs': [2, 3]},
            {'id': 5, 'size': 4, 'constant': str(0x10060)},
            {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [5, 4]}]}
        self.assertEqual(evaluate(graph_true)['targets'], ['0x10064'])

        # Deterministic single comparison: 10 != 10 -> 0 -> 0x10060 + 0 * 4 = 0x10060
        graph_false = {'root': 6, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '10'},
            {'id': 1, 'size': 4, 'constant': '10'},
            {'id': 2, 'size': 1, 'opcode': 'INT_NOTEQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '4'},
            {'id': 4, 'size': 4, 'opcode': 'INT_MULT', 'inputs': [2, 3]},
            {'id': 5, 'size': 4, 'constant': str(0x10060)},
            {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [5, 4]}]}
        self.assertEqual(evaluate(graph_false)['targets'], ['0x10060'])

        # Also verify INT_EQUAL: 10 == 10 -> 1 -> 0x10064
        graph_eq = {'root': 6, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '10'},
            {'id': 1, 'size': 4, 'constant': '10'},
            {'id': 2, 'size': 1, 'opcode': 'INT_EQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '4'},
            {'id': 4, 'size': 4, 'opcode': 'INT_MULT', 'inputs': [2, 3]},
            {'id': 5, 'size': 4, 'constant': str(0x10060)},
            {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [5, 4]}]}
        self.assertEqual(evaluate(graph_eq)['targets'], ['0x10064'])

    def test_no_benchmark_elf_discovery_and_load_without_memory_refuses(self):
        self.assertFalse(hasattr(finite_set, '_discover_elf_memory'))
        graph = {
            'program': 'T5_phi_table.elf',
            'root': 2,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'constant': str(0x11000)},
                {'id': 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 1]},
            ],
        }
        res = evaluate(graph, memory=None)
        self.assertEqual(res['status'], 'REFUSED')
        self.assertEqual(res['reason'], 'UNSAFE_MEMORY_LOAD')

    def test_subpiece_transfer_function_and_multiequal_propagation(self):
        # 0x12345678 with byte_offset=0, size=1 -> 0x78
        graph_lo = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': str(0x12345678)},
            {'id': 1, 'size': 4, 'constant': '0'},
            {'id': 2, 'size': 1, 'opcode': 'SUBPIECE', 'inputs': [0, 1]},
        ]}
        self.assertEqual(evaluate(graph_lo)['targets'], ['0x78'])

        # 0x12345678 with byte_offset=2, size=2 -> 0x1234
        graph_hi = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': str(0x12345678)},
            {'id': 1, 'size': 4, 'constant': '2'},
            {'id': 2, 'size': 2, 'opcode': 'SUBPIECE', 'inputs': [0, 1]},
        ]}
        self.assertEqual(evaluate(graph_hi)['targets'], ['0x1234'])

        # Multi-value MULTIEQUAL propagation through SUBPIECE -> scaled target offset
        graph_phi = {'root': 7, 'nodes': [
            {'id': 0, 'size': 4, 'constant': str(0x00010010)},
            {'id': 1, 'size': 4, 'constant': str(0x00020020)},
            {'id': 2, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '2'},
            {'id': 4, 'size': 2, 'opcode': 'SUBPIECE', 'inputs': [2, 3]},
            {'id': 5, 'size': 4, 'constant': '4'},
            {'id': 6, 'size': 4, 'opcode': 'INT_MULT', 'inputs': [4, 5]},
            {'id': 8, 'size': 4, 'constant': str(0x10060)},
            {'id': 7, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [8, 6]},
        ]}
        self.assertEqual(evaluate(graph_phi)['targets'], ['0x10064', '0x10068'])

        # SET_LIMIT check inside SUBPIECE product loop
        graph_limit = {'root': 6, 'nodes': [
            {'id': 0, 'size': 4, 'constant': str(0x00010004)},
            {'id': 1, 'size': 4, 'constant': str(0x00020008)},
            {'id': 2, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '0'},
            {'id': 4, 'size': 4, 'constant': '2'},
            {'id': 5, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [3, 4]},
            {'id': 6, 'size': 2, 'opcode': 'SUBPIECE', 'inputs': [2, 5]},
        ]}
        res_limit = evaluate(graph_limit, k=2)
        self.assertEqual(res_limit['status'], 'REFUSED')
        self.assertEqual(res_limit['reason'], 'SET_LIMIT')

    def test_unified_graph_optional_local_guard_and_oracle_ctx_accepted(self):
        graph = {
            'program': 'synthetic.elf',
            'site': '0x1002c',
            'alignment': 4,
            'root': 2,
            'local_guard': {'upper_bound': 2, 'cond_addr': '0x10010', 'op': 'BLTU'},
            'oracle_ctx': {
                'site_addr': '0x1002c',
                'prev_func_entry': '0x10000',
                'next_func_entry': '0x10100',
                'rodata_stakes': ['0x11000'],
                'valid_text_ranges': [['0x10000', '0x10100']],
            },
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x12345678)},
                {'id': 1, 'size': 4, 'constant': '2'},
                {'id': 2, 'size': 2, 'opcode': 'SUBPIECE', 'inputs': [0, 1]},
            ],
        }
        res = evaluate(graph)
        self.assertEqual(res['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res['targets'], ['0x1234'])


if __name__ == '__main__':
    unittest.main()
