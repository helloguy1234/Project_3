"""CFR interchange for SUNBench25 at the pinned commit; ELF32, file-backed PT_LOAD.

Unknown ground truth is excluded from set scoring. Refused tool answers may be
empty, but that never turns unknown ground truth into an empty correct answer.
"""
from pathlib import Path
import hashlib
import json
import shutil
import struct

UPSTREAM_COMMIT = 'f169137e24c8c76595c59458e4ddcff985c2767a'
QUESTION = "What are the file offsets for the instructions that are the targets of the 'jalr zero,t0,0' instruction at file offset '{offset}' ?"

def va_to_offset(data, address):
    if data[:7] != b'\x7fELF\x01\x01\x01':
        raise ValueError('CFR adapter requires ELF32 little-endian v1')
    phoff = struct.unpack_from('<I', data, 28)[0]
    phsize, phnum = struct.unpack_from('<HH', data, 42)
    matches = []
    for index in range(phnum):
        kind, offset, va, _, size, _, permissions, _ = struct.unpack_from('<8I', data, phoff + index * phsize)
        if kind == 1 and va <= address < va + size and permissions & 1:
            converted = offset + address - va
            if converted + 4 > len(data) or address + 4 > va + size:
                raise ValueError('Instruction is not completely file-backed')
            matches.append(converted)
    if len(matches) != 1:
        raise ValueError(f'Expected one executable file mapping for {address:#x}, got {matches}')
    return matches[0]

def export_suite(suite, output):
    output.mkdir(parents=True, exist_ok=False)
    cases = json.loads((suite / 'manifest.json').read_text(encoding='utf-8'))
    included, excluded = [], []
    for case in cases:
        if case['ground_truth_kind'] != 'FINITE':
            excluded.append({'case': case['name'], 'reason': 'Unknown ground truth is not an empty target set.'})
            continue
        binary = suite / case['file']
        data = binary.read_bytes()
        if hashlib.sha256(data).hexdigest() != case['sha256']:
            raise ValueError(f'Changed binary: {binary}')
        question = QUESTION.format(offset=hex(va_to_offset(data, int(case['site'], 0))))
        cfr = {'program': binary.name, 'question': question,
               'groundtruth': [hex(va_to_offset(data, int(t, 0))) for t in case['ground_truth']],
               'evaluation': 'set', 'architecture': 'RV32I', 'format': 'ELF32 little-endian',
               'binary_sha256': case['sha256'], 'generator': 'Deterministic RV32I encoder; no compiler',
               'local_case': case['name'], 'upstream_format_commit': UPSTREAM_COMMIT}
        shutil.copy2(binary, output / binary.name)
        name = case['name'] + '-cfr.json'
        (output / name).write_text(json.dumps(cfr, indent=2) + '\n', encoding='utf-8')
        included.append(name)
    report = {'upstream': 'https://github.com/Program-Understanding/SUNBench25',
              'commit': UPSTREAM_COMMIT, 'included': included, 'excluded': excluded}
    (output / 'export-manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    validate_export(output, cases)
    return report

def validate_export(directory, cases=None):
    if cases is None:
        manifest = Path(__file__).resolve().parents[2] / 'benchmark/rv32i-edgecases/manifest.json'
        cases = json.loads(manifest.read_text(encoding='utf-8'))
    finite = {c['file']: c for c in cases if c['ground_truth_kind'] == 'FINITE'}
    checked = []
    programs = set()
    for path in sorted(directory.glob('*-cfr.json')):
        cfr = json.loads(path.read_text(encoding='utf-8'))
        if not {'program', 'question', 'groundtruth', 'evaluation'} <= cfr.keys():
            raise ValueError(f'Incomplete CFR: {path}')
        binary = (directory / cfr['program']).resolve()
        if not binary.is_relative_to(directory.resolve()) or not binary.is_file():
            raise ValueError(f'Invalid program path: {path}')
        data = binary.read_bytes()
        if cfr['program'] not in finite or cfr['program'] in programs:
            raise ValueError(f'Unknown, unscorable or duplicate program: {path}')
        case = finite[cfr['program']]
        programs.add(cfr['program'])
        if cfr['binary_sha256'] != case['sha256']:
            raise ValueError(f'CFR does not identify the pinned binary: {path}')
        if hashlib.sha256(data).hexdigest() != cfr['binary_sha256']:
            raise ValueError(f'CFR binary hash mismatch: {path}')
        site = int(cfr['question'].split("file offset '", 1)[1].split("'", 1)[0], 0)
        word = struct.unpack_from('<I', data, site)[0]
        if word != 0x00028067:
            raise ValueError(f'CFR site is not the verified jalr: {path}')
        if cfr['evaluation'] != 'set' or not cfr['groundtruth']:
            raise ValueError(f'Expected known, non-empty set ground truth: {path}')
        expected = {hex(va_to_offset(data, int(t, 0))) for t in case['ground_truth']}
        if set(cfr['groundtruth']) != expected or cfr['question'] != QUESTION.format(offset=hex(va_to_offset(data, int(case['site'], 0)))):
            raise ValueError(f'CFR question/ground truth differs from the verified manifest: {path}')
        for item in cfr['groundtruth']:
            offset = int(item, 0)
            first, ret = struct.unpack_from('<II', data, offset)
            if first & 0x000fffff != 0x00000513 or ret != 0x00008067:
                raise ValueError(f'Ground-truth offset does not land on fixture code: {path}')
        checked.append(path.name)
    if programs != set(finite):
        raise ValueError(f'Missing finite CFR cases: {sorted(set(finite) - programs)}')
    return checked

def classify(expected, actual):
    expected, actual = set(expected), set(actual)
    if actual == expected:
        return 'Correct'
    if not actual:
        return 'Empty'
    if actual > expected:
        return 'Over'
    if actual < expected:
        return 'Under'
    return 'Other'
