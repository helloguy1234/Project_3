"""Feasibility probe on REAL exported Ghidra def-use graphs, without Ghidra writes.

Implements Finite-Set Value Analysis on High P-code SSA under the Block Memory Model
(CompCert Leroy-Blazy JAR 2008 / BPA Kim et al. NDSS 2021).
Run after DumpRecovery.java. Unknowns, cycles and budget overflow refuse a result.
This is a small prototype, not a Ghidra extension or general soundness proof.
"""
from dataclasses import dataclass
import itertools
import math
import re
import struct


class Refuse(Exception):
    pass


_ENTRY_STRUCT_FORMATS = {1: '<B', 2: '<H', 4: '<I'}

FALLBACK_REASONS = frozenset({
    "UNSUPPORTED_INPUT",
    "UNSUPPORTED_CALL",
    "UNSUPPORTED_INDIRECT",
    "CYCLE",
    "SET_LIMIT",
    "BUDGET",
})


@dataclass(frozen=True)
class LocalGuard:
    upper_bound: int
    cond_addr: int = 0
    op: str = "BLTU"


@dataclass(frozen=True)
class OracleContext:
    site_addr: int = 0
    prev_func_entry: int = 0
    next_func_entry: int = 0
    rodata_stakes: tuple[int, ...] = ()
    valid_text_ranges: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class TablePointerInfo:
    pab_base: int
    effective_base: int
    disp_offset: int
    stride: int


U32_MASK = 0xFFFFFFFF


def _parse_int(val, what="integer/address"):
    if isinstance(val, bool):
        raise ValueError(f"{what} cannot be a boolean")
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        return int(val.strip(), 0)
    raise ValueError(f"Unsupported {what} value: {val!r}")


def _parse_u32(val):
    return _parse_int(val, "address") & U32_MASK


def _parse_local_guard(raw):
    if raw is None:
        return None
    if isinstance(raw, LocalGuard):
        return raw
    upper_bound = _parse_int(raw["upper_bound"], "upper_bound")
    if upper_bound < 0:
        raise ValueError(f"upper_bound must be non-negative: {upper_bound}")
    cond_addr = _parse_u32(raw.get("cond_addr", 0))
    op = raw["op"]
    if op not in {"BLTU", "BGEU"}:
        raise ValueError(f"local_guard op must be BLTU or BGEU, got: {op!r}")
    return LocalGuard(upper_bound=upper_bound, cond_addr=cond_addr, op=op)


def _parse_oracle_ctx(raw):
    if raw is None:
        return None
    if isinstance(raw, OracleContext):
        return raw
    site_addr = _parse_u32(raw.get("site_addr", 0))
    prev_func_entry = _parse_u32(raw.get("prev_func_entry", 0))
    next_func_entry = _parse_u32(raw.get("next_func_entry", 0))
    rodata_stakes = tuple(_parse_u32(s) for s in (raw.get("rodata_stakes") or ()))
    ranges = []
    for item in (raw.get("valid_text_ranges") or ()):
        if isinstance(item, dict):
            ranges.append((_parse_u32(item["start"]), _parse_u32(item["end"])))
        else:
            ranges.append((_parse_u32(item[0]), _parse_u32(item[1])))
    return OracleContext(
        site_addr=site_addr,
        prev_func_entry=prev_func_entry,
        next_func_entry=next_func_entry,
        rodata_stakes=rodata_stakes,
        valid_text_ranges=tuple(ranges),
    )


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
        if size <= 0 or addr < 0 or self.is_writable(addr, size):
            return False
        for start, data in self.rodata_blocks:
            if start <= addr and addr + size <= start + len(data):
                return True
        word_addr = addr & ~3
        if word_addr in self.words and addr + size <= word_addr + 4:
            return True
        return False

    def is_rodata_addr(self, addr):
        return self.is_rodata(addr, 1)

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


def _to_s32(val):
    val &= U32_MASK
    return val - 0x100000000 if (val & 0x80000000) else val


def _parse_node_constant(node):
    return _parse_int(node["constant"], "node constant")


