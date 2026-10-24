from copy import deepcopy
import os
from pathlib import Path
import shutil
import subprocess
import sys

from .paths import ROOT
from .storage import read_json, write_json
from .models import BenchmarkError
from .toolchain import backend, find_wsl_tool, probe

CONFIGS = ROOT / 'benchmark/configs'


def merge(base, override):
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def resolve_path(value):
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (ROOT / path).resolve()


def load_config(profile=None, overrides=None):
    result = read_json(CONFIGS / 'defaults.json')
    # Read the historical location first; new local configuration takes priority.
    for path in (ROOT / 'config/benchmark.local.json', CONFIGS / 'benchmark.local.json'):
        if path.is_file():
            result = merge(result, read_json(path))
    if os.environ.get('GHIDRA_HOME'):
        result['ghidra_home'] = os.environ['GHIDRA_HOME']
    if profile:
        path = resolve_path(profile) if Path(profile).suffix else CONFIGS / 'profiles' / (profile + '.json')
        result = merge(result, read_json(path))
    return merge(result, {k: v for k, v in (overrides or {}).items() if v is not None})


def save_local(config):
    # JSON round-trip ensures this is ordinary serializable local configuration.
    write_json(CONFIGS / 'benchmark.local.json', config)


def ghidra_installations(config):
    from benchmark.harness.runner import properties
    homes = list(config.get('ghidra_homes', {}).values())
    if config.get('ghidra_home'):
        homes.insert(0, config['ghidra_home'])
    homes += [str(p) for p in sorted((ROOT / '.local/tools').glob('ghidra_*_PUBLIC'), reverse=True)]
    found = {}
    for value in homes:
        home = resolve_path(value)
        try:
            version = properties(home)['application.version']
            found.setdefault(version, str(home))
        except (OSError, ValueError, KeyError):
            continue
    return found


def ghidra_home(config, version=None, explicit=None):
    from benchmark.harness.runner import properties
    if explicit:
        home = resolve_path(explicit)
    elif config.get('ghidra_home'):
        home = resolve_path(config['ghidra_home'])
        if version and properties(home).get('application.version') != version:
            homes = ghidra_installations(config)
            if version not in homes:
                raise BenchmarkError('MISSING_GHIDRA', f'Ghidra {version} is unavailable; configure ghidra_homes')
            home = Path(homes[version])
    else:
        homes = ghidra_installations(config)
        chosen = version or next(iter(homes), None)
        if chosen not in homes:
            raise BenchmarkError('MISSING_GHIDRA', f'Ghidra {chosen or "installation"} is unavailable; use Setup or --ghidra-home')
        home = Path(homes[chosen])
    if not (home / 'Ghidra/application.properties').is_file():
        raise BenchmarkError('MISSING_GHIDRA', f'Invalid Ghidra home: {home}')
    if version and properties(home).get('application.version') != version:
        raise BenchmarkError('INVALID_CONFIG', f'Selected home does not contain Ghidra {version}')
    for relative in ('Ghidra/Framework/Utility/lib/Utility.jar', 'support/analyzeHeadless.bat' if os.name == 'nt' else 'support/analyzeHeadless'):
        if not (home / relative).is_file():
            raise BenchmarkError('MISSING_GHIDRA', f'Incomplete Ghidra installation: {home / relative}')
    if not shutil.which('java'):
        raise BenchmarkError('MISSING_TOOL', 'Java is missing; install a JDK compatible with the selected Ghidra release')
    return home


