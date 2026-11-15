"""Feasibility probe on REAL exported Ghidra def-use graphs, without Ghidra writes.

Implements Finite-Set Value Analysis on High P-code SSA under the Block Memory Model
(CompCert Leroy-Blazy JAR 2008 / BPA Kim et al. NDSS 2021).
Run after DumpRecovery.java. Unknowns, cycles and budget overflow refuse a result.
This is a small prototype, not a Ghidra extension or general soundness proof.
"""
import itertools
from pathlib import Path
import re
import struct


class Refuse(Exception):
    pass


class BlockMemory:
    """Block Memory Model partition M = M_code U M_rodata U M_data U M_stack U M_heap.

    Enforces that memory dereferences can only proceed from immutable static blocks
    (M_rodata, defined as read-only ELF segments PF_R without PF_W).
    Any load from writable memory (PF_W) or unmapped regions is refused as UNSAFE_MEMORY_LOAD.
    """
    def __init__(self, rodata_blocks=None, words=None, writable_blocks=None):
        self.rodata_blocks = list(rodata_blocks or [])
        self.words = dict(words or {})
        self.writable_blocks = list(writable_blocks or [])

    @classmethod
    def from_elf_bytes(cls, elf_data):
        if not elf_data or not elf_data.startswith(b'\x7fELF'):
            return cls()
        phoff = struct.unpack_from('<I', elf_data, 28)[0]
        phnum = struct.unpack_from('<H', elf_data, 44)[0]
        phentsize = struct.unpack_from('<H', elf_data, 42)[0]
        ro_blocks = []
        rw_blocks = []
        words = {}
        for idx in range(phnum):
            p = phoff + idx * phentsize
            ptype, poffset, pvaddr, _, pfilesz, _, pflags, _ = struct.unpack_from('<IIIIIIII', elf_data, p)
            if ptype == 1:  # PT_LOAD
                if (pflags & 2):  # PF_W (writable segment, e.g. .data, .bss)
                    rw_blocks.append((pvaddr, pvaddr + pfilesz))
                elif (pflags & 1) == 0 and (pflags & 4):  # PF_R only (not PF_X) -> .rodata
                    data = elf_data[poffset : poffset + pfilesz]
                    ro_blocks.append((pvaddr, data))
                    for offset in range(0, len(data) - 3, 4):
                        word = struct.unpack_from('<I', data, offset)[0]
                        words[pvaddr + offset] = word
        return cls(rodata_blocks=ro_blocks, words=words, writable_blocks=rw_blocks)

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

    def is_writable(self, addr):
        for start, end in self.writable_blocks:
            if start <= addr < end:
                return True
        return False

    def is_rodata(self, addr):
        if self.is_writable(addr):
            return False
        if addr in self.words:
            return True
        for start, data in self.rodata_blocks:
            if start <= addr <= start + len(data) - 4:
                return True
        return False

    def read_word(self, addr, alignment=4):
        if addr % alignment != 0:
            raise Refuse("RV32_ALIGNMENT")
        if self.is_writable(addr):
            raise Refuse("UNSAFE_MEMORY_LOAD")
        if addr in self.words:
            return self.words[addr]
        for start, data in self.rodata_blocks:
            if start <= addr <= start + len(data) - 4:
                offset = addr - start
                return struct.unpack_from('<I', data, offset)[0]
        raise Refuse("UNSAFE_MEMORY_LOAD")


def _discover_elf_memory(program_name):
    if not program_name:
        return BlockMemory()
    clean_name = Path(program_name).name
    # Locate repo root dynamically
    p = Path(__file__).resolve()
    repo_root = p.parent
    for parent in p.parents:
        if (parent / "benchmark").is_dir():
            repo_root = parent
            break
    candidates = [
        repo_root / "benchmark/testcases" / clean_name.removesuffix(".elf") / clean_name,
        repo_root / "benchmark/rv32i-edgecases" / clean_name,
        repo_root / "benchmark/rv32i-extended" / clean_name,
    ]
    for c in candidates:
        if c.is_file():
            return BlockMemory.from_elf_bytes(c.read_bytes())
    return BlockMemory()


RAM_STORAGE_RE = re.compile(r'\(ram,\s*(0x[0-9a-fA-F]+|\d+),\s*(\d+)\)')


def evaluate(graph, k=8, budget=200, max_depth=100, memory=None, alignment=None):
    if k < 1 or budget < 1 or max_depth < 1:
        raise ValueError("k, budget and max_depth must be positive")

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
        block_model = _discover_elf_memory(graph.get("program"))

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
        else:
            op = n.get("opcode", "INPUT")
            storage = n.get("storage", "")
            if op == "INPUT":
                m = RAM_STORAGE_RE.match(storage)
                if m:
                    addr = int(m.group(1), 0)
                    val = block_model.read_word(addr, alignment=req_align)
                    values = {val & mask}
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
                    "LOAD"
                }
                if op not in supported:
                    raise Refuse("UNSUPPORTED_" + op)
                active.add(key)
                try:
                    args = [visit(j, depth + 1) for j in n.get("inputs", [])]
                finally:
                    active.remove(key)

                if op in {"COPY", "CAST", "INT_ZEXT"}:
                    values = set(args[0])
                elif op == "INT_SEXT":
                    bits = nodes[n["inputs"][0]]["size"] * 8
                    values = {v - (1 << bits) if v & (1 << (bits - 1)) else v for v in args[0]}
                elif op == "MULTIEQUAL":
                    values = set().union(*args)
                elif op == "LOAD":
                    ptr_idx = 1 if len(n.get("inputs", [])) > 1 else 0
                    ptr_addrs = args[ptr_idx]
                    values = set()
                    for ptr_addr in ptr_addrs:
                        val = block_model.read_word(ptr_addr, alignment=req_align)
                        values.add(val & mask)
                        if len(values) > k:
                            raise Refuse("SET_LIMIT")
                else:
                    values = set()
                    for item in itertools.product(*args):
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
                        values.add(v & mask)
                        if len(values) > k:
                            raise Refuse("SET_LIMIT")
            values = {v & mask for v in values}

        if not values:
            raise Refuse("EMPTY_NO_REACHABILITY_PROOF")
        if len(values) > k:
            raise Refuse("SET_LIMIT")
        cache[key] = values
        return values

    try:
        result = visit(graph["root"])
        if any(v % req_align != 0 for v in result):
            raise Refuse("RV32_ALIGNMENT")
        return {"status": "FINITE_UNDER_MODEL", "targets": [hex(v) for v in sorted(result)], "visited": visits}
    except Refuse as exc:
        return {"status": "REFUSED", "reason": str(exc), "targets": [], "visited": visits}