def evaluate(graph, k=8, budget=200, max_depth=100, memory=None, alignment=None, k_phi=None, k_table=256):
    eff_k_phi = k if k_phi is None else k_phi
    if eff_k_phi < 1 or k_table < 1 or budget < 1 or max_depth < 1:
        raise ValueError("k_phi, k_table, budget and max_depth must be positive")

    local_guard = _parse_local_guard(graph.get("local_guard"))
    oracle_ctx = _parse_oracle_ctx(graph.get("oracle_ctx"))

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

    class _EvalState:
        __slots__ = ("cache", "active", "visits")

        def __init__(self):
            self.cache = {}
            self.active = set()
            self.visits = 0

    def visit(key, depth=0, state=None):
        if key in state.active:
            raise Refuse("CYCLE")
        if key in state.cache:
            return state.cache[key]
        state.visits += 1
        if state.visits > budget or depth > max_depth:
            raise Refuse("BUDGET")

        n = nodes[key]
        width = n["size"] * 8
        mask = (1 << width) - 1

        if "constant" in n:
            values = {_parse_node_constant(n) & mask}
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
                state.active.add(key)
                try:
                    arg_results = [visit(j, depth + 1, state) for j in n.get("inputs", [])]
                finally:
                    state.active.remove(key)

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
        state.cache[key] = res
        return res

    def _eval_single_const(node_id):
        try:
            vals, _ = visit(node_id, 0, _EvalState())
        except Refuse:
            return None
        if len(vals) == 1:
            return next(iter(vals))
        return None

    def _is_cyclic(target_id):
        stack = list(nodes[target_id].get("inputs", []))
        seen_ids = set()
        while stack:
            cur = stack.pop()
            if cur == target_id:
                return True
            if cur not in seen_ids:
                seen_ids.add(cur)
                stack.extend(nodes[cur].get("inputs", []))
        return False

    def _unwrap_transparent(node_id):
        seen_ids = set()
        cur = node_id
        while cur not in seen_ids:
            seen_ids.add(cur)
            n = nodes[cur]
            if "constant" in n:
                return cur
            op = n.get("opcode", "INPUT")
            inputs = n.get("inputs", [])
            if op in {"COPY", "CAST", "INT_ZEXT", "INT_SEXT"} and inputs:
                cur = inputs[0]
            else:
                return cur
        return cur

    def _detect_stride(node_id, seen_ids=None):
        seen_ids = set() if seen_ids is None else set(seen_ids)
        cur = _unwrap_transparent(node_id)
        if cur in seen_ids:
            return None
        seen_ids.add(cur)
        n = nodes[cur]
        if "constant" in n:
            return None
        op = n.get("opcode", "INPUT")
        inputs = n.get("inputs", [])
        if op == "INT_LEFT" and len(inputs) >= 2:
            shift = _eval_single_const(inputs[1])
            if shift in {0, 1, 2}:
                return 1 << shift
        elif op == "INT_MULT" and len(inputs) >= 2:
            m1 = _eval_single_const(inputs[1])
            if m1 in {1, 2, 4}:
                return m1
            m0 = _eval_single_const(inputs[0])
            if m0 in {1, 2, 4}:
                return m0
        elif op == "PTRADD" and len(inputs) >= 3:
            elem = _eval_single_const(inputs[2])
            if elem == 1:
                inner = _detect_stride(inputs[1], seen_ids)
                return inner if inner is not None else 1
            if elem in {2, 4}:
                return elem
        return None

    def _combine_paths(left_paths, right_paths):
        if len(left_paths) * len(right_paths) > eff_k_phi:
            raise Refuse("SET_LIMIT")
        combined = []
        for lc, ls in left_paths:
            for rc, rs in right_paths:
                combined.append((lc + rc, ls + rs))
        return combined

    def _collect_additive_paths(node_id, sign, active):
        if node_id in active:
            return [([], [])]
        n = nodes[node_id]
        if "constant" in n:
            mask = (1 << (n["size"] * 8)) - 1
            return [([(sign, _parse_node_constant(n) & mask)], [])]

        op = n.get("opcode", "INPUT")
        inputs = n.get("inputs", [])

        if op in {"COPY", "CAST", "INT_ZEXT"} and inputs:
            active.add(node_id)
            try:
                return _collect_additive_paths(inputs[0], sign, active)
            finally:
                active.remove(node_id)

        if op == "INT_SEXT" and inputs:
            if nodes[inputs[0]]["size"] < 4:
                c = _eval_single_const(node_id)
                if c is not None:
                    return [([(sign, c)], [])]
            active.add(node_id)
            try:
                return _collect_additive_paths(inputs[0], sign, active)
            finally:
                active.remove(node_id)

        if op in {"INT_ADD", "PTRSUB"} and len(inputs) >= 2:
            active.add(node_id)
            try:
                left = _collect_additive_paths(inputs[0], sign, active)
                right = _collect_additive_paths(inputs[1], sign, active)
                return _combine_paths(left, right)
            finally:
                active.remove(node_id)

        if op == "INT_SUB" and len(inputs) >= 2:
            active.add(node_id)
            try:
                left = _collect_additive_paths(inputs[0], sign, active)
                right = _collect_additive_paths(inputs[1], -sign, active)
                return _combine_paths(left, right)
            finally:
                active.remove(node_id)

        if op == "PTRADD" and len(inputs) >= 2:
            active.add(node_id)
            try:
                base_paths = _collect_additive_paths(inputs[0], sign, active)
            finally:
                active.remove(node_id)
            idx_c = _eval_single_const(inputs[1])
            elem_c = _eval_single_const(inputs[2]) if len(inputs) > 2 else 1
            if idx_c is not None and elem_c is not None:
                off = (_to_s32(idx_c) * _to_s32(elem_c)) & U32_MASK
                return [(consts + [(sign, off)], strides) for consts, strides in base_paths]
            if elem_c == 1:
                inner = _detect_stride(inputs[1])
                extra_strides = [inner if inner is not None else 1]
            elif elem_c in {2, 4}:
                extra_strides = [elem_c]
            else:
                extra_strides = []
            return [(consts, strides + extra_strides) for consts, strides in base_paths]

        if op == "MULTIEQUAL" and inputs:
            if _is_cyclic(node_id):
                return [([], [])]
            if len(inputs) > eff_k_phi:
                raise Refuse("SET_LIMIT")
            active.add(node_id)
            try:
                merged_paths = []
                for inp in inputs:
                    merged_paths.extend(_collect_additive_paths(inp, sign, active))
                    if len(merged_paths) > eff_k_phi:
                        raise Refuse("SET_LIMIT")
                return merged_paths
            finally:
                active.remove(node_id)

        c = _eval_single_const(node_id)
        if c is not None:
            return [([(sign, c)], [])]
        stride = _detect_stride(node_id)
        return [([], [stride] if stride is not None else [])]

    def _extract_table_pointers(ptr_id, default_stride):
        paths = _collect_additive_paths(ptr_id, 1, set())
        infos = []
        seen_infos = set()
        for const_terms, strides in paths:
            pab_idx = None
            for idx, (sign, c) in enumerate(const_terms):
                if sign > 0 and block_model.is_rodata(c):
                    pab_idx = idx
                    break
            if pab_idx is not None:
                pab_base = const_terms[pab_idx][1]
                disp_offset = 0
                for idx, (sign, val) in enumerate(const_terms):
                    if idx != pab_idx:
                        signed_val = _to_s32(val) if sign > 0 else _to_s32((-val) & U32_MASK)
                        disp_offset = _to_s32(disp_offset + signed_val)
            else:
                const_sum_u32 = sum((val if s > 0 else -val) for s, val in const_terms) & U32_MASK
                if const_terms and block_model.is_rodata(const_sum_u32):
                    pab_base = const_sum_u32
                    disp_offset = 0
                else:
                    raise Refuse("UNSAFE_MEMORY_LOAD")

            effective_base = (pab_base + disp_offset) & U32_MASK
            stride = strides[0] if strides else default_stride
            info = TablePointerInfo(
                pab_base=pab_base,
                effective_base=effective_base,
                disp_offset=disp_offset,
                stride=stride,
            )
            if info not in seen_infos:
                seen_infos.add(info)
                infos.append(info)
        return infos

    def _has_valid_unguarded_oracle():
        return oracle_ctx is not None and (
            bool(oracle_ctx.valid_text_ranges)
            or oracle_ctx.prev_func_entry < oracle_ctx.next_func_entry
        )

    def _probe_entry_strict(addr, entry_size, stage3_project, mask):
        try:
            raw_val = block_model.read_entry(addr, entry_size)
        except Refuse:
            return False
        projected = stage3_project(raw_val) if stage3_project is not None else [raw_val & mask]
        if not projected:
            return False
        for target in projected:
            if target % req_align != 0:
                return False
            if oracle_ctx is not None and oracle_ctx.valid_text_ranges:
                if not any(start <= target < end for start, end in oracle_ctx.valid_text_ranges):
                    return False
            if oracle_ctx is not None and oracle_ctx.prev_func_entry < oracle_ctx.next_func_entry:
                if not (oracle_ctx.prev_func_entry <= target < oracle_ctx.next_func_entry):
                    return False
        return True

    def _scan_table(ptr_info, entry_size, stage3_project=None, anchor_card=1):
        mask = (1 << (entry_size * 8)) - 1
        if local_guard is None and ptr_info.disp_offset < 0:
            if _probe_entry_strict(ptr_info.effective_base, entry_size, stage3_project, mask):
                start_addr = ptr_info.effective_base
            else:
                start_addr = ptr_info.pab_base
        else:
            start_addr = ptr_info.effective_base
        if local_guard is not None:
            max_entries = min(local_guard.upper_bound, k_table)
            if anchor_card > 1 and max_entries * anchor_card > k_table:
                raise Refuse("SET_LIMIT")
        else:
            if anchor_card > k_table:
                raise Refuse("SET_LIMIT")
            max_entries = k_table // max(1, anchor_card)
        rodata_stop = None
        if oracle_ctx is not None and oracle_ctx.rodata_stakes:
            after = [s for s in oracle_ctx.rodata_stakes if s > start_addr]
            if after:
                rodata_stop = min(after)

        valid_targets = set()
        zero_streak = 0
        for i in range(max_entries):
            entry_addr = (start_addr + i * ptr_info.stride) & U32_MASK
            if rodata_stop is not None and entry_addr + entry_size > rodata_stop:
                break
            try:
                raw_val = block_model.read_entry(entry_addr, entry_size)
            except Refuse as read_exc:
                if local_guard is None and str(read_exc) in {"UNSAFE_MEMORY_LOAD", "RV32_ALIGNMENT"}:
                    break
                raise
            projected = stage3_project(raw_val) if stage3_project is not None else [raw_val & mask]
            if local_guard is None:
                if raw_val == 0:
                    zero_streak += 1
                    if zero_streak >= 2:
                        break
                    if oracle_ctx is not None and oracle_ctx.site_addr != 0 and any(t == oracle_ctx.site_addr for t in projected):
                        break
                else:
                    zero_streak = 0
            entry_targets = []
            stop_scan = False
            for target in projected:
                if target % req_align != 0:
                    if local_guard is not None:
                        raise Refuse("INVALID_TABLE_TARGET")
                    stop_scan = True
                    break
                if oracle_ctx is not None and oracle_ctx.valid_text_ranges:
                    if not any(start <= target < end for start, end in oracle_ctx.valid_text_ranges):
                        if local_guard is not None:
                            raise Refuse("INVALID_TABLE_TARGET")
                        stop_scan = True
                        break
                if oracle_ctx is not None and oracle_ctx.prev_func_entry < oracle_ctx.next_func_entry:
                    if target == oracle_ctx.next_func_entry:
                        continue
                    if target < oracle_ctx.prev_func_entry or target > oracle_ctx.next_func_entry:
                        if local_guard is not None:
                            raise Refuse("CROSS_FUNCTION_TARGET")
                        stop_scan = True
                        break
                entry_targets.append(target)
            if stop_scan:
                break
            for target in entry_targets:
                valid_targets.add(target)
                if len(valid_targets) > k_table:
                    raise Refuse("SET_LIMIT")

        min_targets = 1 if local_guard is not None else 2
        if len(valid_targets) < min_targets:
            raise Refuse("EMPTY_OR_DEGENERATE_TABLE")
        return valid_targets

    def _apply_stage3_steps(initial_values, steps):
        vals = initial_values
        for step in reversed(steps):
            vals = step(vals)
        return vals

    def _make_stage3_step(op, node, const_by_pos, dyn_idx):
        inputs = node.get("inputs", [])
        width = node["size"] * 8
        out_mask = (1 << width) - 1
        if op in {"INT_ADD", "PTRSUB"} and len(inputs) == 2:
            consts = sorted(const_by_pos[1 - dyn_idx][0])
            return lambda vals, cs=consts, m=out_mask: list(dict.fromkeys((v + c) & m for v in vals for c in cs))
        if op == "INT_SUB" and len(inputs) == 2:
            consts = sorted(const_by_pos[1 - dyn_idx][0])
            if dyn_idx == 1:
                return lambda vals, cs=consts, m=out_mask: list(dict.fromkeys((c - v) & m for v in vals for c in cs))
            return lambda vals, cs=consts, m=out_mask: list(dict.fromkeys((v - c) & m for v in vals for c in cs))
        if op == "INT_LEFT" and len(inputs) == 2:
            if dyn_idx != 0:
                return None
            consts = sorted(const_by_pos[1][0])
            return lambda vals, cs=consts, w=width, m=out_mask: list(
                dict.fromkeys((0 if c >= w else (v << c)) & m for v in vals for c in cs)
            )
        if op == "INT_MULT" and len(inputs) == 2:
            consts = sorted(const_by_pos[1 - dyn_idx][0])
            return lambda vals, cs=consts, m=out_mask: list(dict.fromkeys((v * c) & m for v in vals for c in cs))
        if op == "SUBPIECE" and len(inputs) == 2:
            if dyn_idx != 0:
                return None
            consts = sorted(const_by_pos[1][0])
            return lambda vals, cs=consts, m=out_mask: list(dict.fromkeys((v >> (c * 8)) & m for v in vals for c in cs))
        if op == "PTRADD" and len(inputs) == 3:
            if dyn_idx == 2:
                return None
            if dyn_idx == 0:
                offsets = list(dict.fromkeys(
                    (b * e) & out_mask
                    for b in sorted(const_by_pos[1][0])
                    for e in sorted(const_by_pos[2][0])
                ))
                return lambda vals, offs=offsets, m=out_mask: list(dict.fromkeys((v + off) & m for v in vals for off in offs))
            pairs = [(a, e) for a in sorted(const_by_pos[0][0]) for e in sorted(const_by_pos[2][0])]
            return lambda vals, ps=pairs, m=out_mask: list(dict.fromkeys((a + v * e) & m for v in vals for a, e in ps))
        return None

    def _resolve_stage3(node_id, steps=(), factor_card=1, active=None):
        if active is None:
            active = set()
        if node_id in active:
            return None
        n = nodes[node_id]
        if "constant" in n:
            return None
        op = n.get("opcode", "INPUT")
        inputs = n.get("inputs", [])
        out_mask = (1 << (n["size"] * 8)) - 1

        if op in {"COPY", "CAST", "INT_ZEXT"} and inputs:
            step = lambda vals, m=out_mask: list(dict.fromkeys(v & m for v in vals))
            active.add(node_id)
            try:
                return _resolve_stage3(inputs[0], steps + (step,), factor_card, active)
            finally:
                active.remove(node_id)

        if op == "INT_SEXT" and inputs:
            in_bits = nodes[inputs[0]]["size"] * 8
            in_mask = (1 << in_bits) - 1
            sign_bit = 1 << (in_bits - 1)
            step = lambda vals, im=in_mask, sb=sign_bit, ib=in_bits, om=out_mask: list(
                dict.fromkeys((((v & im) - (1 << ib)) if ((v & im) & sb) else (v & im)) & om for v in vals)
            )
            active.add(node_id)
            try:
                return _resolve_stage3(inputs[0], steps + (step,), factor_card, active)
            finally:
                active.remove(node_id)

        if op == "LOAD":
            ptr_idx = 1 if len(inputs) > 1 else 0
            if ptr_idx >= len(inputs):
                raise Refuse("UNSAFE_MEMORY_LOAD")
            ptr_infos = _extract_table_pointers(inputs[ptr_idx], n["size"])
            if local_guard is not None:
                max_entries = min(local_guard.upper_bound, k_table)
                if factor_card > 1 and len(ptr_infos) * max_entries * factor_card > k_table:
                    raise Refuse("SET_LIMIT")
            elif factor_card > k_table:
                raise Refuse("SET_LIMIT")
            stage3_proj = lambda raw, lm=out_mask, st=steps: _apply_stage3_steps([raw & lm], st)
            targets = set()
            for info in ptr_infos:
                targets.update(_scan_table(info, n["size"], stage3_project=stage3_proj, anchor_card=factor_card))
                if len(targets) > k_table:
                    raise Refuse("SET_LIMIT")
            return (targets, True)

        if op == "MULTIEQUAL" and inputs and not _is_cyclic(node_id):
            active.add(node_id)
            try:
                merged = set()
                any_table = False
                for branch_id in inputs:
                    try:
                        branch_vals, branch_ft = visit(branch_id, 0, _EvalState())
                        proj_vals = _apply_stage3_steps(list(branch_vals), steps)
                        if any(v % req_align != 0 for v in proj_vals):
                            raise Refuse("RV32_ALIGNMENT")
                        merged.update(proj_vals)
                        if branch_ft:
                            any_table = True
                    except Refuse as branch_exc:
                        if str(branch_exc) not in FALLBACK_REASONS:
                            raise branch_exc
                        fb_res = _resolve_stage3(branch_id, steps, factor_card, active)
                        if fb_res is None:
                            raise branch_exc
                        fb_vals, fb_table = fb_res
                        merged.update(fb_vals)
                        if fb_table:
                            any_table = True
                    if len(merged) > k_table:
                        raise Refuse("SET_LIMIT")
                if not any_table:
                    return None
                return (merged, True)
            finally:
                active.remove(node_id)

        if op in {"INT_ADD", "PTRSUB", "INT_SUB", "INT_LEFT", "INT_MULT", "SUBPIECE", "PTRADD"} and inputs:
            const_by_pos = {}
            dyn_children = []
            for idx, cid in enumerate(inputs):
                try:
                    vals, ft = visit(cid, 0, _EvalState())
                    const_by_pos[idx] = (vals, ft)
                except Refuse as child_exc:
                    dyn_children.append((idx, cid, child_exc))

            if len(dyn_children) >= 2:
                for _, _, child_exc in dyn_children:
                    if str(child_exc) not in FALLBACK_REASONS:
                        raise child_exc
                raise Refuse("STAGE3_MULTI_DYNAMIC")
            if not dyn_children:
                return None

            dyn_idx, dyn_cid, dyn_exc = dyn_children[0]
            if str(dyn_exc) not in FALLBACK_REASONS:
                raise dyn_exc
            if any(ft for _, ft in const_by_pos.values()):
                return None
            const_card = math.prod(len(vals) for vals, _ in const_by_pos.values())
            if const_card > eff_k_phi:
                raise Refuse("SET_LIMIT")

            step = _make_stage3_step(op, n, const_by_pos, dyn_idx)
            if step is None:
                return None

            active.add(node_id)
            try:
                return _resolve_stage3(dyn_cid, steps + (step,), factor_card * const_card, active)
            finally:
                active.remove(node_id)

        return None

    primary_state = _EvalState()
    try:
        try:
            result, _ = visit(graph["root"], 0, primary_state)
            if any(v % req_align != 0 for v in result):
                raise Refuse("RV32_ALIGNMENT")
            return {"status": "FINITE_UNDER_MODEL", "targets": [hex(v) for v in sorted(result)], "visited": primary_state.visits}
        except Refuse as exc:
            can_fallback = (local_guard is not None) or _has_valid_unguarded_oracle()
            if not can_fallback or str(exc) not in FALLBACK_REASONS:
                raise
            fb_res = _resolve_stage3(graph["root"])
            if fb_res is None:
                raise
            fb_result, _ = fb_res
            return {"status": "FINITE_UNDER_MODEL", "targets": [hex(v) for v in sorted(fb_result)], "visited": primary_state.visits}
    except Refuse as exc:
        return {"status": "REFUSED", "reason": str(exc), "targets": [], "visited": primary_state.visits}


def audit_jump_table_targets(targets, oracle_ctx):
    """Cross-Function False Edge Audit Gate.

    Classifies each target against [prev_func_entry, next_func_entry) from oracle_ctx.
    Any target with t < prev_func_entry or t >= next_func_entry is a Cross-Function False Edge.
    """
    ctx = _parse_oracle_ctx(oracle_ctx)
    if ctx is None:
        raise ValueError("oracle_ctx is required for audit_jump_table_targets")
    parsed = sorted({_parse_u32(t) for t in targets})
    has_bounds = ctx.prev_func_entry < ctx.next_func_entry
    in_function = []
    cross_function = []
    for t in parsed:
        if not has_bounds or (ctx.prev_func_entry <= t < ctx.next_func_entry):
            in_function.append(t)
        else:
            cross_function.append(t)
    return {
        "clean": len(cross_function) == 0,
        "in_function_targets": [hex(t) for t in in_function],
        "cross_function_targets": [hex(t) for t in cross_function],
    }