def tool_path(config, name, required=False):
    value = config.get('tools', {}).get(name)
    candidates = [value] if value else {
        'gcc': ['riscv32-unknown-elf-gcc', 'riscv64-unknown-elf-gcc', 'riscv64-linux-gnu-gcc'],
        'clang': ['clang'],
        'objdump': ['riscv32-unknown-elf-objdump', 'riscv64-unknown-elf-objdump', 'llvm-objdump', 'objdump'],
        'readelf': ['riscv32-unknown-elf-readelf', 'riscv64-unknown-elf-readelf', 'llvm-readelf', 'readelf'],
    }[name]
    for candidate in candidates:
        if backend(config) == 'wsl':
            found = find_wsl_tool(config, candidate)
            if found:
                return found
            continue
        found = shutil.which(str(candidate))
        if not found and (Path(candidate).is_absolute() or len(Path(candidate).parts) > 1):
            path = resolve_path(candidate)
            found = str(path) if path.is_file() else None
        if found:
            return found
    if required:
        category = 'MISSING_COMPILER' if name in {'gcc', 'clang'} else 'MISSING_TOOL'
        raise BenchmarkError(category, f'{name} unavailable; configure tools.{name} in Setup/local configuration')
    return None


def version_text(path, config=None):
    try:
        proc = probe(config or {}, [str(path), '--version'])
        return (proc.stdout + proc.stderr).strip()
    except (OSError, subprocess.SubprocessError, BenchmarkError) as exc:
        return str(exc)


def doctor(config=None):
    from .testcase import list_testcases
    config = config or load_config()
    checks = []
    def add(name, ok, detail):
        checks.append({'check': name, 'ok': bool(ok), 'detail': str(detail)})
    add('Python >= 3.11', sys.version_info >= (3, 11), sys.version)
    add('workspace', True, ROOT)
    for name in ('gcc', 'clang', 'objdump', 'readelf'):
        path = tool_path(config, name)
        detail = f'{path}\n{version_text(path, config)}' if path else f'Configure tools.{name} in {backend(config)}; replay/byte fixtures need no compiler'
        compatible = bool(path)
        if path and name == 'objdump':
            option = '--version' if 'llvm' in Path(path).name.lower() else '-i'
            try:
                result = probe(config, [path, option])
                compatible = result.returncode == 0 and 'riscv' in (result.stdout + result.stderr).lower()
                if not compatible:
                    detail += '\nThis objdump does not advertise RISC-V; configure a RISC-V/LLVM objdump for source cases.'
            except (OSError, subprocess.SubprocessError, BenchmarkError) as exc:
                compatible = False
                detail += '\n' + str(exc)
        if path and name == 'gcc':
            try:
                result = probe(config, [path, '-dumpmachine'])
                compatible = result.returncode == 0 and result.stdout.strip().startswith('riscv')
                if not compatible:
                    detail += '\nRequires a RISC-V cross GCC; host compiler is unsupported.'
            except (OSError, subprocess.SubprocessError, BenchmarkError):
                compatible = False
        add(name, compatible, detail)
    homes = ghidra_installations(config)
    try:
        home = ghidra_home(config, config.get('ghidra_version'))
        add('Ghidra / analyzeHeadless / Java', True, home)
    except (BenchmarkError, ValueError) as exc:
        add('Ghidra / analyzeHeadless / Java', False, exc)
    add('DumpRecovery.java', (ROOT / 'benchmark/ghidra_scripts/DumpRecovery.java').is_file(), 'benchmark/ghidra_scripts/DumpRecovery.java')
    try:
        cases = list_testcases()
        add('testcase manifests', bool(cases), f'{len(cases)} valid manifests')
    except (OSError, ValueError) as exc:
        add('testcase manifests', False, exc)
    try:
        target = resolve_path(config['runs_dir'])
        target.mkdir(parents=True, exist_ok=True)
        import uuid
        write_probe = target / ('.write-probe-' + uuid.uuid4().hex)
        with write_probe.open('x') as stream:
            stream.write('probe')
        write_probe.unlink()
        add('run directory writable', True, target)
    except OSError as exc:
        add('run directory writable', False, exc)
    return {'workspace': str(ROOT), 'toolchain': config.get('toolchain', {'backend': 'native'}), 'ghidra_versions': homes, 'checks': checks,
            'note': 'Missing compilers do not prevent fixture/replay runs. Host MinGW GCC is not auto-selected for RV32I.'}
