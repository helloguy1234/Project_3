"""Feasibility probe on REAL exported Ghidra def-use graphs, without Ghidra writes.

Implements Finite-Set Value Analysis on High P-code SSA under the Block Memory Model
(CompCert Leroy-Blazy JAR 2008 / BPA Kim et al. NDSS 2021).
Run after DumpRecovery.java. Unknowns, cycles and budget overflow refuse a result.
This is a small prototype, not a Ghidra extension or general soundness proof.
"""
import itertools
import math
import re
import struct


class Refuse(Exception):
    pass


_ENTRY_STRUCT_FORMATS = {1: '<B', 2: '<H', 4: '<I'}


class BlockMemory:
    """Block Memory Model partition M = M_code U M_rodata U M_data U M_stack U M_heap.

    Enforces that memory dereferences can only proceed from immutable static blocks
    (M_rodata). Any load from writable memory or unmapped regions is refused as
    UNSAFE_MEMORY_LOAD.
    """
    def __init__(self, rodata_blocks=None, words=None, writable_blocks=None):
        self.rodata_blocks = list(rodata_blocks or [])
        self.words = dict(words or {})
        self.writable_blocks = list(writable_blocks or [])

    @classmethod
    def from_elf_bytes(cls, elf_data):
        if not elf_data or len(elf_data) < 52 or not elf_data.startswith(b'\x7fELF'):
            return cls()
        phoff = struct.unpack_from('<I', elf_data, 28)[0]
        shoff = struct.unpack_from('<I', elf_data, 32)[0]
        phentsize = struct.unpack_from('<H', elf_data, 42)[0]
        phnum = struct.unpack_from('<H', elf_data, 44)[0]
        shentsize = struct.unpack_from('<H', elf_data, 46)[0]
        shnum = struct.unpack_from('<H', elf_data, 48)[0]

        has_sections = (
            shoff != 0
            and shnum != 0
            and shentsize >= 40
            and shoff + shnum * shentsize <= len(elf_data)
        )

        ro_blocks = []
        rw_blocks = []

        if phoff != 0 and phnum != 0 and phentsize >= 32 and phoff + phnum * phentsize <= len(elf_data):
            for idx in range(phnum):
                p = phoff + idx * phentsize
                ptype, poffset, pvaddr, _, pfilesz, pmemsz, pflags, _ = struct.unpack_from('<IIIIIIII', elf_data, p)
                if ptype != 1:  # PT_LOAD
                    continue
                if (pflags & 2) != 0:  # PF_W (writable segment, e.g. .data, .bss)
                    rw_size = max(pfilesz, pmemsz)
                    if rw_size > 0:
                        rw_blocks.append((pvaddr, pvaddr + rw_size))
                elif not has_sections and (pflags & 1) == 0 and (pflags & 4) != 0:  # PF_R only fallback
                    if pfilesz > 0 and poffset + pfilesz <= len(elf_data):
                        ro_blocks.append((pvaddr, elf_data[poffset : poffset + pfilesz]))

        if has_sections:
            for idx in range(shnum):
                s = shoff + idx * shentsize
                _, sh_type, sh_flags, sh_addr, sh_offset, sh_size, _, _, _, _ = struct.unpack_from('<IIIIIIIIII', elf_data, s)
                if (sh_flags & 0x2) == 0 or sh_size == 0:  # not SHF_ALLOC or empty
                    continue
                if (sh_flags & 0x1) != 0:  # SHF_WRITE
                    rw_blocks.append((sh_addr, sh_addr + sh_size))
                elif (sh_flags & 0x4) == 0 and sh_type != 8:  # not SHF_EXECINSTR and not SHT_NOBITS
                    if sh_offset + sh_size <= len(elf_data):
                        ro_blocks.append((sh_addr, elf_data[sh_offset : sh_offset + sh_size]))

        return cls(rodata_blocks=ro_blocks, writable_blocks=rw_blocks)

    @classmethod
    def from_dict(cls, mem_dict):
        if isinstance(mem_dict, BlockMemory):
            return mem_dict
        if not isinstance(mem_dict, dict):
            return cls()
        words = {}
        ro_blocks = []
        rw_blocks = []
        for k, v in mem_dict.items():
            if isinstance(k, int) and isinstance(v, int):
                words[k] = v
            elif k in ("rodata", "ro_blocks"):
                if isinstance(v, list):
                    ro_blocks.extend(v)
                elif isinstance(v, dict):
                    start = v.get("start", 0x11000)
                    data = v.get("bytes") or v.get("data") or b''
                    ro_blocks.append((start, data))
            elif k in ("writable", "data"):
                if isinstance(v, dict):
                    rw_blocks.append((v.get("start", 0x12000), v.get("end", 0x13000)))
        return cls(rodata_blocks=ro_blocks, words=words, writable_blocks=rw_blocks)

    def is_writable(self, addr, size=1):
        end_addr = addr + size
        for start, end in self.writable_blocks:
            if addr < end and end_addr > start:
                return True
        return False

    def is_rodata(self, addr, size=1):
        if size <= 0 or self.is_writable(addr, size):
            return False
        if (addr & ~3) in self.words and size <= 4 and (addr & 3) + size <= 4:
            return True
        for start, data in self.rodata_blocks:
            if start <= addr and addr + size <= start + len(data):
                return True
        return False

    def read_entry(self, addr, size):
        if size not in _ENTRY_STRUCT_FORMATS:
            raise Refuse("UNSUPPORTED_LOAD_SIZE")
        if addr % size != 0:
            raise Refuse("RV32_ALIGNMENT")
        if self.is_writable(addr, size):
            raise Refuse("UNSAFE_MEMORY_LOAD")
        fmt = _ENTRY_STRUCT_FORMATS[size]
        for start, data in self.rodata_blocks:
            if start <= addr and addr + size <= start + len(data):
                return struct.unpack_from(fmt, data, addr - start)[0]
        word_addr = addr & ~3
        if word_addr in self.words:
            shift = (addr & 3) * 8
            val_mask = (1 << (size * 8)) - 1
            return (self.words[word_addr] >> shift) & val_mask
        raise Refuse("UNSAFE_MEMORY_LOAD")

    def read_word(self, addr, alignment=4):
        if addr % alignment != 0:
            raise Refuse("RV32_ALIGNMENT")
        return self.read_entry(addr, 4)


