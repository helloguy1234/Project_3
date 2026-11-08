"""Deterministic RV32I ELF generator for extended benchmark fixtures.

Generates the 5 complementary fixtures for the extended benchmark suite:
- T5_phi_table: Jump table index selected by SSA phi-node and dereferenced from .rodata
- T6_dual_table: Multiple jump tables merged via SSA phi-node
- T8_unsafe_mem: Indirect jump loaded from writable memory (.data) -> Refuse UNSAFE_MEMORY_LOAD
- T9_set_limit: 9-way branch tree exceeding lattice limit K=8 -> Refuse SET_LIMIT
- C1_nested_switch: Nested 2-level FSM switch dispatch reaching 3 code targets
"""
import argparse, hashlib, json, pathlib, struct

BASE = 0x10000

def i(imm, rs, fn, rd, op=0x13):
    return ((imm & 4095) << 20) | (rs << 15) | (fn << 12) | (rd << 7) | op

def r(rs2, rs1, fn, rd):
    return (rs2 << 20) | (rs1 << 15) | (fn << 12) | (rd << 7) | 0x33

def lui(rd, value):
    return (value & 0xfffff000) | (rd << 7) | 0x37

def branch(delta, rs1, rs2, fn):
    assert delta % 2 == 0 and -4096 <= delta <= 4094
    d = delta & 8191
    return (((d >> 12) << 31) | (((d >> 5) & 63) << 25) | (rs2 << 20) |
            (rs1 << 15) | (fn << 12) | (((d >> 1) & 15) << 8) |
            (((d >> 11) & 1) << 7) | 0x63)

def jump(delta):
    assert delta % 2 == 0 and -(1 << 20) <= delta < (1 << 20)
    d = delta & 0x1fffff
    return (((d >> 20) << 31) | (((d >> 1) & 1023) << 21) |
            (((d >> 11) & 1) << 20) | (((d >> 12) & 255) << 12) | 0x6f)

class Asm:
    def __init__(self):
        self.words = []
        self.labels = {}
        self.fix = []
        self.listing = []

    def label(self, n):
        self.labels[n] = 4 * len(self.words)

    def emit(self, w, s):
        self.listing.append((4 * len(self.words), s))
        self.words.append(w)

    def b(self, rs1, rs2, n, fn=0):
        self.fix.append((len(self.words), 'b', n, rs1, rs2, fn))
        self.emit(0, f'b{fn} x{rs1},x{rs2},{n}')

    def j(self, n):
        self.fix.append((len(self.words), 'j', n))
        self.emit(0, f'j {n}')

    def addr(self, rd, value):
        assert 0 <= value <= 0xffffffff and value & 4095 < 0x800, 'Fixture address offset < 0x800'
        self.emit(lui(rd, value), f'lui x{rd},0x{value>>12:x}')
        self.emit(i(value & 4095, rd, 0, rd), f'addi x{rd},x{rd},{value & 4095}')

    def site(self):
        self.label('site')
        self.emit(i(0, 5, 0, 0, 0x67), 'jalr zero,t0,0')

    def pad(self, offset):
        while len(self.words) * 4 < offset:
            self.emit(i(0, 0, 0, 0), 'nop (padding)')

    def finish(self):
        for f in self.fix:
            idx, kind, n, *regs = f
            delta = self.labels[n] - 4 * idx
            self.words[idx] = jump(delta) if kind == 'j' else branch(delta, *regs)
        return b''.join(struct.pack('<I', w) for w in self.words)


