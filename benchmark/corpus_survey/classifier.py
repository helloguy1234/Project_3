"""8-class (C1, C2, C3) classifier, finite_set evaluator, and spot-check generator."""
from collections import deque
from pathlib import Path
import re
import struct

from riscv_recovery.finite_set import BlockMemory, evaluate

_RAM_STORAGE_RE = re.compile(r"\(ram,\s*(0x[0-9a-fA-F]+|\d+),\s*(\d+)\)")
_ARITH_OPS = {"INT_ADD", "INT_SUB", "INT_LEFT", "INT_MULT", "PTRADD", "PTRSUB"}
_TAINT_OPS = {"CALL", "CALLIND", "CALLOTHER"}
_KNOWN_PURE_OPS = {
    "COPY",
    "CAST",
    "MULTIEQUAL",
    "INT_ADD",
    "INT_SUB",
    "INT_MULT",
    "INT_AND",
    "INT_OR",
    "INT_XOR",
    "INT_NEGATE",
    "INT_LEFT",
    "INT_RIGHT",
    "INT_SRIGHT",
    "INT_ZEXT",
    "INT_SEXT",
    "INT_NOTEQUAL",
    "INT_EQUAL",
    "PTRADD",
    "PTRSUB",
    "LOAD",
}
_ADDR_SLICE_OPS = {
    "COPY",
    "CAST",
    "INT_ZEXT",
    "INT_SEXT",
    "INT_ADD",
    "INT_SUB",
    "INT_LEFT",
    "INT_RIGHT",
    "INT_SRIGHT",
    "INT_AND",
    "INT_OR",
    "INT_XOR",
    "INT_MULT",
    "INT_NEGATE",
    "PTRADD",
    "PTRSUB",
    "MULTIEQUAL",
}

_ELF32_LE_MAGIC = b"\x7fELF\x01\x01\x01"
_SHT_PROGBITS = 1
_SHF_WRITE = 0x1
_SHF_ALLOC = 0x2
_SHF_EXECINSTR = 0x4


def extract_rodata_ranges(elf_bytes: bytes) -> list[tuple[int, int]]:
    """Return sorted [(start, end), ...] for ELF32 SHT_PROGBITS read-only ALLOC sections."""
    if not elf_bytes or len(elf_bytes) < 52 or elf_bytes[:7] != _ELF32_LE_MAGIC:
        return []
    e_shoff = struct.unpack_from("<I", elf_bytes, 32)[0]
    e_shentsize, e_shnum = struct.unpack_from("<HH", elf_bytes, 46)
    if e_shoff == 0 or e_shentsize < 40 or e_shnum == 0 or e_shoff + e_shentsize * e_shnum > len(elf_bytes):
        return []

    ranges: list[tuple[int, int]] = []
    for idx in range(e_shnum):
        fields = struct.unpack_from("<10I", elf_bytes, e_shoff + idx * e_shentsize)
        _sh_name, sh_type, sh_flags, sh_addr, _sh_offset, sh_size = fields[:6]
        if sh_type == _SHT_PROGBITS and (sh_flags & (_SHF_WRITE | _SHF_ALLOC | _SHF_EXECINSTR)) == _SHF_ALLOC:
            if sh_size > 0 and sh_addr > 0:
                ranges.append((sh_addr, sh_addr + sh_size))
    ranges.sort()
    return ranges


def _addr_in_rodata(
    addr: int,
    elf_memory: BlockMemory,
    rodata_ranges: list[tuple[int, int]] | None,
) -> bool:
    if rodata_ranges:
        for start, end in rodata_ranges:
            if start <= addr < end:
                return True
    return elf_memory.is_rodata(addr)


def _addr_in_ranges(addr: int, ranges: list[tuple[int, int]]) -> bool:
    for start, end in ranges:
        if start <= addr < end:
            return True
    return False


def _reachable_and_cycle(nodes: dict, root_id) -> tuple[set, bool]:
    visited: set = set()
    has_cycle = False
    stack = [(root_id, 0, set())]

    while stack:
        nid, phase, path = stack.pop()
        if phase == 1:
            path.discard(nid)
            continue
        if nid in path:
            has_cycle = True
            continue
        if nid in visited or nid not in nodes:
            continue
        visited.add(nid)
        n = nodes[nid]
        inputs = n.get("inputs") or []
        if inputs:
            path.add(nid)
            stack.append((nid, 1, path))
            for child in inputs:
                if child in path:
                    has_cycle = True
                elif child not in visited:
                    stack.append((child, 0, path))
    return visited, has_cycle


