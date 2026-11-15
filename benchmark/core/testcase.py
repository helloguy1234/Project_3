from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import uuid

from .paths import ROOT
from .storage import read_json, write_json

CASES = ROOT / 'benchmark/testcases'


@dataclass
class TestCase:
    manifest: Path
    data: dict

    @property
    def id(self):
        return self.data['id']

    @property
    def source(self):
        return (self.manifest.parent / self.data['source']).resolve()


def validate(data, directory=None):
    if data.get('schema_version') != 1:
        raise ValueError('Testcase schema_version must be 1')
    for key in ('id', 'name', 'source', 'kind', 'ground_truth', 'site'):
        if key not in data:
            raise ValueError(f'Missing testcase field: {key}')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', data['id']):
        raise ValueError('ID must contain only letters, digits, underscore or hyphen')
    if data['kind'] not in ('fixture', 'source'):
        raise ValueError('kind must be fixture or source')
    source = Path(data['source'])
    if source.is_absolute() or '..' in source.parts:
        raise ValueError('Source must be a testcase-local relative file')
    if directory:
        path = (Path(directory) / source).resolve()
        if not path.is_relative_to(Path(directory).resolve()) or not path.is_file():
            raise ValueError(f'Missing/unsafe source: {path}')
    gt = data['ground_truth']
    if gt.get('kind') not in ('FINITE', 'UNKNOWN'):
        raise ValueError('ground_truth.kind must be FINITE or UNKNOWN')
    if gt.get('type') not in ('addresses', 'labels'):
        raise ValueError('ground_truth.type must be addresses or labels')
    targets = gt.get('targets', [])
    if not isinstance(targets, list) or len(set(targets)) != len(targets):
        raise ValueError('Ground-truth targets must be a list without duplicates')
    if gt['kind'] == 'FINITE' and not targets:
        raise ValueError('Finite ground truth requires explicit nonempty targets')
    if gt['kind'] == 'UNKNOWN' and targets:
        raise ValueError('UNKNOWN ground truth cannot carry a finite target list')
    align = int(data.get('alignment', 2 if data.get('rvc') or data.get('is_rvc') or 'c' in str(data.get('isa', '')).lower() or 'rv32c' in str(data.get('arch', '')).lower() else 4))
    if align not in (2, 4):
        align = 4
    if gt['type'] == 'addresses':
        for target in targets:
            value = int(target, 0)
            if value < 0 or value > 0xffffffff or value % align:
                raise ValueError('RV32 targets must be aligned 32-bit virtual addresses')
    if data['kind'] == 'fixture' and (not data.get('fixture_id') or not re.fullmatch('[0-9a-f]{64}', data.get('binary_sha256', ''))):
        raise ValueError('Fixture requires fixture_id and binary_sha256')
    if data['kind'] == 'source' and source.suffix not in ('.c', '.s', '.S'):
        raise ValueError('Source must be .c, .s or .S')
    if data.get('site_type', 'address') not in ('address', 'label'):
        raise ValueError('site_type must be address or label')
    if data.get('site_type', 'address') == 'address':
        address = int(data['site'], 0)
        if not 0 <= address <= 0xffffffff or address % align:
            raise ValueError('Site must be an aligned RV32 address')
    if not data.get('compilers') or not set(data['compilers']) <= {'fixture', 'gcc', 'clang'}:
        raise ValueError('Select fixture, gcc or clang compilers')
    if data['kind'] == 'fixture' and data['compilers'] != ['fixture']:
        raise ValueError('Pinned fixtures have no compiler/optimization matrix')
    if data['kind'] == 'source' and 'fixture' in data['compilers']:
        raise ValueError('Source cases require gcc or clang')
    if not data.get('optimizations') or not set(data['optimizations']) <= {'O0', 'O1', 'O2', 'O3', 'Os', 'Og', 'Oz'}:
        raise ValueError('Invalid optimization levels')
    return data


def load_testcase(path):
    path = Path(path).resolve()
    data = read_json(path)
    validate(data, path.parent)
    if path.parent.name != data['id']:
        raise ValueError('Directory name must match testcase ID')
    return TestCase(path, data)


def list_testcases():
    return [load_testcase(p) for p in sorted(CASES.glob('*/testcase.json'))]


def get_testcase(identifier):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', identifier):
        raise ValueError('Invalid testcase ID')
    return load_testcase(CASES / identifier / 'testcase.json')


def save_testcase(data, source_text, original_id=None):
    validate(data)
    directory = CASES / data['id']
    if original_id and original_id != data['id']:
        raise ValueError('Use Clone to create a new ID')
    if original_id:
        old = get_testcase(original_id)
        if old.data['kind'] == 'fixture':
            raise ValueError('Pinned fixtures are read-only; create a separate source testcase')
    elif directory.exists():
        raise ValueError('Testcase already exists')
    if data['kind'] != 'source':
        raise ValueError('Only source testcases can be edited')
    directory.mkdir(parents=True, exist_ok=True)
    write_json(directory / 'testcase.json', data)
    path = directory / data['source']
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source_text, encoding='utf-8')
    return get_testcase(data['id'])


def clone_testcase(identifier, new_id):
    case = get_testcase(identifier)
    data = dict(case.data, id=new_id, name=case.data['name'] + ' (clone)')
    validate(data)
    target = CASES / new_id
    if target.exists():
        raise ValueError('Clone ID already exists')
    shutil.copytree(case.manifest.parent, target)
    write_json(target / 'testcase.json', data)
    return get_testcase(new_id)


def archive_testcase(identifier, confirmed=False):
    if not confirmed:
        raise ValueError('Explicit delete confirmation is required')
    case = get_testcase(identifier)
    if case.data['kind'] == 'fixture':
        raise ValueError('Pinned research fixtures cannot be deleted through the manager')
    archive = CASES / '.archive'
    archive.mkdir(exist_ok=True)
    # Both paths are resolved and bounded before moving the directory.
    source = case.manifest.parent.resolve()
    destination = (archive / (identifier + '-' + uuid.uuid4().hex[:8])).resolve()
    if not source.is_relative_to(CASES.resolve()) or not destination.is_relative_to(archive.resolve()):
        raise ValueError('Unsafe archive path')
    source.rename(destination)
    return destination
