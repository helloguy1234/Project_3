"""Independent RV32I byte-level fixture audit; standard library only.

Does not import builder or use assembly listings as the execution oracle.
Concrete test partition is intentionally small; see microbench_review.md.
"""
import hashlib
import itertools
import json
from pathlib import Path
import struct

MASK = 0xffffffff

def sx(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x

def load_elf(data):
    assert data[:7] == b"\x7fELF\x01\x01\x01", "not ELF32 LE v1"
    h = struct.unpack_from("<HHIIIIIHHHHHH", data, 16)
    typ, machine, version, entry, phoff, shoff, flags, ehsize, phsize, phnum, *_ = h
    assert (typ, machine, version, flags, ehsize, phsize) == (2, 243, 1, 0, 52, 32)
    assert entry % 4 == 0
    segments = []
    for n in range(phnum):
        p = struct.unpack_from("<IIIIIIII", data, phoff + n * phsize)
        kind, off, va, pa, fs, ms, perm, align = p
        if kind != 1 or ms == 0:
            continue
        assert fs <= ms and off + fs <= len(data)
        assert va % align == off % align
        segments.append((va, va + ms, off, fs, perm))
    for a, b in itertools.combinations(segments, 2):
        assert a[1] <= b[0] or b[1] <= a[0], "overlapping PT_LOAD"
    def read32(addr, execute=False):
        assert addr % 4 == 0, f"unaligned RV32I access {addr:#x}"
        for va, end, off, fs, perm in segments:
            if va <= addr and addr + 4 <= end:
                assert not execute or perm & 1, "execute outside RX segment"
                rel = addr - va
                assert rel + 4 <= fs, "read outside file-backed bytes"
                return struct.unpack_from("<I", data, off + rel)[0]
        raise AssertionError(f"unmapped read {addr:#x}")
    return entry, read32

def execute(entry, read32, site, av, bv):
    regs = {0: 0, 1: 0xfffffff0, 10: av, 11: bv}
    pc = entry
    trace = []
    def get(r):
        assert r in regs, f"uninitialized x{r} read at {pc:#x}"
        return regs[r]
    for step in range(128):
        w = read32(pc, True)
        op, rd, fn, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
        imm = sx(w >> 20, 12)
        trace.append(hex(pc))
        nxt = pc + 4
        out = None
        if pc == site:
            assert (op, rd, fn) == (0x67, 0, 0), "site is not jalr x0,rs1,imm"
            return {"input": [av, bv], "target": hex(((get(rs1) + imm) & MASK) & ~1), "trace": trace}
        if op == 0x37:
            out = w & 0xfffff000
        elif op == 0x13 and fn == 0:
            out = get(rs1) + imm
        elif op == 0x13 and fn == 1 and w >> 25 == 0:
            out = get(rs1) << rs2
        elif op == 0x33 and fn == 0 and w >> 25 == 0:
            out = get(rs1) + get(rs2)
        elif op == 0x03 and fn == 2:
            out = read32((get(rs1) + imm) & MASK)
        elif op == 0x63 and fn in (0, 6):
            delta = sx(((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1), 13)
            cond = get(rs1) == get(rs2) if fn == 0 else get(rs1) < get(rs2)
            if cond:
                nxt = pc + delta
        elif op == 0x6f:
            delta = sx(((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1), 21)
            out, nxt = pc + 4, pc + delta
        elif op == 0x67 and fn == 0 and rd == 0 and rs1 == 1 and imm == 0:
            return {"input": [av, bv], "target": None, "early_return": True, "trace": trace}
        else:
            raise AssertionError(f"unsupported opcode {w:08x} at {pc:#x}")
        if out is not None and rd:
            regs[rd] = out & MASK
        regs[0] = 0
        pc = nxt & MASK
    raise AssertionError("execution step limit")

def verify_suite(bench, output):
    results = []
    inputs = [0, 1, 2, 3, MASK]
    for case in json.loads((bench / "manifest.json").read_text(encoding="utf-8")):
        data = (bench / case["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == case["sha256"]
        entry, read32 = load_elf(data)
        site = int(case["site"], 0)
        sw = read32(site, True)
        assert ((sw & 127), (sw >> 7) & 31, (sw >> 12) & 7, (sw >> 15) & 31) == (0x67, 0, 0, 5)
        runs = [execute(entry, read32, site, a, b) for a, b in itertools.product(inputs, repeat=2)]
        observed = sorted({r["target"] for r in runs if r["target"] is not None}, key=lambda x: int(x, 0))
        expected = sorted(case["ground_truth"], key=lambda x: int(x, 0))
        bounded = case["name"] != "T7_unknown"
        if bounded:
            assert observed == expected, (case["name"], observed, expected)
            for target in observed:
                addr = int(target, 0)
                # Independently verify real executable landing code, not only labels.
                first, ret = read32(addr, True), read32(addr + 4, True)
                assert addr % 4 == 0 and first & 0x000fffff == 0x00000513
                assert ret == 0x00008067
        witnesses = []
        for target in observed:
            witnesses.append(next(r for r in runs if r["target"] == target))
        results.append({"name": case["name"], "sha256": case["sha256"], "site": case["site"],
                        "status": "PASS_FINITE_INPUT_PARTITION" if bounded else "UNKNOWN_NOT_EMPTY_GROUND_TRUTH",
                        "input_values_each_register": inputs, "runs": len(runs), "observed": observed,
                        "early_returns": sum(bool(r.get("early_return")) for r in runs), "witnesses": witnesses})
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return results

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    verify_suite(options.suite, options.output)