def _collect_slice(nodes: dict, start_ids: list) -> tuple[set, bool]:
    visited: set = set()
    has_cycle = False
    active: set = set()

    def dfs(nid) -> None:
        nonlocal has_cycle
        if nid in active:
            has_cycle = True
            return
        if nid in visited or nid not in nodes:
            return
        active.add(nid)
        visited.add(nid)
        for child in nodes[nid].get("inputs") or []:
            dfs(child)
        active.remove(nid)

    for sid in start_ids:
        dfs(sid)
    return visited, has_cycle


def _collect_address_slice(nodes: dict, start_id) -> set:
    visited: set = set()
    stack = [start_id]
    while stack:
        nid = stack.pop()
        if nid in visited or nid not in nodes:
            continue
        n = nodes[nid]
        if "constant" in n:
            visited.add(nid)
            continue
        op = n.get("opcode", "INPUT")
        if op == "INPUT":
            visited.add(nid)
            continue
        if op not in _ADDR_SLICE_OPS:
            continue
        visited.add(nid)
        for child in n.get("inputs") or []:
            if child not in visited:
                stack.append(child)
    return visited


def _eval_const_expr(
    nodes: dict,
    nid,
    active: set | None = None,
    memo: dict | None = None,
) -> int | None:
    if memo is not None and nid in memo:
        return memo[nid]
    if nid not in nodes:
        return None
    if active is None:
        active = set()
    if nid in active:
        return None
    if memo is None:
        memo = {}
    n = nodes[nid]
    if "constant" in n:
        try:
            val = int(n["constant"]) & 0xFFFFFFFF
            memo[nid] = val
            return val
        except (TypeError, ValueError):
            memo[nid] = None
            return None
    op = n.get("opcode", "INPUT")
    inputs = n.get("inputs") or []
    active.add(nid)
    try:
        res: int | None = None
        if op in {"COPY", "CAST", "INT_ZEXT"} and len(inputs) >= 1:
            res = _eval_const_expr(nodes, inputs[0], active, memo)
        elif op == "INT_SEXT" and len(inputs) >= 1:
            a = _eval_const_expr(nodes, inputs[0], active, memo)
            if a is not None:
                in_size = nodes.get(inputs[0], {}).get("size", 4)
                if isinstance(in_size, int) and 0 < in_size < 4:
                    bits = in_size * 8
                    sign_bit = 1 << (bits - 1)
                    a = (a ^ sign_bit) - sign_bit
                res = a & 0xFFFFFFFF
        elif op == "INT_NEGATE" and len(inputs) >= 1:
            a = _eval_const_expr(nodes, inputs[0], active, memo)
            if a is not None:
                res = (~a) & 0xFFFFFFFF
        elif len(inputs) >= 2 and op in {
            "INT_ADD",
            "PTRSUB",
            "INT_SUB",
            "INT_LEFT",
            "INT_AND",
            "INT_OR",
            "INT_XOR",
        }:
            a = _eval_const_expr(nodes, inputs[0], active, memo)
            b = _eval_const_expr(nodes, inputs[1], active, memo) if a is not None else None
            if a is not None and b is not None:
                if op in {"INT_ADD", "PTRSUB"}:
                    res = (a + b) & 0xFFFFFFFF
                elif op == "INT_SUB":
                    res = (a - b) & 0xFFFFFFFF
                elif op == "INT_LEFT":
                    res = ((a << (b & 31)) & 0xFFFFFFFF) if b < 32 else 0
                elif op == "INT_AND":
                    res = (a & b) & 0xFFFFFFFF
                elif op == "INT_OR":
                    res = (a | b) & 0xFFFFFFFF
                elif op == "INT_XOR":
                    res = (a ^ b) & 0xFFFFFFFF
        if not any(c in active for c in inputs):
            memo[nid] = res
        return res
    finally:
        active.discard(nid)


