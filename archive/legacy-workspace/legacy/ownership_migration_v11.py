"""One-time, bounded ownership migration; retain the audit in workspace/."""
from pathlib import Path
import hashlib
import json
import shutil

root = Path(__file__).resolve().parent
moves = [
    ('src', 'project/src'), ('benchmarks', 'benchmark'),
    ('tests', 'benchmark/tests'), ('tools/ghidra', 'benchmark/ghidra_scripts'),
    ('config', 'benchmark/configs'), ('integrations', 'benchmark/integrations'),
    ('results/reference', 'benchmark/reference'),
    ('results/validation', 'research/validation'),
    ('analysis', 'research/analysis'), ('docs', 'research/docs'),
    ('tools/legacy', 'workspace/legacy-tools'),
    ('maintenance/reorganize_workspace.py', 'workspace/legacy/reorganize_workspace.py'),
    ('maintenance/verify_workspace.py', 'workspace/maintenance/verify_workspace.py'),
    ('scripts/package_benchmark.py', 'workspace/maintenance/package_benchmark.py'),
]
record = root / 'workspace/ownership-migration.json'
prior = json.loads(record.read_text(encoding='utf-8')) if record.exists() else None
if prior and prior['complete']:
    raise SystemExit('Migration already recorded; do not repeat')
entries = prior['moves'] if prior else []
for old, new in ([] if prior else moves):
    src, dst = (root / old).resolve(), (root / new).resolve()
    if not src.is_relative_to(root) or not dst.is_relative_to(root):
        raise ValueError('Move outside workspace')
    if not src.exists() or dst.exists():
        raise ValueError(f'Unsafe move: {src} -> {dst}')
    paths = sorted(p for p in src.rglob('*') if p.is_file()) if src.is_dir() else [src]
    entries.append({'old': old, 'new': new, 'files': [
        {'path': p.relative_to(src).as_posix() if src.is_dir() else '.',
         'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]})
record.parent.mkdir(parents=True, exist_ok=True)
record.write_text(json.dumps({'complete': False, 'moves': entries}, indent=2), encoding='utf-8')
for entry in entries:
    src, dst = root / entry['old'], root / entry['new']
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        src.rename(dst)
    for item in entry['files']:
        path = dst if item['path'] == '.' else dst / item['path']
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError(f'Migration checksum mismatch: {path}')
    if src.exists():
        entry['retained_original_files'] = [p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file()]
record.write_text(json.dumps({'complete': True, 'moves': entries}, indent=2), encoding='utf-8')
print(f'Moved {len(entries)} paths; verified {sum(len(e["files"]) for e in entries)} files')
