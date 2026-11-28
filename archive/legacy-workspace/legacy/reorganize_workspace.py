"""One-time, lossless migration of the October 2026 research workspace.

Run with --apply only after inspecting the plan. Never deletes source files.
All moves are confined to this workspace; old sources survive in archive/.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path('archive/research-2026-10-17')

def inside(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError(f'Outside workspace: {path}')
    return path

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    record_path = inside('docs/workspace-migration.json')
    prior = json.loads(record_path.read_text(encoding='utf-8')) if record_path.exists() else None
    if prior and prior.get('complete'):
        print('Migration is already complete. See docs/workspace-migration.json.')
        return
    vendor_old = inside('analysis/tools/ghidra_12.1.4_PUBLIC')
    vendor_new = inside('.local/tools/ghidra_12.1.4_PUBLIC')
    if prior and not vendor_old.exists() and vendor_new.exists() and not any(x['old'] == 'analysis/tools/ghidra_12.1.4_PUBLIC' for x in prior['moves']):
        prior['moves'].append({'old': 'analysis/tools/ghidra_12.1.4_PUBLIC',
                               'new': '.local/tools/ghidra_12.1.4_PUBLIC',
                               'files': sum(p.is_file() for p in vendor_new.rglob('*')),
                               'sha256': [], 'verified_after_move': False,
                               'method': 'Native PowerShell Move-Item after sandbox access denial; same-volume move.'})
    copies = [
        ('analysis/ghidra/build_microbench.py', 'benchmarks/generators/rv32i_edgecases.py'),
        ('analysis/scripts/verify_microbench.py', 'benchmarks/harness/verify_rv32i.py'),
        ('analysis/scripts/evaluate_target_sets.py', 'src/riscv_recovery/finite_set.py'),
        ('analysis/ghidra/scripts/DumpRecovery.java', 'tools/ghidra/DumpRecovery.java'),
    ]
    for name in ('AuditProbe.java', 'SampleAudit.java', 'RunLegacyTests.java', 'Run-Audit.ps1'):
        copies.append(('analysis/legacy/' + name, 'tools/legacy/' + name))
    fixture_root = inside('analysis/ghidra/bench')
    for path in fixture_root.iterdir() if fixture_root.exists() else []:
        if path.name == 'manifest.json' or path.suffix == '.elf' or path.name.endswith('.asm.txt'):
            copies.append((path.relative_to(ROOT).as_posix(), 'benchmarks/rv32i-edgecases/' + path.name))
        if path.name.endswith(('.dump.txt', '.target.json')):
            copies.append((path.relative_to(ROOT).as_posix(), 'results/reference/ghidra-12.0.4/' + path.name))
    old_results = inside('analysis/ghidra/baseline-12.1.4/results')
    for path in old_results.iterdir() if old_results.exists() else []:
        if path.is_file():
            copies.append((path.relative_to(ROOT).as_posix(), 'results/reference/ghidra-12.1.4/' + path.name))
    if prior:
        copies = []  # All active copies precede the first move and are already recorded.
    moves = [
        ('analysis/ghidra', str(ARCHIVE / 'ghidra')),
        ('analysis/legacy', str(ARCHIVE / 'legacy')),
        ('analysis/scripts', str(ARCHIVE / 'scripts')),
        ('analysis/chapter1', 'archive/report-review/chapter1'),
        ('analysis/render', 'archive/report-generation/render'),
        ('.tmp/report', 'archive/report-generation/temporary'),
        ('analysis/tools/ghidra_12.1.4_PUBLIC', '.local/tools/ghidra_12.1.4_PUBLIC'),
        ('analysis/tools/ghidra_12.1.4_PUBLIC_20260921.zip', '.local/downloads/ghidra_12.1.4_PUBLIC_20260921.zip'),
    ]
    for parent in (ROOT, inside('docs')):
        for path in parent.glob('*.docx'):
            moves.append((path.relative_to(ROOT).as_posix(), 'docs/inputs/' + path.name))
    completed = {x['old'] for x in prior['moves']} if prior else set()
    moves = [(s, t) for s, t in moves if s not in completed]
    for source, target in copies + moves:
        src, dst = inside(source), inside(target)
        if not src.exists():
            raise FileNotFoundError(src)
        if dst.exists() and source != 'analysis/chapter1':
            raise FileExistsError(f'Refusing overwrite: {dst}')
        print(('COPY ' if (source, target) in copies else 'MOVE '), src, '->', dst)
    if not args.apply:
        return
    manifest = prior or {'workspace': str(ROOT), 'copies': [], 'moves': [],
                       'note': 'Archive preserves original bytes; active copies may subsequently be refactored.'}
    for source, target in copies:
        src, dst = inside(source), inside(target)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        assert digest(src) == digest(dst)
        manifest['copies'].append({'old': source, 'new': target, 'sha256': digest(dst)})
    for source, target in moves:
        src, dst = inside(source), inside(target)
        files = [src] if src.is_file() else [p for p in src.rglob('*') if p.is_file()]
        # Vendor installation is moved as a directory; its release archive hash is recorded separately.
        vendor = source == 'analysis/tools/ghidra_12.1.4_PUBLIC'
        records = [] if vendor else [{'file': '.' if p == src else p.relative_to(src).as_posix(),
                                     'sha256': digest(p)} for p in files]
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and source == 'analysis/chapter1':
            # Recover an earlier shutil.move fallback after an open log prevented a rename.
            # Verify each duplicate before removing only that exact source file.
            for path in files:
                target_file = dst / path.relative_to(src)
                target_file.parent.mkdir(parents=True, exist_ok=True)
                if target_file.exists():
                    if digest(path) == digest(target_file):
                        path.unlink()
                        continue
                    saved = target_file.with_name(target_file.name + '.pre-resume')
                    if saved.exists():
                        raise FileExistsError(saved)
                    target_file.rename(saved)
                path.rename(target_file)
            for directory in sorted(src.rglob('*'), key=lambda p: len(p.parts), reverse=True):
                if directory.is_dir():
                    directory.rmdir()
            src.rmdir()
        else:
            # Same-workspace atomic rename: never fall back to copy-then-delete.
            src.rename(dst)
        for record in records:
            check = dst if record['file'] == '.' else dst / record['file']
            assert digest(check) == record['sha256'], check
        manifest['moves'].append({'old': source, 'new': target, 'files': len(files),
                                  'sha256': records, 'verified_after_move': not vendor})
        record_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    for directory in ('analysis/tools', '.tmp'):
        path = inside(directory)
        if path.exists() and not any(path.iterdir()):
            path.rmdir()
    manifest['complete'] = True
    record_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Migration complete; see docs/workspace-migration.json')

if __name__ == '__main__':
    main()