def _candidate_addresses_in_slice(nodes: dict, start_id) -> list[int]:
    memo: dict = {}
    exact = _eval_const_expr(nodes, start_id, memo=memo)
    if exact is not None:
        return [exact]
    slice_ids = _collect_address_slice(nodes, start_id)
    addrs: list[int] = []
    seen: set[int] = set()
    for nid in slice_ids:
        if _eval_const_expr(nodes, nid, memo=memo) is not None:
            continue
        n = nodes[nid]
        for child in n.get("inputs") or []:
            if child not in slice_ids:
                continue
            val = _eval_const_expr(nodes, child, memo=memo)
            if val is not None and val not in seen:
                seen.add(val)
                addrs.append(val)
    return addrs


def _collect_target_load_candidates(nodes: dict, root_id) -> set:
    """Collect LOAD and INPUT nodes reachable from root without crossing LOAD/INDIRECT/CALL boundaries."""
    visited: set = set()
    stack = [root_id]
    while stack:
        nid = stack.pop()
        if nid in visited or nid not in nodes:
            continue
        n = nodes[nid]
        if "constant" in n:
            visited.add(nid)
            continue
        op = n.get("opcode", "INPUT")
        if op in {"LOAD", "INPUT"}:
            visited.add(nid)
            continue
        if op not in _ADDR_SLICE_OPS:
            continue
        visited.add(nid)
        for child in n.get("inputs") or []:
            if child not in visited:
                stack.append(child)
    return visited


def _detect_rodata_loads(
    nodes: dict,
    reachable_ids: set,
    elf_memory: BlockMemory,
    rodata_ranges: list[tuple[int, int]] | None,
) -> tuple[set, list[int]]:
    rodata_nodes: set = set()
    referenced_addrs: list[int] = []

    for nid in reachable_ids:
        n = nodes[nid]
        if "constant" in n:
            continue
        op = n.get("opcode", "INPUT")
        if op == "LOAD":
            inputs = n.get("inputs") or []
            if not inputs:
                continue
            ptr_id = inputs[1] if len(inputs) > 1 else inputs[0]
            cands = _candidate_addresses_in_slice(nodes, ptr_id)
            referenced_addrs.extend(cands)
            if any(_addr_in_rodata(addr, elf_memory, rodata_ranges) for addr in cands):
                rodata_nodes.add(nid)
        elif op == "INPUT":
            match = _RAM_STORAGE_RE.search(n.get("storage", ""))
            if match:
                addr = int(match.group(1), 0)
                referenced_addrs.append(addr)
                if _addr_in_rodata(addr, elf_memory, rodata_ranges):
                    rodata_nodes.add(nid)

    return rodata_nodes, referenced_addrs


def _has_path_from_sources_to_root(nodes: dict, root_id, source_ids: set) -> set:
    """Return node IDs lying on any directed path from root down to any source_id."""
    memo: dict = {}

    def dfs(nid, active: set) -> bool:
        if nid in source_ids:
            return True
        if nid in memo:
            return memo[nid]
        if nid in active or nid not in nodes:
            return False
        next_active = active | {nid}
        reaches = False
        for child in nodes[nid].get("inputs") or []:
            if dfs(child, next_active):
                reaches = True
        memo[nid] = reaches
        return reaches

    dfs(root_id, set())
    return {nid for nid, ok in memo.items() if ok}


def _compute_ghidra_status(site: dict) -> str:
    if site.get("ghidra_disasm_missed"):
        return "DECOMPILER_FAILED"
    high_opcode = site.get("high_opcode", "MISSING_HIGH")
    downgraded = bool(site.get("downgraded_to_callind"))
    has_warn = bool(site.get("has_jumptable_warning"))
    hf_targets = site.get("hf_jumptable_targets") or []
    pdb_targets = site.get("pdb_computed_jump_targets") or []
    is_direct_auipc_jr = bool(site.get("is_direct_auipc_jr"))

    if is_direct_auipc_jr:
        if high_opcode in {"CALL", "BRANCH", "BRANCHIND"} and not downgraded and not has_warn:
            return "RECOVERED_CLEAN"
        return "PARTIAL_PDB" if pdb_targets else "DECOMPILER_FAILED"

    if high_opcode == "BRANCHIND" and not downgraded and not has_warn and (hf_targets or pdb_targets):
        return "RECOVERED_CLEAN"
    return "PARTIAL_PDB" if pdb_targets else "DECOMPILER_FAILED"


def _is_valid_graph(graph, truncated: bool) -> bool:
    if truncated or not isinstance(graph, dict):
        return False
    nodes_list = graph.get("nodes")
    root_id = graph.get("root")
    if not nodes_list or root_id is None:
        return False
    return any(n.get("id") == root_id for n in nodes_list)


