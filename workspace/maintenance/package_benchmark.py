#!/usr/bin/env python3
"""Package active sources, fixtures, small references and docs; exclude installations/cache/archive."""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding='utf-8')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    target = args.out or ROOT / 'benchmark/exports' / ('rv32i-reproduce-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '.zip')
    if target.exists():
        raise FileExistsError(target)
    allowed = {'.py', '.java', '.ps1', '.json', '.txt', '.log', '.elf', '.ld', '.c', '.s', '.S', '.md', '.tex', '.bib', '.pdf', '.docx', '.png', '.jpg', '.jpeg'}
    roots = ['benchmark', 'project', 'scripts', 'src', 'benchmarks', 'tests', 'research/docs', 'research/analysis/evidence', 'research/validation', 'workspace/maintenance']
    files = {ROOT / name for name in ('README.md', 'AGENTS.md', '.gitignore', 'migration-plan.md',
             'CHAT_CONTEXT.md', 'project_tree.txt', 'research/README.md', 'workspace/README.md', 'workspace/ownership-migration.json')}
    for folder in roots:
        for path in (ROOT / folder).rglob('*'):
            if not path.is_file() or path.suffix.lower() not in allowed:
                continue
            if any(part in {'__pycache__', 'build', 'compiled-bundles', 'runs', 'exports', '.archive'} for part in path.relative_to(ROOT).parts):
                continue
            if path.name == 'benchmark.local.json' or path.name.startswith('.~lock.') or '-blx' in path.stem:
                continue
            files.add(path)
    # Historic migration tools require archive snapshots, so do not bundle them.
    inventory = [{'file': p.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size} for p in sorted(files)]
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, 'x', compression=zipfile.ZIP_DEFLATED) as package:
        for path in sorted(files):
            entry = zipfile.ZipInfo(path.relative_to(ROOT).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            package.writestr(entry, path.read_bytes())
        package.writestr('PACKAGE_MANIFEST.json', json.dumps(inventory, ensure_ascii=False, indent=2).encode('utf-8'))
    with zipfile.ZipFile(target) as package:
        if package.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
    print(json.dumps({'archive': str(target.resolve()), 'files': len(files), 'bytes': target.stat().st_size}, indent=2))

if __name__ == '__main__':
    main()
