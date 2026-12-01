"""Standalone artifact tests: no benchmark package or Ghidra required."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import riscv_recovery.finite_set as finite_set
from riscv_recovery.finite_set import Refuse, evaluate, BlockMemory


def _build_elf32(phdrs, shdrs=(), payload=b'', payload_offset=0x1000):
    """Build a minimal valid little-endian ELF32 binary for testing."""
    ehdr_size = 52
    phent_size = 32
    shent_size = 40
    phoff = ehdr_size if phdrs else 0
    shoff = payload_offset + len(payload) if shdrs else 0
    # Align shoff to 4 bytes
    if shoff % 4 != 0:
        pad = 4 - (shoff % 4)
        payload = payload + (b'\x00' * pad)
        shoff += pad

    e_ident = b'\x7fELF\x01\x01\x01' + b'\x00' * 9
    ehdr = struct.pack(
        '<16sHHIIIIIHHHHHH',
        e_ident,
        3,          # ET_DYN (-fPIC)
        243,        # EM_RISCV
        1,          # EV_CURRENT
        0x10000,    # e_entry
        phoff,
        shoff,
        0,          # e_flags
        ehdr_size,
        phent_size,
        len(phdrs),
        shent_size,
        len(shdrs),
        0,          # e_shstrndx
    )
    ph_bytes = b''.join(
        struct.pack('<IIIIIIII', p_type, p_off, p_vaddr, p_vaddr, p_filesz, p_memsz, p_flags, 0x1000)
        for (p_type, p_off, p_vaddr, p_filesz, p_memsz, p_flags) in phdrs
    )
    pre_payload_pad = b'\x00' * (payload_offset - len(ehdr) - len(ph_bytes))
    sh_bytes = b''.join(
        struct.pack('<IIIIIIIIII', 0, sh_type, sh_flags, sh_addr, sh_off, sh_size, 0, 0, 4, 0)
        for (sh_type, sh_flags, sh_addr, sh_off, sh_size) in shdrs
    )
    return ehdr + ph_bytes + pre_payload_pad + payload + sh_bytes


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

    def test_read_entry_sizes_alignment_and_writable_overlap(self):
        # 1B/2B/4B LE reads from rodata_blocks and legacy words fallback
        ro_bytes = bytes([0x10, 0xFE, 0xFC, 0xFF])  # +0: 0x10, +1: 0xFE (-2), +2: 0xFFFC (-4 as i16)
        mem = BlockMemory(
            rodata_blocks=[(0x11000, ro_bytes)],
            words={0x11100: 0x12345678},
            writable_blocks=[(0x11002, 0x11004)],
        )
        # 1B odd-addr read before writable range
        self.assertEqual(mem.read_entry(0x11000, 1), 0x10)
        self.assertEqual(mem.read_entry(0x11001, 1), 0xFE)
        # Overlap check: 2B read at 0x11000 does NOT overlap [0x11002, 0x11004), 4B read DOES overlap
        self.assertFalse(mem.is_writable(0x11000, 2))
        self.assertTrue(mem.is_writable(0x11000, 4))
        self.assertEqual(mem.read_entry(0x11000, 2), 0xFE10)
        with self.assertRaises(Refuse) as ctx_overlap:
            mem.read_entry(0x11000, 4)
        self.assertEqual(str(ctx_overlap.exception), 'UNSAFE_MEMORY_LOAD')

        # Legacy words 4B and aligned-word 1/2B sub-entries
        self.assertEqual(mem.read_entry(0x11100, 4), 0x12345678)
        self.assertEqual(mem.read_entry(0x11102, 2), 0x1234)
        self.assertEqual(mem.read_entry(0x11101, 1), 0x56)

        # Unsupported sizes (3, 8) -> UNSUPPORTED_LOAD_SIZE
        for bad_size in (3, 8):
            with self.assertRaises(Refuse) as ctx_sz:
                mem.read_entry(0x11000, bad_size)
            self.assertEqual(str(ctx_sz.exception), 'UNSUPPORTED_LOAD_SIZE')

        # Unaligned 2B and 4B -> RV32_ALIGNMENT
        for addr, sz in ((0x11001, 2), (0x11002, 4), (0x11003, 4)):
            with self.assertRaises(Refuse) as ctx_align:
                mem.read_entry(addr, sz)
            self.assertEqual(str(ctx_align.exception), 'RV32_ALIGNMENT')

        # Boundary-straddling across end of rodata block -> UNSAFE_MEMORY_LOAD
        with self.assertRaises(Refuse) as ctx_straddle:
            mem.read_entry(0x11002, 4)
        # 0x11002 is unaligned for 4B -> RV32_ALIGNMENT; aligned straddle at 0x11004-2:
        mem_small = BlockMemory(rodata_blocks=[(0x11000, b'\x01\x02\x03\x04\x05\x06')])
        with self.assertRaises(Refuse) as ctx_straddle2:
            mem_small.read_entry(0x11004, 4)
        self.assertEqual(str(ctx_straddle2.exception), 'UNSAFE_MEMORY_LOAD')

    def test_evaluate_subword_rodata_loads_with_sext_zext_and_tier2_alignment(self):
        # 1B odd-addr load with INT_SEXT (negative) and 2B 2-aligned load with INT_ZEXT under alignment=4
        ro_bytes = struct.pack('<BbH', 0x04, -4, 0x0010)  # +0: 4, +1: -4 (0xfc), +2: 0x0010
        mem = BlockMemory(rodata_blocks=[(0x11000, ro_bytes)])

        # 1B odd-addr LOAD (0x11001 -> 0xfc) -> INT_SEXT -> + 0x10080 = 0x1007c (4-aligned!)
        g_1b_sext = {'root': 5, 'alignment': 4, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x11001)},
            {'id': 2, 'size': 1, 'opcode': 'LOAD', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'opcode': 'INT_SEXT', 'inputs': [2]},
            {'id': 4, 'size': 4, 'constant': str(0x10080)},
            {'id': 5, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [4, 3]},
        ]}
        res_1b = evaluate(g_1b_sext, memory=mem, alignment=4)
        self.assertEqual(res_1b['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_1b['targets'], ['0x1007c'])

        # 2B 2-aligned LOAD (0x11002 -> 0x0010) -> INT_ZEXT -> + 0x10080 = 0x10090 (4-aligned!)
        g_2b_zext = {'root': 5, 'alignment': 4, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x11002)},
            {'id': 2, 'size': 2, 'opcode': 'LOAD', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'opcode': 'INT_ZEXT', 'inputs': [2]},
            {'id': 4, 'size': 4, 'constant': str(0x10080)},
            {'id': 5, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [4, 3]},
        ]}
        res_2b = evaluate(g_2b_zext, memory=mem, alignment=4)
        self.assertEqual(res_2b['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_2b['targets'], ['0x10090'])

        # Unaligned 2B LOAD at 0x11001 -> RV32_ALIGNMENT (Tier-1)
        g_unaligned_2b = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x11001)},
            {'id': 2, 'size': 2, 'opcode': 'LOAD', 'inputs': [0, 1]},
        ]}
        self.assertEqual(evaluate(g_unaligned_2b, memory=mem)['reason'], 'RV32_ALIGNMENT')

        # Tier-2 target alignment refusal: 1B load of 0x02 + 0x10080 = 0x10082 under alignment=4
        mem_tier2 = BlockMemory(rodata_blocks=[(0x11000, b'\x02\x00')])
        g_tier2 = {'root': 5, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x11000)},
            {'id': 2, 'size': 1, 'opcode': 'LOAD', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'opcode': 'INT_ZEXT', 'inputs': [2]},
            {'id': 4, 'size': 4, 'constant': str(0x10080)},
            {'id': 5, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [4, 3]},
        ]}
        self.assertEqual(evaluate(g_tier2, memory=mem_tier2, alignment=4)['reason'], 'RV32_ALIGNMENT')
        self.assertEqual(evaluate(g_tier2, memory=mem_tier2, alignment=2)['targets'], ['0x10082'])

        # UNSUPPORTED_LOAD_SIZE (size=3 on LOAD and INPUT)
        g_bad_load = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x11000)},
            {'id': 2, 'size': 3, 'opcode': 'LOAD', 'inputs': [0, 1]},
        ]}
        self.assertEqual(evaluate(g_bad_load, memory=mem)['reason'], 'UNSUPPORTED_LOAD_SIZE')
        g_bad_input = {'root': 0, 'nodes': [
            {'id': 0, 'size': 4, 'storage': '(ram, 0x11000, 8)', 'opcode': 'INPUT'},
        ]}
        self.assertEqual(evaluate(g_bad_input, memory=mem)['reason'], 'UNSUPPORTED_LOAD_SIZE')

    def test_from_elf_bytes_fpic_merged_rx_rodata_and_rw_data_bss(self):
        # Segment 1 (PF_R | PF_X = 5): .text at 0x10000 (0x40 bytes) + .rodata at 0x10040 (6 bytes)
        # Segment 2 (PF_R | PF_W = 6): .data at 0x12000 (4 bytes file) + .bss at 0x12004 (12 bytes mem-only)
        text_bytes = b'\x13\x00\x00\x00' * 16  # 0x40 bytes of nop
        rodata_bytes = struct.pack('<IH', 0x00010080, 0xFE04)  # 6 bytes: 4B word + 2B halfword
        data_bytes = struct.pack('<I', 0x00010090)
        payload = text_bytes + rodata_bytes + data_bytes

        text_off = 0x1000
        ro_off = text_off + len(text_bytes)
        data_off = ro_off + len(rodata_bytes)

        phdrs = [
            (1, text_off, 0x10000, len(text_bytes) + len(rodata_bytes), len(text_bytes) + len(rodata_bytes), 5),  # PF_R|PF_X
            (1, data_off, 0x12000, len(data_bytes), len(data_bytes) + 12, 6),  # PF_R|PF_W (.data + .bss)
        ]
        # SHF_WRITE=1, SHF_ALLOC=2, SHF_EXECINSTR=4; SHT_PROGBITS=1, SHT_NOBITS=8
        shdrs = [
            (0, 0, 0, 0, 0),                                   # SHT_NULL
            (1, 2 | 4, 0x10000, text_off, len(text_bytes)),    # .text
            (1, 2, 0x10040, ro_off, len(rodata_bytes)),        # .rodata inside RX segment
            (1, 2 | 1, 0x12000, data_off, len(data_bytes)),    # .data
            (8, 2 | 1, 0x12004, data_off + 4, 12),             # .bss (SHT_NOBITS)
        ]
        elf_bytes = _build_elf32(phdrs, shdrs, payload=payload, payload_offset=0x1000)
        mem = BlockMemory.from_elf_bytes(elf_bytes)

        # .rodata succeeds (4B, 2B, 1B)
        self.assertEqual(mem.read_entry(0x10040, 4), 0x00010080)
        self.assertEqual(mem.read_entry(0x10044, 2), 0xFE04)
        self.assertEqual(mem.read_entry(0x10045, 1), 0xFE)

        # .text, .data, .bss, and boundary-straddling across .rodata end refuse UNSAFE_MEMORY_LOAD
        self.assertTrue(mem.is_writable(0x12008, 4))
        for unsafe_addr, sz in ((0x10000, 4), (0x12000, 4), (0x12004, 4), (0x12008, 1), (0x10044, 4)):
            with self.assertRaises(Refuse) as ctx:
                mem.read_entry(unsafe_addr, sz)
            self.assertEqual(str(ctx.exception), 'UNSAFE_MEMORY_LOAD')

        # Graph evaluate on .rodata vs .bss
        g_ok = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x10040)},
            {'id': 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 1]},
        ]}
        self.assertEqual(evaluate(g_ok, memory=mem)['targets'], ['0x10080'])
        g_bss = {'root': 2, 'nodes': [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x12008)},
            {'id': 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 1]},
        ]}
        self.assertEqual(evaluate(g_bss, memory=mem)['reason'], 'UNSAFE_MEMORY_LOAD')

    def test_from_elf_bytes_sectionless_fallback_and_bss(self):
        ro_bytes = struct.pack('<I', 0x00010080)
        data_bytes = struct.pack('<I', 0x00010090)
        phdrs = [
            (1, 0x1000, 0x11000, len(ro_bytes), len(ro_bytes), 4),            # PF_R only
            (1, 0x1004, 0x12000, len(data_bytes), len(data_bytes) + 16, 6),   # PF_R|PF_W (.data+.bss)
        ]
        elf_bytes = _build_elf32(phdrs, shdrs=(), payload=ro_bytes + data_bytes, payload_offset=0x1000)
        mem = BlockMemory.from_elf_bytes(elf_bytes)
        self.assertEqual(mem.read_entry(0x11000, 4), 0x00010080)
        self.assertTrue(mem.is_writable(0x12008, 4))
        for unsafe_addr in (0x12000, 0x12008):
            with self.assertRaises(Refuse) as ctx:
                mem.read_entry(unsafe_addr, 4)
            self.assertEqual(str(ctx.exception), 'UNSAFE_MEMORY_LOAD')

    def test_t9_set_limit_and_configurable_k_phi(self):
        # T9_set_limit: 9-way non-table MULTIEQUAL -> SET_LIMIT at default k_phi=8, passes at k_phi=16
        nodes_t9 = [{'id': i, 'size': 4, 'constant': str(0x10000 + i * 4)} for i in range(9)]
        nodes_t9.append({'id': 9, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': list(range(9))})
        g_t9 = {'root': 9, 'nodes': nodes_t9}
        self.assertEqual(evaluate(g_t9)['reason'], 'SET_LIMIT')
        res_16 = evaluate(g_t9, k_phi=16)
        self.assertEqual(res_16['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(len(res_16['targets']), 9)

        # 3 x 4 = 12 non-table Cartesian product: refused at k_phi=8, passes at k_phi=16
        g_3x4 = {'root': 9, 'nodes': [
            {'id': 0, 'size': 4, 'constant': str(0x10000)},
            {'id': 1, 'size': 4, 'constant': str(0x10020)},
            {'id': 2, 'size': 4, 'constant': str(0x10040)},
            {'id': 3, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [0, 1, 2]},
            {'id': 4, 'size': 4, 'constant': '0'},
            {'id': 5, 'size': 4, 'constant': '4'},
            {'id': 6, 'size': 4, 'constant': '8'},
            {'id': 7, 'size': 4, 'constant': '12'},
            {'id': 8, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [4, 5, 6, 7]},
            {'id': 9, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [3, 8]},
        ]}
        self.assertEqual(evaluate(g_3x4)['reason'], 'SET_LIMIT')
        self.assertEqual(evaluate(g_3x4, k_phi=8)['reason'], 'SET_LIMIT')
        res_3x4 = evaluate(g_3x4, k_phi=16)
        self.assertEqual(res_3x4['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(len(res_3x4['targets']), 12)

    def _build_nested_table_graph(self, num_entries):
        """Build a graph that addresses `num_entries` (<= 256) .rodata entries with k_phi=8.

        Uses chained 8-way/4-way table LOADs so intermediate sets stay <= 8 before
        from_table=True activates k_table=256.
        """
        # Layer 1: 4 constants -> 4-entry table of step-64 offsets -> 4 values (from_table=True)
        # Layer 2: + 8 constants (0..7) * 8 -> 32 values (from_table=True)
        # Layer 3: + 8 constants (0..7) * 1 -> 256 indices (from_table=True), sliced to num_entries
        ro_l1 = struct.pack('<4I', 0x11020, 0x11020 + 64 * 4, 0x11020 + 128 * 4, 0x11020 + 192 * 4)
        # Target table at 0x11020: `num_entries` 4-byte targets (0x10060 + i*4)
        # Unused slots wrap to 0x10060
        entries = [0x10060 + (i % num_entries) * 4 for i in range(256)]
        ro_targets = struct.pack('<256I', *entries)
        mem = BlockMemory(rodata_blocks=[(0x11000, ro_l1), (0x11020, ro_targets)])

        nodes = [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'constant': str(0x11000)},
            {'id': 2, 'size': 4, 'constant': str(0x11004)},
            {'id': 3, 'size': 4, 'constant': str(0x11008)},
            {'id': 4, 'size': 4, 'constant': str(0x1100c)},
            {'id': 5, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [1, 2, 3, 4]},
            {'id': 6, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 5]},  # 4 base ptrs, from_table=True
        ]
        nid = 7
        c8_ids = []
        for i in range(8):
            nodes.append({'id': nid, 'size': 4, 'constant': str(i * 32)})
            c8_ids.append(nid)
            nid += 1
        phi_mid = nid
        nodes.append({'id': phi_mid, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': c8_ids})
        nid += 1
        add_mid = nid
        nodes.append({'id': add_mid, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [6, phi_mid]})  # 32 ptrs
        nid += 1

        c8_lo_ids = []
        for i in range(8):
            nodes.append({'id': nid, 'size': 4, 'constant': str(i * 4)})
            c8_lo_ids.append(nid)
            nid += 1
        phi_lo = nid
        nodes.append({'id': phi_lo, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': c8_lo_ids})
        nid += 1
        add_all = nid
        nodes.append({'id': add_all, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [add_mid, phi_lo]})  # 256 ptrs
        nid += 1
        load_final = nid
        nodes.append({'id': load_final, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, add_all]})
        return {'root': load_final, 'nodes': nodes}, mem

    def test_k_table_85_and_256_pass_257_refuses(self):
        # 85-entry and 256-entry .rodata tables pass under default k_phi=8, k_table=256
        g85, mem85 = self._build_nested_table_graph(85)
        res85 = evaluate(g85, memory=mem85)
        self.assertEqual(res85['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(len(res85['targets']), 85)

        g256, mem256 = self._build_nested_table_graph(256)
        res256 = evaluate(g256, memory=mem256)
        self.assertEqual(res256['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(len(res256['targets']), 256)

        # 257-entry .rodata table refuses SET_LIMIT at k_table=256
        extra_ro = struct.pack('<I', 0x10060 + 256 * 4)
        mem257 = BlockMemory(rodata_blocks=mem256.rodata_blocks + [(0x11500, extra_ro)])
        nodes257 = list(g256['nodes'])
        base_id = len(nodes257) + 10
        nodes257.extend([
            {'id': base_id, 'size': 4, 'constant': str(0x11500)},
            {'id': base_id + 1, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, base_id]},
            {'id': base_id + 2, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [g256['root'], base_id + 1]},
        ])
        g257 = {'root': base_id + 2, 'nodes': nodes257}
        res257 = evaluate(g257, memory=mem257)
        self.assertEqual(res257['status'], 'REFUSED')
        self.assertEqual(res257['reason'], 'SET_LIMIT')

    def test_o1_cartesian_guard_50x50_and_256x256_and_colliding_128x128(self):
        # Verify O(1) guard triggers BEFORE itertools.product on 50x50, 256x256, and colliding 128x128
        for n in (50, 256):
            ro = struct.pack(f'<{n}I', *[i * 4 for i in range(n)])
            mem = BlockMemory(rodata_blocks=[(0x11000, ro)])
            nodes = [{'id': i, 'size': 4, 'constant': str(0x11000 + i * 4)} for i in range(n)]
            nodes.append({'id': n, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': list(range(n))})
            nodes.append({'id': n + 1, 'size': 4, 'constant': '0'})
            nodes.append({'id': n + 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [n + 1, n]})
            nodes.append({'id': n + 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [n + 2, n + 2]})
            graph = {'root': n + 3, 'nodes': nodes}
            res = evaluate(graph, memory=mem, k_phi=n, budget=1000, max_depth=100)
            self.assertEqual(res['status'], 'REFUSED')
            self.assertEqual(res['reason'], 'SET_LIMIT')

        # 128 x 128 where distinct sums = 255 <= 256, MUST still refuse SET_LIMIT by O(1) product guard
        n = 128
        ro = struct.pack(f'<{n}I', *[i * 4 for i in range(n)])
        mem = BlockMemory(rodata_blocks=[(0x11000, ro)])
        nodes = [{'id': i, 'size': 4, 'constant': str(0x11000 + i * 4)} for i in range(n)]
        nodes.append({'id': n, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': list(range(n))})
        nodes.append({'id': n + 1, 'size': 4, 'constant': '0'})
        nodes.append({'id': n + 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [n + 1, n]})
        nodes.append({'id': n + 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [n + 2, n + 2]})
        res_128 = evaluate({'root': n + 3, 'nodes': nodes}, memory=mem, k_phi=n, budget=1000)
        self.assertEqual(res_128['reason'], 'SET_LIMIT')

    def test_dual_table_multiequal_merge_above_k_phi(self):
        # Two 6-entry .rodata tables merged via MULTIEQUAL -> 12 targets (> k_phi=8) -> passes under k_table=256
        t1 = struct.pack('<6I', *[0x10060 + i * 4 for i in range(6)])
        t2 = struct.pack('<6I', *[0x10100 + i * 4 for i in range(6)])
        mem = BlockMemory(rodata_blocks=[(0x11000, t1), (0x11100, t2)])

        nodes = [{'id': 0, 'size': 4, 'constant': '0'}]
        t1_ptrs = []
        for i in range(6):
            nid = 1 + i
            nodes.append({'id': nid, 'size': 4, 'constant': str(0x11000 + i * 4)})
            t1_ptrs.append(nid)
        nodes.append({'id': 7, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': t1_ptrs})
        nodes.append({'id': 8, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 7]})

        t2_ptrs = []
        for i in range(6):
            nid = 9 + i
            nodes.append({'id': nid, 'size': 4, 'constant': str(0x11100 + i * 4)})
            t2_ptrs.append(nid)
        nodes.append({'id': 15, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': t2_ptrs})
        nodes.append({'id': 16, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 15]})

        nodes.append({'id': 17, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [8, 16]})
        res = evaluate({'root': 17, 'nodes': nodes}, memory=mem)
        self.assertEqual(res['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(len(res['targets']), 12)

    def test_is_rodata_boundary_and_alias(self):
        mem = BlockMemory(
            rodata_blocks=[(0x11000, b'\x01\x02\x03\x04\x05\x06')],
            words={0x11100: 0x12345678},
            writable_blocks=[(0x11004, 0x11006)],
        )
        self.assertTrue(mem.is_rodata(0x11000, 4))
        self.assertTrue(mem.is_rodata_addr(0x11000))
        self.assertFalse(mem.is_rodata(0x11003, 2))  # overlaps writable [0x11004, 0x11006)
        self.assertFalse(mem.is_rodata(0x11004, 1))
        self.assertTrue(mem.is_rodata(0x11100, 4))
        self.assertTrue(mem.is_rodata(0x11102, 2))
        self.assertFalse(mem.is_rodata(0x11102, 4))  # straddles past (addr & ~3) + 4
        self.assertFalse(mem.is_rodata(0x11000, 0))
        self.assertFalse(mem.is_rodata_addr(0x12000))

    def test_exact_first_preserved_with_larger_local_guard_and_guard_validation(self):
        # T5_phi_table style: static 2-entry MULTIEQUAL index -> Exact-First returns ONLY 2 targets
        # even when local_guard says upper_bound=5 and slot 2..4 contain invalid/extra targets.
        ro = struct.pack('<5I', 0x10060, 0x10080, 0xdeadbeef, 0x100c0, 0x100e0)
        mem = BlockMemory(rodata_blocks=[(0x11000, ro)])
        graph = {
            'alignment': 4,
            'root': 7,
            'local_guard': {'upper_bound': '0x5', 'cond_addr': 0x10010, 'op': 'BGEU'},
            'oracle_ctx': {
                'site_addr': 0x1002c,
                'prev_func_entry': 0x10000,
                'next_func_entry': '0x10100',
                'rodata_stakes': [0x11000, '0x11014'],
                'valid_text_ranges': [[0x10000, 0x10100]],
            },
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'constant': '4'},
                {'id': 2, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'constant': str(0x11000)},
                {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [3, 2]},
                {'id': 5, 'size': 4, 'constant': '0'},
                {'id': 7, 'size': 4, 'opcode': 'LOAD', 'inputs': [5, 4]},
            ],
        }
        res = evaluate(graph, memory=mem)
        self.assertEqual(res['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res['targets'], ['0x10060', '0x10080'])

        # Invalid local_guard op or negative upper_bound must raise ValueError
        bad_op = dict(graph, local_guard={'upper_bound': 2, 'cond_addr': '0x10010', 'op': 'BEQ'})
        with self.assertRaises(ValueError):
            evaluate(bad_op, memory=mem)
        bad_bound = dict(graph, local_guard={'upper_bound': -1, 'cond_addr': '0x10010', 'op': 'BLTU'})
        with self.assertRaises(ValueError):
            evaluate(bad_bound, memory=mem)

    def test_guarded_block_fallback_across_all_fallback_reasons(self):
        ro = struct.pack('<4I', 0x10080, 0x10060, 0x100a0, 0x100c0)
        mem = BlockMemory(rodata_blocks=[(0x11000, ro)])
        oracle = {
            'site_addr': '0x10040',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x10200',
            'rodata_stakes': ['0x11000', '0x11010'],
            'valid_text_ranges': [['0x10000', '0x10200']],
        }
        guard = {'upper_bound': 4, 'cond_addr': '0x10030', 'op': 'BLTU'}

        def make_graph(idx_nodes, idx_root, extra_nodes=(), root_wrap=None, **kw):
            nodes = list(idx_nodes) + [
                {'id': 100, 'size': 4, 'constant': '2'},
                {'id': 101, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [idx_root, 100]},
                {'id': 102, 'size': 4, 'constant': str(0x11000)},
                {'id': 103, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [102, 101]},
                {'id': 104, 'size': 4, 'constant': '0'},
                {'id': 105, 'size': 4, 'opcode': 'LOAD', 'inputs': [104, 103]},
                {'id': 106, 'size': 4, 'opcode': 'CAST', 'inputs': [105]},
                {'id': 107, 'size': 4, 'opcode': 'COPY', 'inputs': [106]},
            ] + list(extra_nodes)
            g = {
                'alignment': 4,
                'root': root_wrap if root_wrap is not None else 107,
                'local_guard': guard,
                'oracle_ctx': oracle,
                'nodes': nodes,
            }
            g.update(kw)
            return g

        expected = ['0x10060', '0x10080', '0x100a0', '0x100c0']

        # 1. UNSUPPORTED_INPUT
        g_input = make_graph([{'id': 0, 'size': 4, 'opcode': 'INPUT', 'storage': '(register, 0x2028, 4)'}], 0)
        self.assertEqual(evaluate(g_input, memory=mem)['targets'], expected)
        # Without local_guard and oracle_ctx -> re-raises original UNSUPPORTED_INPUT
        g_input_noguard = dict(g_input)
        del g_input_noguard['local_guard']
        del g_input_noguard['oracle_ctx']
        self.assertEqual(evaluate(g_input_noguard, memory=mem)['reason'], 'UNSUPPORTED_INPUT')

        # 2. UNSUPPORTED_CALL
        g_call = make_graph([{'id': 0, 'size': 4, 'opcode': 'CALL', 'inputs': []}], 0)
        self.assertEqual(evaluate(g_call, memory=mem)['targets'], expected)

        # 3. UNSUPPORTED_INDIRECT
        g_ind = make_graph([{'id': 0, 'size': 4, 'opcode': 'INDIRECT', 'inputs': []}], 0)
        self.assertEqual(evaluate(g_ind, memory=mem)['targets'], expected)

        # 4. CYCLE (loop induction idx = MULTIEQUAL(0, idx + 1))
        g_cycle = make_graph([
            {'id': 1, 'size': 4, 'constant': '0'},
            {'id': 2, 'size': 4, 'constant': '1'},
            {'id': 0, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [1, 3]},
            {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 2]},
        ], 0)
        self.assertEqual(evaluate(g_cycle, memory=mem)['targets'], expected)

        # 5. SET_LIMIT (> k_phi index fanout)
        c_nodes = [{'id': i, 'size': 4, 'constant': str(i)} for i in range(9)]
        c_nodes.append({'id': 9, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': list(range(9))})
        g_set = make_graph(c_nodes, 9)
        self.assertEqual(evaluate(g_set, memory=mem)['targets'], expected)

        # 6. BUDGET (deep index chain > budget=5)
        b_nodes = [{'id': 0, 'size': 4, 'constant': '1'}]
        for i in range(1, 10):
            b_nodes.append({'id': i, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [i - 1, 0]})
        g_budget = make_graph(b_nodes, 9)
        self.assertEqual(evaluate(g_budget, budget=5, memory=mem)['targets'], expected)

    def test_pointer_disp_offset_const_fold_strides_rodata_stakes_and_multiequal(self):
        # Table placed at 0x11050..0x11060; pab_base=0x11060 with disp_offset=-16 -> effective_base=0x11050
        # Extra entry at 0x11060 belongs to next table marked by rodata_stakes=[0x11060]
        ro_bytes = struct.pack('<5I', 0x10060, 0x10080, 0x100a0, 0x100c0, 0x100e0)
        mem = BlockMemory(rodata_blocks=[(0x11050, ro_bytes)])
        oracle = {
            'site_addr': '0x10040',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x10200',
            'rodata_stakes': ['0x11060'],
            'valid_text_ranges': [['0x10000', '0x10200']],
        }
        # upper_bound=10 > 4, but rodata_stakes stops scan at 0x11060 (4 entries)
        guard = {'upper_bound': 10, 'cond_addr': '0x10030', 'op': 'BLTU'}

        # Negative disp_offset via INT_SUB(0x11060, 16) + PTRADD/INT_MULT(idx, 4)
        g_disp = {
            'alignment': 4,
            'root': 7,
            'local_guard': guard,
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11060)},
                {'id': 1, 'size': 4, 'constant': '16'},
                {'id': 2, 'size': 4, 'opcode': 'INT_SUB', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'opcode': 'INPUT'},
                {'id': 4, 'size': 4, 'constant': '4'},
                {'id': 5, 'size': 4, 'opcode': 'INT_MULT', 'inputs': [3, 4]},
                {'id': 6, 'size': 4, 'opcode': 'PTRSUB', 'inputs': [2, 5]},
                {'id': 7, 'size': 4, 'opcode': 'LOAD', 'inputs': [1, 6]},
            ],
        }
        res_disp = evaluate(g_disp, memory=mem)
        self.assertEqual(res_disp['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_disp['targets'], ['0x10060', '0x10080', '0x100a0', '0x100c0'])

        # lui 0x11000 (not in rodata) + addi 0x50 (not in rodata) -> sum 0x11050 IS in rodata!
        # Plus PTRADD(base, idx, 4)
        g_fold = {
            'alignment': 4,
            'root': 6,
            'local_guard': {'upper_bound': 2, 'cond_addr': '0x10030', 'op': 'BGEU'},
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11000)},
                {'id': 1, 'size': 4, 'constant': str(0x50)},
                {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'opcode': 'INPUT'},
                {'id': 4, 'size': 4, 'constant': '4'},
                {'id': 5, 'size': 4, 'opcode': 'PTRADD', 'inputs': [2, 3, 4]},
                {'id': 6, 'size': 4, 'opcode': 'LOAD', 'inputs': [1, 5]},
            ],
        }
        self.assertEqual(evaluate(g_fold, memory=mem)['targets'], ['0x10060', '0x10080'])

        # MULTIEQUAL of LOADs: branch A static (Exact-First -> 0x10060), branch B dynamic (guarded -> 0x10060, 0x10080, 0x100a0, 0x100c0)
        g_multi = {
            'alignment': 4,
            'root': 12,
            'local_guard': guard,
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'constant': str(0x11050)},
                {'id': 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 1]},  # static Exact-First
                {'id': 3, 'size': 4, 'opcode': 'INPUT'},
                {'id': 4, 'size': 4, 'constant': '2'},
                {'id': 5, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [3, 4]},
                {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [1, 5]},
                {'id': 7, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 6]},  # dynamic Block-Fallback
                {'id': 12, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [2, 7]},
            ],
        }
        self.assertEqual(evaluate(g_multi, memory=mem)['targets'], ['0x10060', '0x10080', '0x100a0', '0x100c0'])

    def test_guarded_safety_and_oracle_refusals(self):
        ro = struct.pack('<4I', 0x10060, 0x10080, 0x10062, 0x100a0)
        ro_oob_text = struct.pack('<2I', 0x10060, 0x20000)
        ro_cross_fn = struct.pack('<2I', 0x10060, 0x10120)
        mem = BlockMemory(
            rodata_blocks=[
                (0x11000, ro),
                (0x11100, ro_oob_text),
                (0x11200, ro_cross_fn),
            ],
            writable_blocks=[(0x12000, 0x12100)],
        )
        oracle = {
            'site_addr': '0x10040',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x10100',
            'rodata_stakes': ['0x11000', '0x11100', '0x11200'],
            'valid_text_ranges': [['0x10000', '0x10200']],
        }
        guard = {'upper_bound': 4, 'cond_addr': '0x10030', 'op': 'BLTU'}

        # 6b without LOAD: jr a0 -> original refusal UNSUPPORTED_INPUT; T9 -> SET_LIMIT
        g_jr_a0 = {
            'alignment': 4,
            'root': 0,
            'local_guard': guard,
            'oracle_ctx': oracle,
            'nodes': [{'id': 0, 'size': 4, 'opcode': 'INPUT', 'storage': '(register, 0x2028, 4)'}],
        }
        self.assertEqual(evaluate(g_jr_a0, memory=mem)['reason'], 'UNSUPPORTED_INPUT')

        t9_nodes = [{'id': i, 'size': 4, 'constant': str(0x10000 + i * 4)} for i in range(9)]
        t9_nodes.append({'id': 9, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': list(range(9))})
        self.assertEqual(evaluate({'root': 9, 'local_guard': guard, 'nodes': t9_nodes}, memory=mem)['reason'], 'SET_LIMIT')

        # 6b with LOAD without .rodata pab_base: writable .data, heap/CALL, param-pointer
        for ptr_nodes, ptr_root in (
            ([{'id': 0, 'size': 4, 'constant': str(0x12000)},
              {'id': 1, 'size': 4, 'opcode': 'INPUT'},
              {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]}], 2),
            ([{'id': 0, 'size': 4, 'opcode': 'CALL', 'inputs': []},
              {'id': 1, 'size': 4, 'opcode': 'INPUT'},
              {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]}], 2),
            ([{'id': 0, 'size': 4, 'opcode': 'INPUT'}], 0),
        ):
            g_unsafe = {
                'alignment': 4,
                'root': 10,
                'local_guard': guard,
                'oracle_ctx': oracle,
                'nodes': ptr_nodes + [
                    {'id': 9, 'size': 4, 'constant': '0'},
                    {'id': 10, 'size': 4, 'opcode': 'LOAD', 'inputs': [9, ptr_root]},
                ],
            }
            self.assertEqual(evaluate(g_unsafe, memory=mem)['reason'], 'UNSAFE_MEMORY_LOAD')

        # Under local_guard, unaligned entry 0x10062 fails alignment=4 with INVALID_TABLE_TARGET, passes alignment=2
        g_unaligned_target = {
            'alignment': 4,
            'root': 4,
            'local_guard': guard,
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11000)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'constant': '0'},
                {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [3, 2]},
            ],
        }
        self.assertEqual(evaluate(g_unaligned_target, memory=mem)['reason'], 'INVALID_TABLE_TARGET')
        res_rvc = evaluate(dict(g_unaligned_target, alignment=2), memory=mem)
        self.assertEqual(res_rvc['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_rvc['targets'], ['0x10060', '0x10062', '0x10080', '0x100a0'])

        # Entry outside valid_text_ranges -> INVALID_TABLE_TARGET
        g_oob = {
            'alignment': 4,
            'root': 4,
            'local_guard': {'upper_bound': 2, 'cond_addr': '0x10030', 'op': 'BLTU'},
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11100)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'constant': '0'},
                {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [3, 2]},
            ],
        }
        self.assertEqual(evaluate(g_oob, memory=mem)['reason'], 'INVALID_TABLE_TARGET')

        # Entry inside .text [0x10000, 0x10200) but outside [prev_func_entry, next_func_entry) -> CROSS_FUNCTION_TARGET
        g_cross = dict(g_oob)
        g_cross['nodes'] = [
            {'id': 0, 'size': 4, 'constant': str(0x11200)},
            {'id': 1, 'size': 4, 'opcode': 'INPUT'},
            {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
            {'id': 3, 'size': 4, 'constant': '0'},
            {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [3, 2]},
        ]
        self.assertEqual(evaluate(g_cross, memory=mem)['reason'], 'CROSS_FUNCTION_TARGET')

        # Degenerate guard (upper_bound=0) -> EMPTY_OR_DEGENERATE_TABLE
        g_empty = dict(g_unaligned_target, local_guard={'upper_bound': 0, 'cond_addr': '0x10030', 'op': 'BLTU'})
        self.assertEqual(evaluate(g_empty, memory=mem)['reason'], 'EMPTY_OR_DEGENERATE_TABLE')

        # High unsigned 32-bit addresses (0x8000xxxx): lui 0x80005000 + addi -0x860 = 0x800047a0 in .rodata,
        # wrapped by INT_ZEXT(LOAD), with prev_func_entry == next_func_entry (cross-function check skipped)
        ro_hi = struct.pack('<2I', 0x80001060, 0x80001080)
        mem_hi = BlockMemory(rodata_blocks=[(0x800047a0, ro_hi)])
        g_hi = {
            'alignment': 4,
            'root': 7,
            'local_guard': {'upper_bound': 2, 'cond_addr': '0x80001020', 'op': 'BLTU'},
            'oracle_ctx': {
                'site_addr': '0x80001030',
                'prev_func_entry': '0x80001000',
                'next_func_entry': '0x80001000',
                'rodata_stakes': ['0x800047a0'],
                'valid_text_ranges': [['0x80001000', '0x80002000']],
            },
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x80005000)},
                {'id': 1, 'size': 4, 'constant': str((-0x860) & 0xFFFFFFFF)},
                {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'opcode': 'INPUT'},
                {'id': 4, 'size': 4, 'opcode': 'PTRADD', 'inputs': [2, 3, 8]},
                {'id': 8, 'size': 4, 'constant': '4'},
                {'id': 5, 'size': 4, 'constant': '0'},
                {'id': 6, 'size': 4, 'opcode': 'LOAD', 'inputs': [5, 4]},
                {'id': 7, 'size': 4, 'opcode': 'INT_ZEXT', 'inputs': [6]},
            ],
        }
        res_hi = evaluate(g_hi, memory=mem_hi)
        self.assertEqual(res_hi['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_hi['targets'], ['0x80001060', '0x80001080'])

        # Guarded MULTIEQUAL of two LOADs exceeding k_table=3 -> SET_LIMIT
        ro_t1 = struct.pack('<2I', 0x10060, 0x10080)
        ro_t2 = struct.pack('<2I', 0x100a0, 0x100c0)
        mem_split = BlockMemory(rodata_blocks=[(0x11000, ro_t1), (0x11100, ro_t2)])
        g_over_ktable = {
            'alignment': 4,
            'root': 10,
            'local_guard': {'upper_bound': 2, 'cond_addr': '0x10030', 'op': 'BLTU'},
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'constant': str(0x11000)},
                {'id': 2, 'size': 4, 'opcode': 'INPUT'},
                {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 3]},
                {'id': 5, 'size': 4, 'constant': str(0x11100)},
                {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [5, 2]},
                {'id': 7, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 6]},
                {'id': 10, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [4, 7]},
            ],
        }
        self.assertEqual(evaluate(g_over_ktable, memory=mem_split, k_table=3)['reason'], 'SET_LIMIT')

    def test_unguarded_load_reraises_original_and_ptradd_elem1_inner_stride(self):
        ro = struct.pack('<4I', 0x10060, 0x10080, 0x100a0, 0x100c0)
        mem = BlockMemory(rodata_blocks=[(0x11000, ro)], writable_blocks=[(0x12000, 0x12100)])

        # 1. Unguarded (local_guard is None) LOAD(0, INPUT) and LOAD(0, 0x12000 + INPUT)
        #    must re-raise original refusal (UNSUPPORTED_INPUT), NOT UNSAFE_MEMORY_LOAD
        g_param_unguarded = {
            'alignment': 4,
            'root': 2,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 1]},
            ],
        }
        self.assertEqual(evaluate(g_param_unguarded, memory=mem)['reason'], 'UNSUPPORTED_INPUT')

        g_data_unguarded = {
            'alignment': 4,
            'root': 4,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'constant': str(0x12000)},
                {'id': 2, 'size': 4, 'opcode': 'INPUT'},
                {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 3]},
            ],
        }
        self.assertEqual(evaluate(g_data_unguarded, memory=mem)['reason'], 'UNSUPPORTED_INPUT')

        # With local_guard present, both refuse UNSAFE_MEMORY_LOAD
        guard = {'upper_bound': 4, 'cond_addr': '0x10030', 'op': 'BLTU'}
        self.assertEqual(evaluate(dict(g_param_unguarded, local_guard=guard), memory=mem)['reason'], 'UNSAFE_MEMORY_LOAD')
        self.assertEqual(evaluate(dict(g_data_unguarded, local_guard=guard), memory=mem)['reason'], 'UNSAFE_MEMORY_LOAD')

        # 2. PTRADD(base, INT_LEFT(idx, 2), 1) must detect inner stride=4 (not elem=1)
        g_ptradd_elem1 = {
            'alignment': 4,
            'root': 7,
            'local_guard': guard,
            'oracle_ctx': {
                'site_addr': '0x10040',
                'prev_func_entry': '0x10000',
                'next_func_entry': '0x10200',
                'rodata_stakes': ['0x11000', '0x11010'],
                'valid_text_ranges': [['0x10000', '0x10200']],
            },
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11000)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'constant': '2'},
                {'id': 3, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'constant': '1'},
                {'id': 5, 'size': 4, 'opcode': 'PTRADD', 'inputs': [0, 3, 4]},
                {'id': 6, 'size': 4, 'constant': '0'},
                {'id': 7, 'size': 4, 'opcode': 'LOAD', 'inputs': [6, 5]},
            ],
        }
        res = evaluate(g_ptradd_elem1, memory=mem)
        self.assertEqual(res['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res['targets'], ['0x10060', '0x10080', '0x100a0', '0x100c0'])

    def test_stage3_class0_relative_tables_1_2_4_bytes_and_projection_ops(self):
        # 1) 1-byte signed relative table with RISC-V pab_base reused as Stage-3 Anchor (0x11000)
        #    Negative two's-complement offsets land back in .text [0x10f00, 0x11000)
        #    0x11000 + (-0x40 = 0xc0) = 0x10fc0; 0x11000 + (-0x20 = 0xe0) = 0x10fe0;
        #    0x11000 + (-0x10 = 0xf0) = 0x10ff0
        ro_1b = struct.pack('<3b', -0x40, -0x20, -0x10)
        # 2) 2-byte unsigned scaled relative table: 0x10080 + (zext16(raw) << 1)
        #    raw = [0x0000, 0x0004, 0x0008] -> [0x10080, 0x10088, 0x10090]
        ro_2b = struct.pack('<3H', 0x0000, 0x0004, 0x0008)
        # 3) 4-byte signed relative table: 0x11020 + sext32(raw)
        #    0x11020 + (-0xfa0) = 0x10080; 0x11020 + (-0xf80) = 0x100a0
        ro_4b = struct.pack('<2i', -0xfa0, -0xf80)

        mem = BlockMemory(rodata_blocks=[
            (0x11000, ro_1b),
            (0x11010, ro_2b),
            (0x11020, ro_4b),
        ])
        oracle = {
            'site_addr': '0x10fc0',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x11000',
            'rodata_stakes': ['0x11000', '0x11010', '0x11020', '0x11028'],
            'valid_text_ranges': [['0x10000', '0x11000']],
        }

        # 1B Class-0 with pab_base == Stage-3 Anchor == 0x11000 + INT_SEXT
        g_1b = {
            'alignment': 4,
            'root': 6,
            'local_guard': {'upper_bound': 3, 'cond_addr': '0x10fa0', 'op': 'BLTU'},
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11000)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'constant': '0'},
                {'id': 4, 'size': 1, 'opcode': 'LOAD', 'inputs': [3, 2]},
                {'id': 5, 'size': 4, 'opcode': 'INT_SEXT', 'inputs': [4]},
                {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 5]},
            ],
        }
        res_1b = evaluate(g_1b, memory=mem)
        self.assertEqual(res_1b['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_1b['targets'], ['0x10fc0', '0x10fe0', '0x10ff0'])

        # Without local_guard and oracle_ctx -> re-raises original refusal (safety gate)
        g_1b_unguarded = dict(g_1b)
        del g_1b_unguarded['local_guard']
        del g_1b_unguarded['oracle_ctx']
        self.assertEqual(evaluate(g_1b_unguarded, memory=mem)['reason'], 'UNSUPPORTED_INPUT')

        # 2B Class-0 with INT_ZEXT + INT_LEFT(1) + PTRSUB(anchor, scaled) + COPY/CAST
        g_2b = {
            'alignment': 4,
            'root': 11,
            'local_guard': {'upper_bound': 3, 'cond_addr': '0x10060', 'op': 'BLTU'},
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11010)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'constant': '1'},
                {'id': 3, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 3]},
                {'id': 5, 'size': 4, 'constant': '0'},
                {'id': 6, 'size': 2, 'opcode': 'LOAD', 'inputs': [5, 4]},
                {'id': 7, 'size': 4, 'opcode': 'INT_ZEXT', 'inputs': [6]},
                {'id': 8, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [7, 2]},
                {'id': 9, 'size': 4, 'constant': str(0x10080)},
                {'id': 10, 'size': 4, 'opcode': 'PTRSUB', 'inputs': [9, 8]},
                {'id': 11, 'size': 4, 'opcode': 'COPY', 'inputs': [10]},
            ],
        }
        res_2b = evaluate(g_2b, memory=mem)
        self.assertEqual(res_2b['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_2b['targets'], ['0x10080', '0x10088', '0x10090'])

        # 4B Class-0 with INT_ADD(pab_base, INT_SEXT(LOAD_4B))
        g_4b = {
            'alignment': 4,
            'root': 7,
            'local_guard': {'upper_bound': 2, 'cond_addr': '0x10060', 'op': 'BLTU'},
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11020)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'constant': '2'},
                {'id': 3, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 3]},
                {'id': 5, 'size': 4, 'constant': '0'},
                {'id': 6, 'size': 4, 'opcode': 'LOAD', 'inputs': [5, 4]},
                {'id': 7, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [6, 0]},
            ],
        }
        res_4b = evaluate(g_4b, memory=mem)
        self.assertEqual(res_4b['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_4b['targets'], ['0x10080', '0x100a0'])

        # Additional Stage-3 ops: INT_SUB (anchor - expr and expr - const), INT_MULT, SUBPIECE, PTRADD
        # Table at 0x11010 has [0x0000, 0x0004, 0x0008] (2B) -> SUBPIECE(ZEXT(LOAD), 0) * 4
        # 0x10100 - (raw * 4) = [0x10100, 0x100f0, 0x100e0]
        g_ops = {
            'alignment': 4,
            'root': 13,
            'local_guard': {'upper_bound': 3, 'cond_addr': '0x10060', 'op': 'BLTU'},
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11010)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'constant': '1'},
                {'id': 3, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 3]},
                {'id': 5, 'size': 4, 'constant': '0'},
                {'id': 6, 'size': 2, 'opcode': 'LOAD', 'inputs': [5, 4]},
                {'id': 7, 'size': 4, 'opcode': 'CAST', 'inputs': [6]},
                {'id': 8, 'size': 2, 'opcode': 'SUBPIECE', 'inputs': [7, 5]},
                {'id': 9, 'size': 4, 'opcode': 'INT_ZEXT', 'inputs': [8]},
                {'id': 10, 'size': 4, 'constant': '4'},
                {'id': 11, 'size': 4, 'opcode': 'INT_MULT', 'inputs': [10, 9]},
                {'id': 12, 'size': 4, 'constant': str(0x10100)},
                {'id': 13, 'size': 4, 'opcode': 'INT_SUB', 'inputs': [12, 11]},
            ],
        }
        res_ops = evaluate(g_ops, memory=mem)
        self.assertEqual(res_ops['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_ops['targets'], ['0x100e0', '0x100f0', '0x10100'])

        # PTRADD(anchor, LOAD_2B_zext, 2) - 4 -> 0x10080 + [0, 4, 8]*2 - 4 = [0x1007c, 0x10084, 0x1008c]
        g_ptradd_sub = {
            'alignment': 4,
            'root': 12,
            'local_guard': {'upper_bound': 3, 'cond_addr': '0x10060', 'op': 'BLTU'},
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11010)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'constant': '1'},
                {'id': 3, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 3]},
                {'id': 5, 'size': 4, 'constant': '0'},
                {'id': 6, 'size': 2, 'opcode': 'LOAD', 'inputs': [5, 4]},
                {'id': 7, 'size': 4, 'opcode': 'INT_ZEXT', 'inputs': [6]},
                {'id': 8, 'size': 4, 'constant': str(0x10080)},
                {'id': 9, 'size': 4, 'constant': '2'},
                {'id': 10, 'size': 4, 'opcode': 'PTRADD', 'inputs': [8, 7, 9]},
                {'id': 11, 'size': 4, 'constant': '4'},
                {'id': 12, 'size': 4, 'opcode': 'INT_SUB', 'inputs': [10, 11]},
            ],
        }
        res_ptradd = evaluate(g_ptradd_sub, memory=mem)
        self.assertEqual(res_ptradd['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_ptradd['targets'], ['0x1007c', '0x10084', '0x1008c'])

    def test_stage3_multi_anchor_multiequal_and_bound(self):
        class CountingBlockMemory(BlockMemory):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.read_calls = 0

            def read_entry(self, addr, size):
                self.read_calls += 1
                return super().read_entry(addr, size)

        ro_1b = struct.pack('<2b', 0x04, -4)  # +4, -4
        mem = CountingBlockMemory(rodata_blocks=[(0x11000, ro_1b)])
        oracle = {
            'site_addr': '0x10040',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x10300',
            'rodata_stakes': ['0x11000', '0x11002'],
            'valid_text_ranges': [['0x10000', '0x10300']],
        }
        # Anchor = MULTIEQUAL(0x10080, 0x10180), table = [+4, -4] -> 4 targets
        g_multi_anchor = {
            'alignment': 4,
            'root': 8,
            'local_guard': {'upper_bound': 2, 'cond_addr': '0x10030', 'op': 'BLTU'},
            'oracle_ctx': oracle,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11000)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'constant': '0'},
                {'id': 4, 'size': 1, 'opcode': 'LOAD', 'inputs': [3, 2]},
                {'id': 5, 'size': 4, 'opcode': 'INT_SEXT', 'inputs': [4]},
                {'id': 6, 'size': 4, 'constant': str(0x10080)},
                {'id': 7, 'size': 4, 'constant': str(0x10180)},
                {'id': 9, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [6, 7]},
                {'id': 8, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [9, 5]},
            ],
        }
        res = evaluate(g_multi_anchor, memory=mem)
        self.assertEqual(res['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res['targets'], ['0x1007c', '0x10084', '0x1017c', '0x10184'])
        self.assertEqual(mem.read_calls, 2)

        # Multi-anchor bound: max_entries * A > k_table -> SET_LIMIT with 0 reads before scanning
        mem.read_calls = 0
        g_over_bound = dict(g_multi_anchor, local_guard={'upper_bound': 150, 'cond_addr': '0x10030', 'op': 'BLTU'})
        res_over = evaluate(g_over_bound, memory=mem, k_table=256)
        self.assertEqual(res_over['status'], 'REFUSED')
        self.assertEqual(res_over['reason'], 'SET_LIMIT')
        self.assertEqual(mem.read_calls, 0)

        # Ternary PTRADD constant product > eff_k_phi -> SET_LIMIT with 0 reads
        mem.read_calls = 0
        g_ptradd_const_limit = {
            'alignment': 4,
            'root': 14,
            'local_guard': {'upper_bound': 2, 'cond_addr': '0x10030', 'op': 'BLTU'},
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x11000)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
                {'id': 3, 'size': 4, 'constant': '0'},
                {'id': 4, 'size': 1, 'opcode': 'LOAD', 'inputs': [3, 2]},
                {'id': 5, 'size': 4, 'opcode': 'INT_SEXT', 'inputs': [4]},
                {'id': 6, 'size': 4, 'constant': str(0x10080)},
                {'id': 7, 'size': 4, 'constant': str(0x10100)},
                {'id': 8, 'size': 4, 'constant': str(0x10180)},
                {'id': 9, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [6, 7, 8]},
                {'id': 10, 'size': 4, 'constant': '1'},
                {'id': 11, 'size': 4, 'constant': '2'},
                {'id': 12, 'size': 4, 'constant': '4'},
                {'id': 13, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [10, 11, 12]},
                {'id': 14, 'size': 4, 'opcode': 'PTRADD', 'inputs': [9, 5, 13]},
            ],
        }
        res_ptradd_lim = evaluate(g_ptradd_const_limit, memory=mem, k_phi=8)
        self.assertEqual(res_ptradd_lim['status'], 'REFUSED')
        self.assertEqual(res_ptradd_lim['reason'], 'SET_LIMIT')
        self.assertEqual(mem.read_calls, 0)

    def test_stage3_multiequal_merges_distinct_tables_and_static_branches(self):
        # Branch 1: 1B signed table (6 entries): 0x10080 + sext8(raw)
        # raw = [-16, -12, -8, 0, 4, 8] -> [0x10070, 0x10074, 0x10078, 0x10080, 0x10084, 0x10088]
        ro_1b = struct.pack('<6b', -16, -12, -8, 0, 4, 8)
        # Branch 2: 2B unsigned scaled table (6 entries): 0x10100 + (zext16(raw) << 1)
        # raw = [0, 2, 4, 6, 8, 10] -> [0x10100, 0x10104, 0x10108, 0x1010c, 0x10110, 0x10114]
        ro_2b = struct.pack('<6H', 0, 2, 4, 6, 8, 10)
        mem = BlockMemory(rodata_blocks=[(0x11000, ro_1b), (0x11020, ro_2b)])
        oracle = {
            'site_addr': '0x10040',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x10200',
            'rodata_stakes': ['0x11000', '0x11006', '0x11020', '0x1102c'],
            'valid_text_ranges': [['0x10000', '0x10200']],
        }
        guard = {'upper_bound': 6, 'cond_addr': '0x10030', 'op': 'BLTU'}

        base_nodes = [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'opcode': 'INPUT'},
            # Branch 1: 1B signed
            {'id': 2, 'size': 4, 'constant': str(0x11000)},
            {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [2, 1]},
            {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 3]},
            # fix id 4 size to 1:
        ]
        base_nodes[4] = {'id': 4, 'size': 1, 'opcode': 'LOAD', 'inputs': [0, 3]}
        base_nodes.extend([
            {'id': 5, 'size': 4, 'opcode': 'INT_SEXT', 'inputs': [4]},
            {'id': 6, 'size': 4, 'constant': str(0x10080)},
            {'id': 7, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [6, 5]},
            # Branch 2: 2B zext << 1
            {'id': 8, 'size': 4, 'constant': str(0x11020)},
            {'id': 9, 'size': 4, 'constant': '1'},
            {'id': 10, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [1, 9]},
            {'id': 11, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [8, 10]},
            {'id': 12, 'size': 2, 'opcode': 'LOAD', 'inputs': [0, 11]},
            {'id': 13, 'size': 4, 'opcode': 'INT_ZEXT', 'inputs': [12]},
            {'id': 14, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [13, 9]},
            {'id': 15, 'size': 4, 'constant': str(0x10100)},
            {'id': 16, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [15, 14]},
            # Merge both tables
            {'id': 17, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [7, 16]},
        ])
        g_dual = {
            'alignment': 4,
            'root': 17,
            'local_guard': guard,
            'oracle_ctx': oracle,
            'nodes': base_nodes,
        }
        res_dual = evaluate(g_dual, memory=mem)
        self.assertEqual(res_dual['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(len(res_dual['targets']), 12)
        self.assertEqual(
            res_dual['targets'],
            [
                '0x10070', '0x10074', '0x10078', '0x10080', '0x10084', '0x10088',
                '0x10100', '0x10104', '0x10108', '0x1010c', '0x10110', '0x10114',
            ],
        )

        # Total > k_table refused with SET_LIMIT
        res_limit = evaluate(g_dual, memory=mem, k_table=11)
        self.assertEqual(res_limit['status'], 'REFUSED')
        self.assertEqual(res_limit['reason'], 'SET_LIMIT')

        # Mixing Exact-First static branch + table branch in MULTIEQUAL
        nodes_mix = list(base_nodes) + [
            {'id': 18, 'size': 4, 'constant': str(0x10180)},
            {'id': 19, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [18, 7, 16]},
        ]
        res_mix = evaluate({'alignment': 4, 'root': 19, 'local_guard': guard, 'oracle_ctx': oracle, 'nodes': nodes_mix}, memory=mem)
        self.assertEqual(res_mix['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(len(res_mix['targets']), 13)
        self.assertIn('0x10180', res_mix['targets'])

        # Unaligned Exact-First static branch mixed with table branch refuses RV32_ALIGNMENT
        nodes_bad_static = list(base_nodes) + [
            {'id': 20, 'size': 4, 'constant': str(0x10182)},
            {'id': 21, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [20, 7]},
        ]
        res_bad_static = evaluate({'alignment': 4, 'root': 21, 'local_guard': guard, 'oracle_ctx': oracle, 'nodes': nodes_bad_static}, memory=mem)
        self.assertEqual(res_bad_static['status'], 'REFUSED')
        self.assertEqual(res_bad_static['reason'], 'RV32_ALIGNMENT')

        # MULTIEQUAL below shared Stage-3 anchor: 0x10080 + MULTIEQUAL(const_0x40, INT_SEXT(LOAD_1B))
        nodes_shared_anchor = [
            {'id': 0, 'size': 4, 'constant': '0'},
            {'id': 1, 'size': 4, 'opcode': 'INPUT'},
            {'id': 2, 'size': 4, 'constant': str(0x11000)},
            {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [2, 1]},
            {'id': 4, 'size': 1, 'opcode': 'LOAD', 'inputs': [0, 3]},
            {'id': 5, 'size': 4, 'opcode': 'INT_SEXT', 'inputs': [4]},
            {'id': 6, 'size': 4, 'constant': '0x40'},
            {'id': 7, 'size': 4, 'opcode': 'MULTIEQUAL', 'inputs': [6, 5]},
            {'id': 8, 'size': 4, 'constant': str(0x10080)},
            {'id': 9, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [8, 7]},
        ]
        res_shared = evaluate({'alignment': 4, 'root': 9, 'local_guard': guard, 'oracle_ctx': oracle, 'nodes': nodes_shared_anchor}, memory=mem)
        self.assertEqual(res_shared['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_shared['targets'], ['0x10070', '0x10074', '0x10078', '0x10080', '0x10084', '0x10088', '0x100c0'])

    def test_stage3_multi_dynamic_and_unsupported_op_zero_reads(self):
        class CountingBlockMemory(BlockMemory):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.read_calls = 0

            def read_entry(self, addr, size):
                self.read_calls += 1
                return super().read_entry(addr, size)

        ro_1 = struct.pack('<2i', 0x0, 0x4)
        ro_2 = struct.pack('<2i', 0x8, 0xc)
        mem = CountingBlockMemory(rodata_blocks=[(0x11000, ro_1), (0x11100, ro_2)])
        guard = {'upper_bound': 2, 'cond_addr': '0x10030', 'op': 'BLTU'}

        # 1) INT_ADD(unknown_reg, LOAD(ptr)) -> STAGE3_MULTI_DYNAMIC with 0 read_entry calls
        g_unk_plus_load = {
            'alignment': 4,
            'root': 6,
            'local_guard': guard,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'constant': str(0x11000)},
                {'id': 2, 'size': 4, 'opcode': 'INPUT', 'storage': '(register, 0x2028, 4)'},
                {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 3]},
                {'id': 5, 'size': 4, 'opcode': 'INPUT', 'storage': '(register, 0x2030, 4)'},
                {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [5, 4]},
            ],
        }
        res1 = evaluate(g_unk_plus_load, memory=mem)
        self.assertEqual(res1['status'], 'REFUSED')
        self.assertEqual(res1['reason'], 'STAGE3_MULTI_DYNAMIC')
        self.assertEqual(mem.read_calls, 0)

        # 2) INT_ADD(LOAD(ptr1), LOAD(ptr2)) -> STAGE3_MULTI_DYNAMIC with 0 read_entry calls
        mem.read_calls = 0
        g_load_plus_load = {
            'alignment': 4,
            'root': 9,
            'local_guard': guard,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'constant': str(0x11000)},
                {'id': 2, 'size': 4, 'opcode': 'INPUT'},
                {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 3]},
                {'id': 5, 'size': 4, 'constant': str(0x11100)},
                {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [5, 2]},
                {'id': 7, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 6]},
                {'id': 9, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [4, 7]},
            ],
        }
        res2 = evaluate(g_load_plus_load, memory=mem)
        self.assertEqual(res2['status'], 'REFUSED')
        self.assertEqual(res2['reason'], 'STAGE3_MULTI_DYNAMIC')
        self.assertEqual(mem.read_calls, 0)

        # 3) Nested multi-dynamic: INT_ADD(const, INT_ADD(unknown, LOAD(ptr))) -> STAGE3_MULTI_DYNAMIC with 0 reads
        mem.read_calls = 0
        nodes_nested = list(g_unk_plus_load['nodes']) + [
            {'id': 7, 'size': 4, 'constant': str(0x10080)},
            {'id': 8, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [7, 6]},
        ]
        res3 = evaluate({'alignment': 4, 'root': 8, 'local_guard': guard, 'nodes': nodes_nested}, memory=mem)
        self.assertEqual(res3['status'], 'REFUSED')
        self.assertEqual(res3['reason'], 'STAGE3_MULTI_DYNAMIC')
        self.assertEqual(mem.read_calls, 0)

        # 4) Unsupported op above LOAD (INT_XOR(LOAD, const), const << LOAD) -> Sound Refusal with 0 reads
        mem.read_calls = 0
        g_xor = {
            'alignment': 4,
            'root': 6,
            'local_guard': guard,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': '0'},
                {'id': 1, 'size': 4, 'constant': str(0x11000)},
                {'id': 2, 'size': 4, 'opcode': 'INPUT'},
                {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [1, 2]},
                {'id': 4, 'size': 4, 'opcode': 'LOAD', 'inputs': [0, 3]},
                {'id': 5, 'size': 4, 'constant': str(0x10080)},
                {'id': 6, 'size': 4, 'opcode': 'INT_XOR', 'inputs': [4, 5]},
            ],
        }
        res_xor = evaluate(g_xor, memory=mem)
        self.assertEqual(res_xor['status'], 'REFUSED')
        self.assertEqual(res_xor['reason'], 'UNSUPPORTED_INPUT')
        self.assertEqual(mem.read_calls, 0)

        mem.read_calls = 0
        g_shift_amt_dyn = dict(g_xor)
        g_shift_amt_dyn['nodes'] = g_xor['nodes'][:-1] + [
            {'id': 6, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [5, 4]},
        ]
        res_shift = evaluate(g_shift_amt_dyn, memory=mem)
        self.assertEqual(res_shift['status'], 'REFUSED')
        self.assertEqual(res_shift['reason'], 'UNSUPPORTED_INPUT')
        self.assertEqual(mem.read_calls, 0)

        # 5) Non-LOAD leaf reached without hitting LOAD: INT_ADD(0x10080, INPUT) -> Sound Refusal
        mem.read_calls = 0
        g_non_load = {
            'alignment': 4,
            'root': 2,
            'local_guard': guard,
            'nodes': [
                {'id': 0, 'size': 4, 'constant': str(0x10080)},
                {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
            ],
        }
        res_non_load = evaluate(g_non_load, memory=mem)
        self.assertEqual(res_non_load['status'], 'REFUSED')
        self.assertEqual(res_non_load['reason'], 'UNSUPPORTED_INPUT')
        self.assertEqual(mem.read_calls, 0)

    def test_stage3_projected_target_validation_in_scan_loop(self):
        # 1) Projected anchor (0x10080) + sext8(-0x84? no, i8 min is -128=-0x80 -> 0x10000; use anchor 0x10040 + (-0x50) = 0xfff0 < 0x10000!)
        # 2) Projected anchor (0x10040) + sext8(+0x7c) = 0x100bc (inside [0x10000, 0x10200), outside [0x10000, 0x100a0) -> CROSS_FUNCTION_TARGET!)
        # 3) Projected anchor (0x10040) + sext8(+2) = 0x10042 (fails alignment=4 -> INVALID_TABLE_TARGET, passes alignment=2!)
        mem = BlockMemory(rodata_blocks=[
            (0x11000, struct.pack('<2b', 0x04, -0x50)),  # +4 -> 0x10044 (ok), -0x50 -> 0xfff0 (outside .text!)
            (0x11010, struct.pack('<2b', 0x04, 0x7c)),   # +4 -> 0x10044 (ok), +0x7c -> 0x100bc (cross-function!)
            (0x11020, struct.pack('<2b', 0x04, 0x02)),   # +4 -> 0x10044 (ok), +2 -> 0x10042 (2-aligned!)
        ])
        oracle = {
            'site_addr': '0x10030',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x100a0',
            'rodata_stakes': ['0x11000', '0x11010', '0x11020', '0x11030'],
            'valid_text_ranges': [['0x10000', '0x10200']],
        }
        guard = {'upper_bound': 2, 'cond_addr': '0x10020', 'op': 'BLTU'}

        def make_rel_graph(base_addr):
            return {
                'alignment': 4,
                'root': 7,
                'local_guard': guard,
                'oracle_ctx': oracle,
                'nodes': [
                    {'id': 0, 'size': 4, 'constant': '0'},
                    {'id': 1, 'size': 4, 'constant': str(base_addr)},
                    {'id': 2, 'size': 4, 'opcode': 'INPUT'},
                    {'id': 3, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [1, 2]},
                    {'id': 4, 'size': 1, 'opcode': 'LOAD', 'inputs': [0, 3]},
                    {'id': 5, 'size': 4, 'opcode': 'INT_SEXT', 'inputs': [4]},
                    {'id': 6, 'size': 4, 'constant': str(0x10040)},
                    {'id': 7, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [6, 5]},
                ],
            }

        res_oob = evaluate(make_rel_graph(0x11000), memory=mem)
        self.assertEqual(res_oob['status'], 'REFUSED')
        self.assertEqual(res_oob['reason'], 'INVALID_TABLE_TARGET')

        res_cross = evaluate(make_rel_graph(0x11010), memory=mem)
        self.assertEqual(res_cross['status'], 'REFUSED')
        self.assertEqual(res_cross['reason'], 'CROSS_FUNCTION_TARGET')

        res_align4 = evaluate(make_rel_graph(0x11020), memory=mem)
        self.assertEqual(res_align4['status'], 'REFUSED')
        self.assertEqual(res_align4['reason'], 'INVALID_TABLE_TARGET')

        res_align2 = evaluate(make_rel_graph(0x11020), memory=mem, alignment=2)
        self.assertEqual(res_align2['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_align2['targets'], ['0x10042', '0x10044'])

    def test_t05_unguarded_adjacent_tables_stake_stop_safety_gate_and_min_threshold(self):
        # picojpeg pattern: two adjacent tables in the same function [0x10000, 0x10300)
        # Table 1 at 0x11000 (3 entries), Table 2 at 0x1100c (3 entries) marked by rodata_stakes=[0x11000, 0x1100c]
        ro_t1 = struct.pack('<3I', 0x10060, 0x10080, 0x100a0)
        ro_t2 = struct.pack('<3I', 0x10120, 0x10140, 0x10160)
        ro_single = struct.pack('<1I', 0x10060)
        mem = BlockMemory(rodata_blocks=[
            (0x11000, ro_t1 + ro_t2),
            (0x11100, ro_single),
        ])
        oracle = {
            'site_addr': '0x10040',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x10300',
            'rodata_stakes': ['0x11000', '0x1100c', '0x11018', '0x11100', '0x11104'],
            'valid_text_ranges': [['0x10000', '0x10400']],
        }

        def make_unguarded_abs(base_addr, include_oracle=True):
            g = {
                'alignment': 4,
                'root': 6,
                'nodes': [
                    {'id': 0, 'size': 4, 'constant': str(base_addr)},
                    {'id': 1, 'size': 4, 'opcode': 'INPUT', 'storage': '(register, 0x2028, 4)'},
                    {'id': 2, 'size': 4, 'constant': '2'},
                    {'id': 3, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [1, 2]},
                    {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 3]},
                    {'id': 5, 'size': 4, 'constant': '0'},
                    {'id': 6, 'size': 4, 'opcode': 'LOAD', 'inputs': [5, 4]},
                ],
            }
            if include_oracle:
                g['oracle_ctx'] = oracle
            return g

        # Unguarded scan of Table 1 stops cleanly at 0x1100c without bleeding into Table 2
        res_t1 = evaluate(make_unguarded_abs(0x11000), memory=mem)
        self.assertEqual(res_t1['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_t1['targets'], ['0x10060', '0x10080', '0x100a0'])

        # Safety gate: local_guard is None AND oracle_ctx is None -> re-raises UNSUPPORTED_INPUT
        res_no_ctx = evaluate(make_unguarded_abs(0x11000, include_oracle=False), memory=mem)
        self.assertEqual(res_no_ctx['status'], 'REFUSED')
        self.assertEqual(res_no_ctx['reason'], 'UNSUPPORTED_INPUT')

        # EMPTY_OR_DEGENERATE_TABLE: unguarded with < 2 targets (1 target or 0 targets) -> refused
        res_single = evaluate(make_unguarded_abs(0x11100), memory=mem)
        self.assertEqual(res_single['status'], 'REFUSED')
        self.assertEqual(res_single['reason'], 'EMPTY_OR_DEGENERATE_TABLE')

        ro_zero_valid = struct.pack('<2I', 0xdeadbeef, 0x10060)
        mem_zero = BlockMemory(rodata_blocks=mem.rodata_blocks + [(0x11200, ro_zero_valid)])
        res_zero = evaluate(make_unguarded_abs(0x11200), memory=mem_zero)
        self.assertEqual(res_zero['status'], 'REFUSED')
        self.assertEqual(res_zero['reason'], 'EMPTY_OR_DEGENERATE_TABLE')

        # Guarded with 1 target still passes (min_targets=1 when local_guard is not None)
        g_single_guarded = make_unguarded_abs(0x11100)
        g_single_guarded['local_guard'] = {'upper_bound': 1, 'cond_addr': '0x10030', 'op': 'BLTU'}
        res_single_guarded = evaluate(g_single_guarded, memory=mem)
        self.assertEqual(res_single_guarded['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_single_guarded['targets'], ['0x10060'])

    def test_t05_propagatemark_backward_clamp_and_unreachable_hole_skip(self):
        # propagatemark (lgc.c): lw -20(a1) where pab_base = 0x11020, disp_offset = -20 -> effective_base = 0x1100c
        # Upper function freeobj occupies [0x10000, 0x10100); propagatemark occupies [0x10100, 0x10200);
        # Next function occupies [0x10200, 0x10300).
        # At 0x1100c..0x1101f (5 words before pab_base): entries point into freeobj (0x10040..0x10050 < prev_func_entry=0x10100)
        # At 0x11020 (pab_base): valid case 0x10120, Unreachable Hole 0x10200 (== next_func_entry -> SKIP!),
        #   valid case 0x10140, Unreachable Hole 0x10200 (SKIP!), valid case 0x10180, then next function body 0x10240 (> next -> STOP!)
        ro_freeobj_tail = struct.pack('<5I', 0x10040, 0x10044, 0x10048, 0x1004c, 0x10050)
        ro_propagatemark = struct.pack('<6I', 0x10120, 0x10200, 0x10140, 0x10200, 0x10180, 0x10240)
        # Second table at 0x1110c..0x11128 where effective_base (0x1110c) IS a valid entry inside [0x10100, 0x10200)
        ro_valid_neg_disp = struct.pack('<4I', 0x10110, 0x10130, 0x10150, 0x10240)
        mem = BlockMemory(rodata_blocks=[
            (0x1100c, ro_freeobj_tail + ro_propagatemark),
            (0x1110c, ro_valid_neg_disp),
        ])
        oracle = {
            'site_addr': '0x10118',
            'prev_func_entry': '0x10100',
            'next_func_entry': '0x10200',
            'rodata_stakes': ['0x1100c', '0x11020', '0x1110c'],
            'valid_text_ranges': [['0x10000', '0x10400']],
        }

        def make_neg_disp_graph(pab_base, disp_neg=20):
            return {
                'alignment': 4,
                'root': 8,
                'oracle_ctx': oracle,
                'nodes': [
                    {'id': 0, 'size': 4, 'constant': str(pab_base)},
                    {'id': 1, 'size': 4, 'constant': str(disp_neg)},
                    {'id': 2, 'size': 4, 'opcode': 'INT_SUB', 'inputs': [0, 1]},  # effective_base = pab_base - disp_neg
                    {'id': 3, 'size': 4, 'opcode': 'INPUT', 'storage': '(register, 0x2028, 4)'},
                    {'id': 4, 'size': 4, 'constant': '2'},
                    {'id': 5, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [3, 4]},
                    {'id': 6, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [2, 5]},
                    {'id': 7, 'size': 4, 'constant': '0'},
                    {'id': 8, 'size': 4, 'opcode': 'LOAD', 'inputs': [7, 6]},
                ],
            }

        # Clamps to pab_base=0x11020, skips 0x10200 holes, recovers 0x10120/0x10140/0x10180, stops at 0x10240
        res_clamp = evaluate(make_neg_disp_graph(0x11020, 20), memory=mem)
        self.assertEqual(res_clamp['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_clamp['targets'], ['0x10120', '0x10140', '0x10180'])
        audit_clamp = finite_set.audit_jump_table_targets(res_clamp['targets'], oracle)
        self.assertTrue(audit_clamp['clean'])
        self.assertEqual(audit_clamp['cross_function_targets'], [])

        # When effective_base probe SUCCEEDS (strictly inside [prev, next)), starts at effective_base without clamping
        res_noclamp = evaluate(make_neg_disp_graph(0x11114, 8), memory=mem)  # effective_base = 0x1110c
        self.assertEqual(res_noclamp['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_noclamp['targets'], ['0x10110', '0x10130', '0x10150'])

        # Guarded mode also SKIPs target == next_func_entry (Unreachable Hole) without raising CROSS_FUNCTION_TARGET
        g_guarded_hole = make_neg_disp_graph(0x11020, 0)
        g_guarded_hole['local_guard'] = {'upper_bound': 5, 'cond_addr': '0x10110', 'op': 'BLTU'}
        res_guarded_hole = evaluate(g_guarded_hole, memory=mem)
        self.assertEqual(res_guarded_hole['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_guarded_hole['targets'], ['0x10120', '0x10140', '0x10180'])

    def test_t05_zero_tail_padding_defense_and_rodata_eof_stop(self):
        # 1) Class 0 (anchor == pab_base = 0x11000 in .rodata): 3 valid 1B signed offsets + 0x00 tail padding + trailing byte
        #    0x11000 + [-0x40, -0x20, -0x10] = [0x10fc0, 0x10fe0, 0x10ff0]; then 0x00 -> 0x11000 (outside .text -> STOP)
        ro_class0 = struct.pack('<5b', -0x40, -0x20, -0x10, 0, -0x30)
        # 2) Class 1 (absolute 4B table): 2 valid targets + 0x00000000 tail padding + trailing valid target
        ro_class1 = struct.pack('<4I', 0x10060, 0x10080, 0x0, 0x100a0)
        # 3) Hand-written .text anchor (0x10080): [0, +4, +8, 0, 0, +16] -> single 0 at idx 0 is valid (0x10080),
        #    two consecutive 0x00 at idx 3..4 MUST STOP before idx 5 (+16 -> 0x10090)!
        ro_text_streak = struct.pack('<6b', 0, 4, 8, 0, 0, 16)
        # 4) Hand-written .text anchor == site_addr (0x10040): [+4, +8, 0, +16] -> 0 projects to site_addr -> STOP before +16!
        ro_text_site = struct.pack('<4b', 4, 8, 0, 16)
        # 5) Exact-size .rodata block with NO stakes after it (hits end of .rodata block cleanly -> STOP)
        ro_eof = struct.pack('<3I', 0x10060, 0x10080, 0x100a0)

        mem = BlockMemory(rodata_blocks=[
            (0x11000, ro_class0),
            (0x11020, ro_class1),
            (0x11040, ro_text_streak),
            (0x11060, ro_text_site),
            (0x11080, ro_eof),
        ])
        oracle = {
            'site_addr': '0x10040',
            'prev_func_entry': '0x10000',
            'next_func_entry': '0x11000',
            'rodata_stakes': [],
            'valid_text_ranges': [['0x10000', '0x11000']],
        }

        def make_rel_1b(base_addr, anchor_addr):
            return {
                'alignment': 4,
                'root': 7,
                'oracle_ctx': oracle,
                'nodes': [
                    {'id': 0, 'size': 4, 'constant': str(base_addr)},
                    {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                    {'id': 2, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 1]},
                    {'id': 3, 'size': 4, 'constant': '0'},
                    {'id': 4, 'size': 1, 'opcode': 'LOAD', 'inputs': [3, 2]},
                    {'id': 5, 'size': 4, 'opcode': 'INT_SEXT', 'inputs': [4]},
                    {'id': 6, 'size': 4, 'constant': str(anchor_addr)},
                    {'id': 7, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [6, 5]},
                ],
            }

        def make_abs_4b(base_addr):
            return {
                'alignment': 4,
                'root': 6,
                'oracle_ctx': oracle,
                'nodes': [
                    {'id': 0, 'size': 4, 'constant': str(base_addr)},
                    {'id': 1, 'size': 4, 'opcode': 'INPUT'},
                    {'id': 2, 'size': 4, 'constant': '2'},
                    {'id': 3, 'size': 4, 'opcode': 'INT_LEFT', 'inputs': [1, 2]},
                    {'id': 4, 'size': 4, 'opcode': 'INT_ADD', 'inputs': [0, 3]},
                    {'id': 5, 'size': 4, 'constant': '0'},
                    {'id': 6, 'size': 4, 'opcode': 'LOAD', 'inputs': [5, 4]},
                ],
            }

        # 1) Class 0 stops at 0x00 (does not read -0x30 after 0x00)
        res_c0 = evaluate(make_rel_1b(0x11000, 0x11000), memory=mem)
        self.assertEqual(res_c0['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_c0['targets'], ['0x10fc0', '0x10fe0', '0x10ff0'])

        # 2) Class 1 stops at 0x00000000 (does not read 0x100a0 after 0x0)
        res_c1 = evaluate(make_abs_4b(0x11020), memory=mem)
        self.assertEqual(res_c1['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_c1['targets'], ['0x10060', '0x10080'])

        # 3) Hand-written .text anchor stops at 0x00, 0x00 streak (does not read +16 -> 0x10090)
        res_streak = evaluate(make_rel_1b(0x11040, 0x10080), memory=mem)
        self.assertEqual(res_streak['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_streak['targets'], ['0x10080', '0x10084', '0x10088'])

        # 4) Hand-written .text anchor == site_addr stops on first raw_val == 0 (does not include site_addr or +16)
        res_site = evaluate(make_rel_1b(0x11060, 0x10040), memory=mem)
        self.assertEqual(res_site['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_site['targets'], ['0x10044', '0x10048'])

        # 5) Clean STOP at end of .rodata block (without rodata_stakes) instead of UNSAFE_MEMORY_LOAD
        res_eof = evaluate(make_abs_4b(0x11080), memory=mem)
        self.assertEqual(res_eof['status'], 'FINITE_UNDER_MODEL')
        self.assertEqual(res_eof['targets'], ['0x10060', '0x10080', '0x100a0'])

    def test_t05_audit_jump_table_targets_gate(self):
        oracle_dict = {
            'site_addr': '0x10118',
            'prev_func_entry': '0x10100',
            'next_func_entry': '0x10200',
            'rodata_stakes': ['0x11020'],
            'valid_text_ranges': [['0x10000', '0x10400']],
        }
        oracle_obj = finite_set.OracleContext(
            site_addr=0x10118,
            prev_func_entry=0x10100,
            next_func_entry=0x10200,
            rodata_stakes=(0x11020,),
            valid_text_ranges=((0x10000, 0x10400),),
        )

        # Clean: all targets inside [0x10100, 0x10200), mixed int/str, duplicates and unsorted
        clean_res = finite_set.audit_jump_table_targets(
            ['0x10180', 0x10100, '0x10140', 0x10140, 0x101fc],
            oracle_dict,
        )
        self.assertTrue(clean_res['clean'])
        self.assertEqual(clean_res['in_function_targets'], ['0x10100', '0x10140', '0x10180', '0x101fc'])
        self.assertEqual(clean_res['cross_function_targets'], [])

        # Dirty: includes < prev_func_entry (0x100fc), == next_func_entry (0x10200), and > next_func_entry (0x10240)
        dirty_res = finite_set.audit_jump_table_targets(
            [0x10240, '0x10120', 0x100fc, '0x10200', '0x10120', '0x100fc'],
            oracle_obj,
        )
        self.assertFalse(dirty_res['clean'])
        self.assertEqual(dirty_res['in_function_targets'], ['0x10120'])
        self.assertEqual(dirty_res['cross_function_targets'], ['0x100fc', '0x10200', '0x10240'])


if __name__ == '__main__':
    unittest.main()