def _has_dynamic_taint(nodes: dict, node_ids: set, rodata_input_ids: set, has_cycle: bool) -> bool:
    if has_cycle:
        return True
    for nid in node_ids:
        if nid in rodata_input_ids:
            continue
        n = nodes[nid]
        if "constant" in n:
            continue
        op = n.get("opcode", "INPUT")
        if op == "INPUT" or op in _TAINT_OPS:
            return True
        if op == "LOAD" and nid not in rodata_input_ids:
            return True
        if op not in _KNOWN_PURE_OPS:
            return True
    return False


def classify_site(
    site: dict,
    elf_memory: BlockMemory,
    alignment: int,
    rodata_ranges: list[tuple[int, int]] | None = None,
) -> dict:
    ghidra_status = _compute_ghidra_status(site)

    if site.get("is_direct_auipc_jr"):
        return {
            **site,
            "stage_c1": False,
            "stage_c2": False,
            "stage_c3": False,
            "taxonomy_class": "7",
            "ghidra_status": ghidra_status,
            "classification_graph_source": "none",
            "pic_rodata_merged_refusal": False,
            "folded_partial_slice": False,
            "finite_set_result": {
                "status": "SKIPPED",
                "reason": "DIRECT_AUIPC_JR",
                "targets": [],
                "visited": 0,
            },
        }

    high_graph = site.get("graph")
    high_valid = _is_valid_graph(high_graph, bool(site.get("graph_truncated")))
    raw_graph = site.get("raw_graph")
    raw_valid = _is_valid_graph(raw_graph, bool(site.get("raw_graph_truncated")))

    if ghidra_status == "RECOVERED_CLEAN":
        finite_set_result = {
            "status": "SKIPPED",
            "reason": "GHIDRA_SELECTOR_REWRITTEN",
            "targets": [],
            "visited": 0,
        }
    elif high_valid:
        finite_set_result = evaluate(high_graph, memory=elf_memory, alignment=alignment)
    else:
        finite_set_result = {
            "status": "SKIPPED",
            "reason": "GRAPH_TRUNCATED_OR_MISSING",
            "targets": [],
            "visited": 0,
        }

    if raw_valid:
        cls_graph = raw_graph
        classification_graph_source = "raw_pcode"
    elif ghidra_status != "RECOVERED_CLEAN" and high_valid:
        cls_graph = high_graph
        classification_graph_source = "high_pcode"
    elif ghidra_status == "RECOVERED_CLEAN" and "raw_graph" not in site and high_valid:
        cls_graph = high_graph
        classification_graph_source = "high_pcode"
    else:
        return {
            **site,
            "stage_c1": None,
            "stage_c2": None,
            "stage_c3": None,
            "taxonomy_class": "UNCLASSIFIED",
            "ghidra_status": ghidra_status,
            "classification_graph_source": "none",
            "pic_rodata_merged_refusal": False,
            "folded_partial_slice": False,
            "finite_set_result": finite_set_result,
        }

    nodes = {n["id"]: n for n in cls_graph["nodes"]}
    root_id = cls_graph["root"]

    reachable_ids, has_cycle = _reachable_and_cycle(nodes, root_id)
    load_cand_ids = _collect_target_load_candidates(nodes, root_id)
    rodata_nodes, referenced_addrs = _detect_rodata_loads(nodes, load_cand_ids, elf_memory, rodata_ranges)

    fs_referenced_addrs = referenced_addrs
    if classification_graph_source == "raw_pcode" and high_valid:
        high_nodes = {n["id"]: n for n in high_graph["nodes"]}
        high_cands = _collect_target_load_candidates(high_nodes, high_graph["root"])
        _, fs_referenced_addrs = _detect_rodata_loads(high_nodes, high_cands, elf_memory, rodata_ranges)

    pic_rodata_merged_refusal = (
        finite_set_result.get("status") == "REFUSED"
        and finite_set_result.get("reason") == "UNSAFE_MEMORY_LOAD"
        and bool(rodata_ranges)
        and any(
            _addr_in_ranges(addr, rodata_ranges) and elf_memory.is_writable(addr)
            for addr in fs_referenced_addrs
        )
    )

    stage_c2 = len(rodata_nodes) > 0

    if stage_c2:
        downstream_nodes = _has_path_from_sources_to_root(nodes, root_id, rodata_nodes)
        stage_c3 = any(
            nodes[nid].get("opcode") in _ARITH_OPS or (
                nodes[nid].get("opcode") == "INT_SEXT"
                and any(nodes[d].get("opcode") in _ARITH_OPS for d in downstream_nodes)
            )
            for nid in downstream_nodes
            if nid not in rodata_nodes
        )

        upstream_starts: list = []
        for rn_id in rodata_nodes:
            rn = nodes[rn_id]
            if rn.get("opcode") == "LOAD":
                inputs = rn.get("inputs") or []
                if inputs:
                    upstream_starts.append(inputs[1] if len(inputs) > 1 else inputs[0])
        upstream_ids, upstream_cycle = _collect_slice(nodes, upstream_starts)

        non_rodata_downstream = {nid for nid in downstream_nodes if nid not in rodata_nodes}
        sibling_starts: list = []
        for nid in non_rodata_downstream:
            for child in nodes[nid].get("inputs") or []:
                if child not in downstream_nodes and child not in rodata_nodes:
                    sibling_starts.append(child)
        downstream_branch_ids, downstream_branch_cycle = _collect_slice(nodes, sibling_starts)
        taint_scope = upstream_ids | non_rodata_downstream | downstream_branch_ids
        has_downstream_multiequal = any(
            "constant" not in nodes[nid] and nodes[nid].get("opcode") == "MULTIEQUAL"
            for nid in (non_rodata_downstream | downstream_branch_ids)
        )
        stage_c1 = (
            _has_dynamic_taint(
                nodes,
                taint_scope,
                rodata_nodes,
                upstream_cycle or downstream_branch_cycle or has_cycle,
            )
            or has_downstream_multiequal
        )
        tainted_graph = stage_c1
    else:
        stage_c3 = any(
            "constant" not in nodes[nid] and nodes[nid].get("opcode") in _ARITH_OPS
            for nid in reachable_ids
        )
        tainted_graph = _has_dynamic_taint(nodes, reachable_ids, set(), has_cycle)
        has_multiequal = any(
            "constant" not in nodes[nid] and nodes[nid].get("opcode") == "MULTIEQUAL"
            for nid in reachable_ids
        )
        stage_c1 = tainted_graph or has_multiequal

    pdb_targets = site.get("pdb_computed_jump_targets") or []
    fs_targets = finite_set_result.get("targets") or []
    folded_partial_slice = (
        finite_set_result.get("status") == "FINITE_UNDER_MODEL"
        and (
            (len(pdb_targets) > 0 and len(fs_targets) < len(pdb_targets))
            or (len(fs_targets) <= 1 and stage_c1 and stage_c2)
        )
    )

    if site.get("source_construct") == "tail_call_fp":
        taxonomy_class = "6b_tailcall"
    elif (stage_c1, stage_c2, stage_c3) == (True, True, True):
        taxonomy_class = "0"
    elif (stage_c1, stage_c2, stage_c3) == (True, True, False):
        taxonomy_class = "1"
    elif (stage_c1, stage_c2, stage_c3) == (False, True, True):
        taxonomy_class = "3"
    elif (stage_c1, stage_c2, stage_c3) == (False, True, False):
        taxonomy_class = "5"
    elif (stage_c1, stage_c2, stage_c3) == (False, False, True):
        taxonomy_class = "4"
    elif (stage_c1, stage_c2, stage_c3) == (False, False, False):
        taxonomy_class = "7"
    elif (stage_c1, stage_c2, stage_c3) == (True, False, True):
        taxonomy_class = "2b" if tainted_graph else "2a"
    else:
        taxonomy_class = "6b_other" if tainted_graph else "6a"

    return {
        **site,
        "stage_c1": stage_c1,
        "stage_c2": stage_c2,
        "stage_c3": stage_c3,
        "taxonomy_class": taxonomy_class,
        "ghidra_status": ghidra_status,
        "classification_graph_source": classification_graph_source,
        "pic_rodata_merged_refusal": pic_rodata_merged_refusal,
        "folded_partial_slice": folded_partial_slice,
        "finite_set_result": finite_set_result,
    }


