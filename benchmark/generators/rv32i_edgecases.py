"""Deterministic RV32I ELF fixtures. No compiler/assembler dependency.

Ground truth comes from each branch assignment; all alternatives are reachable
for independent input registers a0/a1. ELF32 LE ET_EXEC, one RX and one R segment.
"""
import argparse, hashlib, json, pathlib, struct

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=pathlib.Path, required=True, help='New directory; existing directories are refused.')
OUT = parser.parse_args().output
OUT.mkdir(parents=True, exist_ok=False)
BASE = 0x10000
def i(imm, rs, fn, rd, op=0x13): return ((imm & 4095)<<20)|(rs<<15)|(fn<<12)|(rd<<7)|op
def r(rs2, rs1, fn, rd): return (rs2<<20)|(rs1<<15)|(fn<<12)|(rd<<7)|0x33
def lui(rd, value): return (value & 0xfffff000)|(rd<<7)|0x37
def branch(delta,rs1,rs2,fn):
    assert delta % 2 == 0 and -4096 <= delta <= 4094
    d=delta&8191
    return ((d>>12)<<31)|(((d>>5)&63)<<25)|(rs2<<20)|(rs1<<15)|(fn<<12)|(((d>>1)&15)<<8)|(((d>>11)&1)<<7)|0x63
def jump(delta):
    assert delta % 2 == 0 and -(1 << 20) <= delta < (1 << 20)
    d=delta&0x1fffff
    return ((d>>20)<<31)|(((d>>1)&1023)<<21)|(((d>>11)&1)<<20)|(((d>>12)&255)<<12)|0x6f
class Asm:
    def __init__(self): self.words=[]; self.labels={}; self.fix=[]; self.listing=[]
    def label(self,n): self.labels[n]=4*len(self.words)
    def emit(self,w,s): self.listing.append((4*len(self.words),s));self.words.append(w)
    def b(self,rs1,rs2,n,fn=0): self.fix.append((len(self.words),'b',n,rs1,rs2,fn));self.emit(0,f'b{fn} x{rs1},x{rs2},{n}')
    def j(self,n): self.fix.append((len(self.words),'j',n));self.emit(0,f'j {n}')
    def addr(self,rd,value):
        assert 0 <= value <= 0xffffffff and value & 4095 < 0x800, 'Fixture-only address emitter; signed low immediate requires a new encoding.'
        self.emit(lui(rd,value),f'lui x{rd},0x{value>>12:x}');self.emit(i(value&4095,rd,0,rd),f'addi x{rd},x{rd},{value&4095}')
    def site(self): self.label('site');self.emit(i(0,5,0,0,0x67),'jalr zero,t0,0')
    def pad(self,offset):
        while len(self.words)*4<offset:self.emit(i(0,0,0,0),'nop (padding)')
    def finish(self):
        for f in self.fix:
            idx,kind,n,*regs=f;delta=self.labels[n]-4*idx
            self.words[idx]=jump(delta) if kind=='j' else branch(delta,*regs)
        return b''.join(struct.pack('<I',w) for w in self.words)

def elf(text,ro=b''):
    ident=b'\x7fELF'+bytes([1,1,1,0])+bytes(8)
    hdr=ident+struct.pack('<HHIIIIIHHHHHH',2,243,1,BASE,52,0,0,52,32,2,40,0,0)
    ph=struct.pack('<IIIIIIII',1,0x1000,BASE,BASE,len(text),len(text),5,0x1000)
    ph+=struct.pack('<IIIIIIII',1,0x2000,0x11000,0x11000,len(ro),len(ro),4,0x1000)
    return (hdr+ph).ljust(0x1000,b'\0')+text.ljust(0x1000,b'\0')+ro

cases=[]
for name in ['T0_table','T1_phi2','T2_phi3','T3_nested','T4_phi3_affine','T7_unknown']:
    a=Asm();targets=[0x10060,0x10080,0x100a0];ro=b''
    if name=='T0_table':
        a.emit(i(3,0,0,6),'li t1,3');a.b(10,6,'bounded',6)
        a.emit(i(-1,0,0,10),'li a0,-1');a.emit(i(0,1,0,0,0x67),'ret')
        a.label('bounded');a.emit(i(2,10,1,5),'slli t0,a0,2');a.emit(lui(6,0x11000),'lui t1,0x11');a.emit(r(6,5,0,5),'add t0,t0,t1');a.emit(i(0,5,2,5,0x03),'lw t0,0(t0)');a.site()
        ro=b''.join(struct.pack('<I',x) for x in targets)
    elif name=='T7_unknown':
        a.emit(i(0,10,0,5),'mv t0,a0');a.site();targets=[]
    elif name=='T1_phi2':
        a.b(10,0,'a');a.addr(5,targets[1]);a.j('merge');a.label('a');a.addr(5,targets[0]);a.label('merge');a.site();targets=targets[:2]
    elif name in ['T2_phi3','T4_phi3_affine']:
        affine=name.endswith('affine'); vals=[x-BASE if affine else x for x in targets]
        a.b(10,0,'a');a.b(11,0,'b');a.addr(5,vals[2]);a.j('merge');a.label('a');a.addr(5,vals[0]);a.j('merge');a.label('b');a.addr(5,vals[1]);a.label('merge')
        if affine:a.emit(lui(6,BASE),'lui t1,0x10');a.emit(r(6,5,0,5),'add t0,t0,t1')
        a.site()
    elif name=='T3_nested':
        a.b(10,0,'c');a.b(11,0,'a');a.addr(5,targets[1]-4);a.j('inner');a.label('a');a.addr(5,targets[0]-4);a.label('inner');a.emit(i(4,5,0,5),'addi t0,t0,4');a.j('merge');a.label('c');a.addr(5,targets[2]);a.label('merge');a.site()
    for idx,t in enumerate(targets):
        a.pad(t-BASE);a.label(f'target_{idx}');a.emit(i(idx+1,0,0,10),f'li a0,{idx+1}');a.emit(i(0,1,0,0,0x67),'ret')
    data=elf(a.finish(),ro);file=OUT/(name+'.elf');file.write_bytes(data)
    listing='\n'.join(f'{BASE+o:08x}: {a.words[o//4]:08x}  {s}' for o,s in a.listing)
    (OUT/(name+'.asm.txt')).write_text(listing+'\n',encoding='utf-8')
    cases.append(dict(name=name,file=file.name,site=hex(BASE+a.labels['site']),ground_truth=[hex(t) for t in targets],ground_truth_kind='UNKNOWN' if name=='T7_unknown' else 'FINITE',sha256=hashlib.sha256(data).hexdigest(),note='unknown target' if name=='T7_unknown' else 'all listed targets reachable'))
(OUT/'manifest.json').write_text(json.dumps(cases,indent=2)+'\n',encoding='utf-8')
print(json.dumps(cases,indent=2))