def elf(text, ro=b'', rw=b''):
    ident = b'\x7fELF' + bytes([1, 1, 1, 0]) + bytes(8)
    num_ph = 2 if not rw else 3
    hdr = ident + struct.pack('<HHIIIIIHHHHHH', 2, 243, 1, BASE, 52, 0, 0, 52, 32, num_ph, 40, 0, 0)
    # Segment 1: .text (RX)
    ph = struct.pack('<IIIIIIII', 1, 0x1000, BASE, BASE, len(text), len(text), 5, 0x1000)
    # Segment 2: .rodata (R)
    ph += struct.pack('<IIIIIIII', 1, 0x2000, 0x11000, 0x11000, len(ro), len(ro), 4, 0x1000)
    if rw:
        # Segment 3: .data (RW) at 0x12000
        ph += struct.pack('<IIIIIIII', 1, 0x3000, 0x12000, 0x12000, len(rw), len(rw), 6, 0x1000)
        return (hdr + ph).ljust(0x1000, b'\0') + text.ljust(0x1000, b'\0') + ro.ljust(0x1000, b'\0') + rw
    return (hdr + ph).ljust(0x1000, b'\0') + text.ljust(0x1000, b'\0') + ro


def generate_cases(out_dir: pathlib.Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = []

    # =========================================================================
    # 1. T5_phi_table: Jump table loaded from .rodata with index from phi-node
    # =========================================================================
    a = Asm()
    targets = [0x10060, 0x10080]
    ro = struct.pack('<II', targets[0], targets[1])
    a.b(10, 0, 'idx_zero', fn=0)     # beq a0, zero -> idx_zero
    a.emit(i(1, 0, 0, 5), 'li t0,1') # t0 = 1
    a.j('load_tbl')
    a.label('idx_zero')
    a.emit(i(0, 0, 0, 5), 'li t0,0') # t0 = 0
    a.label('load_tbl')
    # t0 is phi(0, 1)
    a.emit(i(2, 5, 1, 5), 'slli t0,t0,2') # t0 = t0 * 4
    a.emit(lui(6, 0x11000), 'lui t1,0x11')
    a.emit(r(6, 5, 0, 5), 'add t0,t0,t1') # t0 = 0x11000 + t0
    a.emit(i(0, 5, 2, 5, 0x03), 'lw t0,0(t0)') # t0 = *t0
    a.site()
    for idx, t in enumerate(targets):
        a.pad(t - BASE)
        a.label(f'target_{idx}')
        a.emit(i(idx + 1, 0, 0, 10), f'li a0,{idx+1}')
        a.emit(i(0, 1, 0, 0, 0x67), 'ret')
    data = elf(a.finish(), ro=ro)
    file = out_dir / 'T5_phi_table.elf'
    file.write_bytes(data)
    listing = '\n'.join(f'{BASE+o:08x}: {a.words[o//4]:08x}  {s}' for o, s in a.listing)
    (out_dir / 'T5_phi_table.asm.txt').write_text(listing + '\n', encoding='utf-8')
    cases.append({
        'name': 'T5_phi_table',
        'file': file.name,
        'site': hex(BASE + a.labels['site']),
        'ground_truth': [hex(t) for t in targets],
        'ground_truth_kind': 'FINITE',
        'sha256': hashlib.sha256(data).hexdigest(),
        'note': 'jump table index resolved through phi-node'
    })

    # =========================================================================
    # 2. T6_dual_table: Multiple jump tables merged via SSA phi-node
    # =========================================================================
    a = Asm()
    targets = [0x10060, 0x10080, 0x100a0, 0x100c0]
    ro = struct.pack('<IIII', targets[0], targets[1], targets[2], targets[3])
    a.b(10, 0, 'use_tbl_1', fn=0) # beq a0, zero -> use_tbl_1
    # Table 2:
    a.b(11, 0, 'tbl2_idx0', fn=0) # beq a1, zero -> tbl2_idx0
    a.emit(lui(6, 0x11000), 'lui t1,0x11')
    a.emit(i(12, 6, 2, 5, 0x03), 'lw t0,12(t1)') # 0x1100c -> targets[3]
    a.j('site')
    a.label('tbl2_idx0')
    a.emit(lui(6, 0x11000), 'lui t1,0x11')
    a.emit(i(8, 6, 2, 5, 0x03), 'lw t0,8(t1)')   # 0x11008 -> targets[2]
    a.j('site')
    # Table 1:
    a.label('use_tbl_1')
    a.b(11, 0, 'tbl1_idx0', fn=0) # beq a1, zero -> tbl1_idx0
    a.emit(lui(6, 0x11000), 'lui t1,0x11')
    a.emit(i(4, 6, 2, 5, 0x03), 'lw t0,4(t1)')   # 0x11004 -> targets[1]
    a.j('site')
    a.label('tbl1_idx0')
    a.emit(lui(6, 0x11000), 'lui t1,0x11')
    a.emit(i(0, 6, 2, 5, 0x03), 'lw t0,0(t1)')   # 0x11000 -> targets[0]
    a.site()
    for idx, t in enumerate(targets):
        a.pad(t - BASE)
        a.label(f'target_{idx}')
        a.emit(i(idx + 1, 0, 0, 10), f'li a0,{idx+1}')
        a.emit(i(0, 1, 0, 0, 0x67), 'ret')
    data = elf(a.finish(), ro=ro)
    file = out_dir / 'T6_dual_table.elf'
    file.write_bytes(data)
    listing = '\n'.join(f'{BASE+o:08x}: {a.words[o//4]:08x}  {s}' for o, s in a.listing)
    (out_dir / 'T6_dual_table.asm.txt').write_text(listing + '\n', encoding='utf-8')
    cases.append({
        'name': 'T6_dual_table',
        'file': file.name,
        'site': hex(BASE + a.labels['site']),
        'ground_truth': [hex(t) for t in targets],
        'ground_truth_kind': 'FINITE',
        'sha256': hashlib.sha256(data).hexdigest(),
        'note': 'dual jump tables merged via SSA phi-node'
    })

    # =========================================================================
    # 3. T8_unsafe_mem: Indirect jump loaded from writable memory (.data)
    # =========================================================================
    a = Asm()
    target_addr = 0x10060
    rw = struct.pack('<I', target_addr)
    a.emit(lui(5, 0x12000), 'lui t0,0x12')
    a.emit(i(0, 5, 2, 5, 0x03), 'lw t0,0(t0)') # load from 0x12000 (RW memory)
    a.site()
    a.pad(target_addr - BASE)
    a.label('target_0')
    a.emit(i(1, 0, 0, 10), 'li a0,1')
    a.emit(i(0, 1, 0, 0, 0x67), 'ret')
    data = elf(a.finish(), rw=rw)
    file = out_dir / 'T8_unsafe_mem.elf'
    file.write_bytes(data)
    listing = '\n'.join(f'{BASE+o:08x}: {a.words[o//4]:08x}  {s}' for o, s in a.listing)
    (out_dir / 'T8_unsafe_mem.asm.txt').write_text(listing + '\n', encoding='utf-8')
    cases.append({
        'name': 'T8_unsafe_mem',
        'file': file.name,
        'site': hex(BASE + a.labels['site']),
        'ground_truth': [],
        'ground_truth_kind': 'UNKNOWN',
        'sha256': hashlib.sha256(data).hexdigest(),
        'note': 'target loaded from writable memory, expect refusal UNSAFE_MEMORY_LOAD'
    })

    # =========================================================================
    # 4. T9_set_limit: 9-way branch tree exceeding lattice limit K=8
    # =========================================================================
    a = Asm()
    targets9 = [BASE + 0x60 + idx * 0x10 for idx in range(9)]
    for k in range(8):
        a.emit(i(k, 0, 0, 6), f'li t1,{k}')
        a.b(10, 6, f'branch_{k}', fn=0) # beq a0, t1 -> branch_k
    # default: target 8
    a.addr(5, targets9[8])
    a.j('site')
    for k in range(8):
        a.label(f'branch_{k}')
        a.addr(5, targets9[k])
        a.j('site')
    a.site()
    for idx, t in enumerate(targets9):
        a.pad(t - BASE)
        a.label(f'target_{idx}')
        a.emit(i(idx + 1, 0, 0, 10), f'li a0,{idx+1}')
        a.emit(i(0, 1, 0, 0, 0x67), 'ret')
    data = elf(a.finish())
    file = out_dir / 'T9_set_limit.elf'
    file.write_bytes(data)
    listing = '\n'.join(f'{BASE+o:08x}: {a.words[o//4]:08x}  {s}' for o, s in a.listing)
    (out_dir / 'T9_set_limit.asm.txt').write_text(listing + '\n', encoding='utf-8')
    cases.append({
        'name': 'T9_set_limit',
        'file': file.name,
        'site': hex(BASE + a.labels['site']),
        'ground_truth': [],
        'ground_truth_kind': 'UNKNOWN',
        'sha256': hashlib.sha256(data).hexdigest(),
        'note': '9 targets exceed lattice bound K=8, expect refusal SET_LIMIT'
    })

    # =========================================================================
    # 5. C1_nested_switch: Nested 2-level FSM switch dispatch reaching 3 targets
    # =========================================================================
    a = Asm()
    targets_c1 = [0x10060, 0x10080, 0x100a0]
    # Check state (a0)
    a.b(10, 0, 'state_0', fn=0)       # beq a0, zero, state_0
    a.emit(i(1, 0, 0, 6), 'li t1,1')  # t1 = 1
    a.b(10, 6, 'state_1', fn=0)       # beq a0, t1, state_1
    # state 2 (default):
    a.addr(5, targets_c1[2])          # t0 = 0x100a0
    a.j('site')
    # state 0:
    a.label('state_0')
    a.b(11, 0, 'st0_ev0', fn=0)       # beq a1, zero, st0_ev0
    a.addr(5, targets_c1[1])          # t0 = 0x10080
    a.j('site')
    a.label('st0_ev0')
    a.addr(5, targets_c1[0])          # t0 = 0x10060
    a.j('site')
    # state 1:
    a.label('state_1')
    a.b(11, 0, 'st1_ev0', fn=0)       # beq a1, zero, st1_ev0
    a.addr(5, targets_c1[2])          # t0 = 0x100a0
    a.j('site')
    a.label('st1_ev0')
    a.addr(5, targets_c1[1])          # t0 = 0x10080
    a.site()
    for idx, t in enumerate(targets_c1):
        a.pad(t - BASE)
        a.label(f'target_{idx}')
        a.emit(i(idx + 1, 0, 0, 10), f'li a0,{idx+1}')
        a.emit(i(0, 1, 0, 0, 0x67), 'ret')
    data = elf(a.finish())
    file = out_dir / 'C1_nested_switch.elf'
    file.write_bytes(data)
    listing = '\n'.join(f'{BASE+o:08x}: {a.words[o//4]:08x}  {s}' for o, s in a.listing)
    (out_dir / 'C1_nested_switch.asm.txt').write_text(listing + '\n', encoding='utf-8')
    cases.append({
        'name': 'C1_nested_switch',
        'file': file.name,
        'site': hex(BASE + a.labels['site']),
        'ground_truth': [hex(t) for t in targets_c1],
        'ground_truth_kind': 'FINITE',
        'sha256': hashlib.sha256(data).hexdigest(),
        'note': 'nested 2-level FSM switch dispatch reaching 3 code targets'
    })

    (out_dir / 'manifest.json').write_text(json.dumps(cases, indent=2) + '\n', encoding='utf-8')
    return cases

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=pathlib.Path, required=True, help='Output directory')
    args = parser.parse_args()
    cases = generate_cases(args.output)
    print(f'Successfully generated {len(cases)} extended testcases.')
    for c in cases:
        print(f"  - {c['name']}: {c['site']} -> {c['ground_truth_kind']} {c['ground_truth']} ({c['sha256'][:16]}...)")
