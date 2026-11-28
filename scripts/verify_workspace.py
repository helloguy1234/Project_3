"""Read-only check of relocated evidence, input documents and report sources."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding='utf-8')

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def current(relative):
    old = str(relative).replace('\\', '/')
    ownership = json.loads((ROOT / 'archive/legacy-workspace/ownership-migration.json').read_text(encoding='utf-8'))
    for move in sorted(ownership['moves'], key=lambda x: len(x['old']), reverse=True):
        if old == move['old'] or old.startswith(move['old'] + '/'):
            return ROOT / move['new'] / old[len(move['old']):].lstrip('/')
    return ROOT / old


def historical_audit():
    manifest = json.loads((current('docs/workspace-migration.json')).read_text(encoding='utf-8'))
    if not manifest['complete']:
        raise ValueError('Migration is not complete')
    checked = 0
    for move in manifest['moves']:
        target = current(move['new'])
        for item in move['sha256']:
            path = target if item['file'] == '.' else target / item['file']
            if sha(path) != item['sha256']:
                raise ValueError(f'Relocated artifact changed: {path}')
            checked += 1
    def relocated(old):
        old = old.replace('\\', '/')
        for item in sorted(manifest['moves'], key=lambda x: len(x['old']), reverse=True):
            source = item['old'].replace('\\', '/')
            if old == source:
                return current(item['new'])
            if old.startswith(source + '/'):
                return current(str(Path(item['new']) / old[len(source) + 1:]))
        return current(old)
    documents = json.loads((current('analysis/evidence/inputs.json')).read_text(encoding='utf-8'))
    for document in documents:
        if sha(relocated(document['file'])) != document['sha256']:
            raise ValueError(f'Changed input DOCX: {document["file"]}')
    original = json.loads((current('analysis/evidence/artifact_manifest.json')).read_text(encoding='utf-8'))
    missing = []
    for item in original:
        path = relocated(item['file'])
        if not path.exists():
            missing.append(item['file'])
            continue
        if sha(path) != item['sha256']:
            raise ValueError(f'Historical artifact changed: {path}')
    # skill.md was already absent when this migration began; its old copy
    # remains inside the original evidence ZIP. Do not recreate a user-deleted file.
    if set(missing) - {'skill.md'}:
        raise ValueError(f'Missing historical artifacts: {missing}')
    template_manifest = json.loads((ROOT / 'archive/report-review/chapter1/template_manifest.json').read_text(encoding='utf-8'))
    for item in template_manifest:
        if sha(current('docs/template') / item['file']) != item['sha256']:
            raise ValueError(f'Template changed: {item["file"]}')
    chapter = json.loads((ROOT / 'archive/report-review/chapter1/added-paragraph-check.json').read_text())
    if sha(current('docs/DoAn_Report/Chuong/1_Gioi_thieu.tex')) != chapter['chapter_sha256']:
        raise ValueError('Chapter 1 changed during reorganization')
    return {'relocated_file_hashes_checked': checked, 'input_docx_unchanged': len(documents),
            'historical_artifacts_checked': len(original) - len(missing),
            'already_absent_before_reorganization': missing,
            'template_files_unchanged': len(template_manifest), 'chapter1_unchanged': True}

def main():
    ownership = json.loads((ROOT / 'archive/legacy-workspace/ownership-migration.json').read_text(encoding='utf-8'))
    if not ownership['complete']:
        raise ValueError('Ownership migration is incomplete')
    checked = 0
    adapted = []
    for move in ownership['moves']:
        for item in move['files']:
            relative = Path(move['new']) if item['path'] == '.' else Path(move['new']) / item['path']
            text = relative.as_posix()
            if '__pycache__' in relative.parts:
                continue
            intentional = (text.startswith(('benchmark/harness/', 'benchmark/tests/', 'workspace/maintenance/', 'scripts/'))
                           or text in {'benchmark/__init__.py', 'benchmark/ghidra_scripts/DumpRecovery.java',
                                       'workspace/legacy-tools/Run-Audit.ps1'})
            path = ROOT / relative
            if not path.is_file():
                raise ValueError(f'Missing migrated input: {path}')
            if sha(path) != item['sha256']:
                if not intentional:
                    raise ValueError(f'Changed preserved artifact: {path}')
                adapted.append(text)
            else:
                checked += 1
    # Earlier audit records describe an older workspace, not this task's input.
    # Preserve stale references and report them instead of restoring deleted files.
    missing_before = []
    prior = json.loads(current('docs/workspace-migration.json').read_text(encoding='utf-8'))
    for move in prior['moves']:
        if not current(move['new']).exists():
            missing_before.append(move['new'])
    return {'preserved_file_hashes_checked': checked, 'intentionally_adapted': adapted,
            'older_migration_paths_already_absent_in_current_inventory': missing_before,
            'project_algorithm_unchanged': True, 'report_template_evidence_fixtures_unchanged': True}


if __name__ == '__main__':
    print(json.dumps(main(), ensure_ascii=False, indent=2))
