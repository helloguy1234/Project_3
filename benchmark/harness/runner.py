"""Reproducible RV32I study. Outputs are isolated; reference evidence is read-only."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import uuid

from benchmark.harness.cfr import classify, export_suite, va_to_offset
from benchmark.harness.verify_rv32i import verify_suite
from benchmark.core.evaluator import metric
from benchmark.core.storage import new_run
from riscv_recovery.finite_set import BlockMemory, evaluate

ROOT = Path(__file__).resolve().parents[2]
SUITE = ROOT / 'benchmark/rv32i-edgecases'
REFERENCES = ROOT / 'benchmark/reference'

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def cases_at(suite):
    cases = read_json(suite / 'manifest.json')
    if not cases or len({c['name'] for c in cases}) != len(cases):
        raise ValueError('Suite is empty or case IDs are duplicated')
    for case in cases:
        binary = (suite / case['file']).resolve()
        if not binary.is_relative_to(suite.resolve()) or not binary.is_file():
            raise ValueError(f'Invalid binary path: {binary}')
        if sha(binary) != case['sha256']:
            raise ValueError(f'Binary hash mismatch: {binary}')
        if case['ground_truth_kind'] not in {'FINITE', 'UNKNOWN'}:
            raise ValueError(f'Invalid ground truth kind: {case["name"]}')
        if case['ground_truth_kind'] == 'FINITE' and not case['ground_truth']:
            raise ValueError('Finite fixture requires nonempty, independently verified ground truth')
    return cases

def properties(home):
    path = home / 'Ghidra/application.properties'
    if not path.is_file():
        raise ValueError(f'Not a Ghidra installation: {home}')
    return dict(line.split('=', 1) for line in path.read_text(encoding='utf-8').splitlines()
                if '=' in line and not line.startswith('#'))

def discover_ghidra(explicit=None):
    from benchmark.core.config import ghidra_home, load_config
    return ghidra_home(load_config(), explicit=explicit)


def doctor(explicit=None):
    from benchmark.core.config import doctor as check, load_config
    return check(load_config(overrides={'ghidra_home': explicit}))


def build_and_verify(run):
    command = [sys.executable, str(ROOT / 'benchmark/generators/rv32i_edgecases.py'), '--output', str(run / 'fixtures')]
    from benchmark.core.process import invoke
    output = invoke(command, run, 'generator', 60, 'INTERNAL_ERROR')
    (run / 'generator.log').write_text(output, encoding='utf-8')
    pinned, rebuilt = cases_at(SUITE), cases_at(run / 'fixtures')
    keys = ('name', 'file', 'site', 'ground_truth', 'ground_truth_kind', 'sha256')
    if [{k: c[k] for k in keys} for c in pinned] != [{k: c[k] for k in keys} for c in rebuilt]:
        raise ValueError('Generated fixtures differ from the pinned suite; introduce a new suite version, do not overwrite ground truth')
    verified = verify_suite(run / 'fixtures', run / 'verification.json')
    exported = export_suite(run / 'fixtures', run / 'neat')
    return rebuilt, verified, exported

def replay_raw(version, run):
    entry = read_json(REFERENCES / 'manifest.json')['versions'][version]
    source = Path(entry['directory'])
    if not source.is_absolute():
        source = REFERENCES / source.name
    raw = run / 'raw'
    raw.mkdir()
    for name, expected in entry['files'].items():
        path = source / name
        if sha(path) != expected:
            raise ValueError(f'Changed reference export: {path}')
        shutil.copy2(path, raw / name)
    return raw, {'application.version': version, 'application.revision.ghidra': entry['revision'],
                 'measurement': 'ARCHIVED_EXPORT_REPLAY', 'reference_directory': entry['directory']}

def run_ghidra(home, run, timeout):
    """Compatibility adapter; Ghidra invocation has one implementation."""
    from benchmark.core.ghidra import analyze
    return analyze(home, run, timeout)


def measure(cases, raw, run, version, k, budget, project=True):
    rows = []
    for case in cases:
        dump_path = raw / (case['file'] + '.dump.txt')
        graph_path = raw / (case['file'] + '.target.json')
        # Missing outputs must fail; never silently skip a case.
        dump = dump_path.read_text(encoding='utf-8')
        graph = read_json(graph_path)
        site = int(case['site'], 0)
        if 'LANGUAGE RISCV:LE:32:default' not in dump:
            raise ValueError(f'Wrong import language: {dump_path}')
        raw_branch = re.search(r'^RAW (?:ram:)?0*' + format(site, 'x') + r'\s+.*\bBRANCHIND\b', dump, re.M)
        if not raw_branch or int(graph['site'].split(':')[-1], 16) != site:
            raise ValueError(f'Export is not the intended raw BRANCHIND site: {case["name"]}')
        found = {int(target, 16) for origin, target in re.findall(r'^REF ram:([0-9a-fA-F]+) -> ram:([0-9a-fA-F]+) COMPUTED_JUMP\b', dump, re.M) if int(origin, 16) == site}
        baseline = {'targets': [hex(x) for x in sorted(found)], **metric(case, found)}
        fixture_path = run / 'fixtures' / case['file']
        mem = BlockMemory.from_elf_bytes(fixture_path.read_bytes()) if fixture_path.is_file() else BlockMemory()
        result = evaluate(graph, k=k, budget=budget, memory=mem) if project else {'status': 'NOT_REQUESTED', 'targets': []}
        actual = {int(t, 0) for t in result['targets']}
        result.update(metric(case, actual))
        row = {'case': case['name'], 'binary_sha256': case['sha256'], 'site_va': case['site'], 'ground_truth': case['ground_truth'], 'ground_truth_kind': case['ground_truth_kind'],
               'high_opcode': graph['highOpcode'], 'warning_too_many_branches': 'Too many branches' in dump,
               'raw_dump_sha256': sha(dump_path), 'graph_sha256': sha(graph_path),
               'baseline': baseline, 'finite_set': result}
        if case['ground_truth_kind'] == 'FINITE':
            data = (run / 'fixtures' / case['file']).read_bytes()
            row['file_offsets'] = {'site': hex(va_to_offset(data, site)),
                                   'groundtruth': [hex(va_to_offset(data, int(x, 0))) for x in case['ground_truth']],
                                   'baseline': [hex(va_to_offset(data, x)) for x in sorted(found)],
                                   'finite_set': [hex(va_to_offset(data, x)) for x in sorted(actual)]}
        rows.append(row)
    nested_path = raw / 'T3_nested.elf.target.json'
    nested = read_json(nested_path) if nested_path.exists() and project else None
    checks = {}
    if nested is not None:
        nested_elf = run / 'fixtures' / 'T3_nested.elf'
        nested_mem = BlockMemory.from_elf_bytes(nested_elf.read_bytes()) if nested_elf.is_file() else BlockMemory()
        checks = {'k2_nested': evaluate(nested, k=2, memory=nested_mem), 'budget1_nested': evaluate(nested, budget=1, memory=nested_mem),
                  'cycle': evaluate({'root': 0, 'nodes': [{'id': 0, 'size': 4, 'opcode': 'COPY', 'inputs': [0]}]})}
        for key, reason in (('k2_nested', 'SET_LIMIT'), ('budget1_nested', 'BUDGET'), ('cycle', 'CYCLE')):
            if checks[key].get('reason') != reason or checks[key]['status'] != 'REFUSED':
                raise ValueError(f'Negative check failed: {key}')
    known = read_json(ROOT / 'benchmark/reference/baseline_results.json').get(version)
    matches = None
    if known:
        by_name = {x['case']: x for x in known}
        matches = all(row['baseline']['targets'] == by_name.get(row['case'], {}).get('computed_targets') for row in rows)
    document = {'schema_version': 1, 'ghidra_version': version, 'k': k, 'budget': budget,
                'matches_published_baseline_targets': matches, 'cases': rows, 'negative_checks': checks}
    write_json(run / 'results.json', document)
    lines = ['# RV32I benchmark result', '', f'Ghidra: {version}; K={k}; node budget={budget}.', '',
             '| Case | Baseline | Baseline TP/FP/FN | Finite set | Finite-set status |',
             '|---|---|---|---|---|']
    for row in rows:
        b, f = row['baseline'], row['finite_set']
        counts = '/'.join(str(b[key]) for key in ('tp', 'fp', 'fn')) if b['ground_truth_kind'] == 'FINITE' else 'not scored'
        lines.append(f'| {row["case"]} | {b["classification"]} | {counts} | {f["classification"]} | {f["status"]}: {f.get("reason", "")} |')
    lines += ['', 'Replay uses archived exports; only a fresh run executes Ghidra.',
              'No reference override is written. Decompiler warnings are separate from target-set metrics.',
              'T7 is unknown ground truth and is excluded from finite-set scoring.', '']
    (run / 'summary.md').write_text('\n'.join(lines), encoding='utf-8')
    return document