def write_spot_check_sample(sites: list[dict], out_md: Path, max_samples: int = 20) -> Path:
    out_md = Path(out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)

    corpus_sites = [s for s in sites if s.get("is_corpus_source")]
    failed_non_auipc = [
        s
        for s in corpus_sites
        if not s.get("is_direct_auipc_jr")
        and s.get("ghidra_status") in {"DECOMPILER_FAILED", "PARTIAL_PDB"}
    ]
    failed_auipc = [
        s
        for s in corpus_sites
        if s.get("is_direct_auipc_jr")
        and s.get("ghidra_status") in {"DECOMPILER_FAILED", "PARTIAL_PDB"}
    ]
    failed_sites = failed_non_auipc + failed_auipc
    failed_keys = {(s.get("artifact_id"), s.get("cell_id"), s.get("site")) for s in failed_non_auipc}

    selected: list[dict] = list(failed_non_auipc[:max_samples])
    remaining_budget = max(0, max_samples - len(selected))

    if remaining_budget > 0:
        others = [
            s
            for s in corpus_sites
            if (s.get("artifact_id"), s.get("cell_id"), s.get("site")) not in failed_keys
        ]
        # Stratified round-robin by taxonomy_class so tail-calls, switches, and unclassified appear.
        buckets: dict[str, deque[dict]] = {}
        for item in others:
            key = str(item.get("taxonomy_class", "UNCLASSIFIED"))
            buckets.setdefault(key, deque()).append(item)
        bucket_keys = sorted(buckets.keys())
        while remaining_budget > 0 and bucket_keys:
            next_keys: list[str] = []
            for key in bucket_keys:
                if remaining_budget == 0:
                    break
                if buckets[key]:
                    selected.append(buckets[key].popleft())
                    remaining_budget -= 1
                if buckets[key]:
                    next_keys.append(key)
            bucket_keys = next_keys

    lines = [
        "# Corpus Survey Spot-Check Sample",
        "",
        f"- Total corpus sites inspected: `{len(corpus_sites)}`",
        f"- Ghidra non-clean sites (`DECOMPILER_FAILED` / `PARTIAL_PDB`): `{len(failed_sites)}`",
        f"- Sampled sites in this sheet: `{len(selected)}` (limit `{max_samples}`)",
        "",
    ]

    for idx, s in enumerate(selected, start=1):
        fs = s.get("finite_set_result") or {}
        loc = f"{s.get('source_file') or '??'}:{s.get('source_line') or '?'}"
        lines.extend(
            [
                f"## {idx}. `{s.get('artifact_id', s.get('repo_id', 'unknown'))}` / `{s.get('cell_id', 'unknown')}` @ `{s.get('site', '?')}`",
                "",
                f"- **Mnemonic / Direct `auipc+jr`**: `{s.get('mnemonic', '?')}` (`len={s.get('instr_len', '?')}`, `is_direct_auipc_jr={bool(s.get('is_direct_auipc_jr'))}`, `ghidra_disasm_missed={bool(s.get('ghidra_disasm_missed'))}`)",
                f"- **DWARF**: `{s.get('source_func') or '?'}` at `{loc}`",
                f"- **Source construct**: `{s.get('source_construct', 'unresolved')}`",
                f"- **Ghidra status**: `{s.get('ghidra_status', '?')}` (`high_opcode={s.get('high_opcode', '?')}`, `hf_targets={len(s.get('hf_jumptable_targets') or [])}`, `pdb_targets={len(s.get('pdb_computed_jump_targets') or [])}`)",
                f"- **Taxonomy `(C1, C2, C3)`**: `({s.get('stage_c1')}, {s.get('stage_c2')}, {s.get('stage_c3')})` -> **`{s.get('taxonomy_class', '?')}`** (`graph_source={s.get('classification_graph_source', 'unknown')}`)",
                f"- **`finite_set`**: `status={fs.get('status')}`, `reason={fs.get('reason')}`, `targets={fs.get('targets', [])}`, `pic_rodata_merged_refusal={bool(s.get('pic_rodata_merged_refusal'))}`, `folded_partial_slice={bool(s.get('folded_partial_slice'))}`",
                "",
            ]
        )
        snippet = s.get("source_snippet") or ""
        if snippet:
            lines.extend(["```c", snippet, "```", ""])
        else:
            lines.extend(["_No source snippet available._", ""])

    out_md.write_text("\n".join(lines), encoding="utf-8")
    return out_md
