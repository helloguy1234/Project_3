from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import uuid

from .paths import ROOT


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def new_run(output=None, kind='run', runs_dir=None):
    base = Path(runs_dir or ROOT / 'benchmark/runs').resolve()
    name = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + kind + '-' + uuid.uuid4().hex[:8]
    path = Path(output).resolve() if output else base / name
    protected = ['project', 'research', '.local', 'archive', '.git', 'workspace',
                 'src', 'benchmarks', 'docs', 'analysis', 'tools', 'tests', 'config', 'results', 'scripts']
    if path == ROOT or any(path.is_relative_to(ROOT / p) for p in protected):
        raise ValueError(f'Output is inside protected inputs: {path}')
    bench = ROOT / 'benchmark'
    if path == bench or (path.is_relative_to(bench) and not any(
            path.is_relative_to(bench / p) and path != bench / p for p in ('runs', 'exports'))):
        raise ValueError(f'Output is inside protected benchmark inputs: {path}')
    # Refuse output ancestors of input roots, including a misconfigured run base.
    if ROOT.is_relative_to(path) or path == base:
        raise ValueError(f'Output would contain protected inputs or replace the run root: {path}')
    path.mkdir(parents=True, exist_ok=False)
    return path


def list_results(runs_dir):
    results = []
    for path in sorted(Path(runs_dir).glob('*/run.json'), reverse=True):
        try:
            record = read_json(path)
            if record.get('schema_version') == 2:
                record['directory'] = str(path.parent.resolve())
                results.append(record)
        except (OSError, ValueError):
            continue
    return results