RAM_STORAGE_RE = re.compile(r'\(ram,\s*(0x[0-9a-fA-F]+|\d+),\s*(\d+)\)')


def evaluate(graph, k=8, budget=200, max_depth=100, memory=None, alignment=None, k_phi=None, k_table=256):
    eff_k_phi = k if k_phi is None else k_phi
    if eff_k_phi < 1 or k_table < 1 or budget < 1 or max_depth < 1:
        raise ValueError("k_phi, k_table, budget and max_depth must be positive")

    if alignment is not None:
        req_align = alignment
    elif "alignment" in graph:
        req_align = int(graph["alignment"])
    elif graph.get("rvc") or graph.get("is_rvc"):
        req_align = 2
    else:
        req_align = 4

    if isinstance(memory, BlockMemory):
        block_model = memory
    elif isinstance(memory, dict):
        block_model = BlockMemory.from_dict(memory)
    elif graph.get("memory"):
        block_model = BlockMemory.from_dict(graph["memory"])
    elif graph.get("rodata"):
        block_model = BlockMemory.from_dict({"rodata": graph["rodata"]})
    else:
        block_model = BlockMemory()

    nodes = {n["id"]: n for n in graph["nodes"]}
    cache = {}
    active = set()
    visits = 0

    def visit(key, depth=0):
        nonlocal visits
        if key in active:
            raise Refuse("CYCLE")
        if key in cache:
            return cache[key]
        visits += 1
        if visits > budget or depth > max_depth:
            raise Refuse("BUDGET")

        n = nodes[key]
        width = n["size"] * 8
        mask = (1 << width) - 1

        if "constant" in n:
            values = {int(n["constant"]) & mask}
            ft = False
            limit = eff_k_phi
        else:
            op = n.get("opcode", "INPUT")
            storage = n.get("storage", "")
            if op == "INPUT":
                m = RAM_STORAGE_RE.match(storage)
                if m:
                    addr = int(m.group(1), 0)
                    ram_size = int(m.group(2))
                    val = block_model.read_entry(addr, ram_size)
                    values = {val & mask}
                    ft = False
                    limit = eff_k_phi
                else:
                    raise Refuse("UNSUPPORTED_INPUT")
            else:
                supported = {
                    "COPY", "CAST", "MULTIEQUAL",
                    "INT_ADD", "INT_SUB", "INT_MULT", "INT_AND", "INT_OR", "INT_XOR",
                    "INT_LEFT", "INT_RIGHT", "INT_SRIGHT",
                    "INT_ZEXT", "INT_SEXT",
                    "INT_NOTEQUAL", "INT_EQUAL",
                    "PTRADD", "PTRSUB",
                    "SUBPIECE",
                    "LOAD"
                }
                if op not in supported:
                    raise Refuse("UNSUPPORTED_" + op)
                active.add(key)
                try:
                    arg_results = [visit(j, depth + 1) for j in n.get("inputs", [])]
                finally:
                    active.remove(key)

                if op in {"COPY", "CAST", "INT_ZEXT"}:
                    arg_vals, ft = arg_results[0]
                    limit = k_table if ft else eff_k_phi
                    values = set(arg_vals)
                elif op == "INT_SEXT":
                    arg_vals, ft = arg_results[0]
                    limit = k_table if ft else eff_k_phi
                    bits = nodes[n["inputs"][0]]["size"] * 8
                    values = {v - (1 << bits) if v & (1 << (bits - 1)) else v for v in arg_vals}
                elif op == "MULTIEQUAL":
                    ft = any(r_ft for _, r_ft in arg_results)
                    limit = k_table if ft else eff_k_phi
                    values = set().union(*(v for v, _ in arg_results))
                elif op == "LOAD":
                    ptr_idx = 1 if len(n.get("inputs", [])) > 1 else 0
                    ptr_addrs, _ = arg_results[ptr_idx]
                    ft = True
                    limit = k_table
                    values = set()
                    for ptr_addr in ptr_addrs:
                        val = block_model.read_entry(ptr_addr, n["size"])
                        values.add(val & mask)
                        if len(values) > k_table:
                            raise Refuse("SET_LIMIT")
                else:
                    ft = any(r_ft for _, r_ft in arg_results)
                    limit = k_table if ft else eff_k_phi
                    if math.prod(len(v) for v, _ in arg_results) > limit:
                        raise Refuse("SET_LIMIT")
                    values = set()
                    for item in itertools.product(*(v for v, _ in arg_results)):
                        a, b, *rest = item
                        if op in {"INT_ADD", "PTRSUB"}:
                            v = a + b
                        elif op == "PTRADD":
                            v = a + b * rest[0]
                        elif op == "INT_SUB":
                            v = a - b
                        elif op == "INT_MULT":
                            v = a * b
                        elif op == "INT_AND":
                            v = a & b
                        elif op == "INT_OR":
                            v = a | b
                        elif op == "INT_XOR":
                            v = a ^ b
                        elif op == "INT_LEFT":
                            v = 0 if b >= width else a << b
                        elif op == "INT_RIGHT":
                            v = 0 if b >= width else a >> b
                        elif op == "INT_SRIGHT":
                            signed = a - (1 << width) if a & (1 << (width - 1)) else a
                            v = signed >> min(b, width)
                        elif op == "INT_NOTEQUAL":
                            v = 1 if a != b else 0
                        elif op == "INT_EQUAL":
                            v = 1 if a == b else 0
                        elif op == "SUBPIECE":
                            v = (a >> (b * 8)) & mask
                        values.add(v & mask)
                        if len(values) > limit:
                            raise Refuse("SET_LIMIT")
            values = {v & mask for v in values}

        if not values:
            raise Refuse("EMPTY_NO_REACHABILITY_PROOF")
        if len(values) > limit:
            raise Refuse("SET_LIMIT")
        res = (values, ft)
        cache[key] = res
        return res

    try:
        result, _ = visit(graph["root"])
        if any(v % req_align != 0 for v in result):
            raise Refuse("RV32_ALIGNMENT")
        return {"status": "FINITE_UNDER_MODEL", "targets": [hex(v) for v in sorted(result)], "visited": visits}
    except Refuse as exc:
        return {"status": "REFUSED", "reason": str(exc), "targets": [], "visited": visits}
