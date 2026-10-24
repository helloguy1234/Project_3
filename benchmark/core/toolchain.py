"""Native/WSL tool invocation; Ghidra retains its host-side launcher."""
from pathlib import PureWindowsPath
import re
import shutil
import subprocess

from .models import BenchmarkError
from .paths import ROOT


def backend(config):
    value = config.get('toolchain', {}).get('backend', 'native')
    if value not in {'native', 'wsl'}:
        raise BenchmarkError('INVALID_CONFIG', 'toolchain.backend must be native or wsl')
    return value


def wsl_prefix(config):
    executable = shutil.which('wsl.exe') or shutil.which('wsl')
    if not executable:
        raise BenchmarkError('MISSING_TOOL', 'WSL launcher unavailable; select native or install/configure WSL')
    command = [executable]
    distribution = config.get('toolchain', {}).get('distribution')
    if distribution:
        command += ['--distribution', distribution]
    return command


def wsl_path(config, value):
    value = str(value)
    if not re.match(r'^[A-Za-z]:[/\\]', value):
        return value
    command = [*wsl_prefix(config), '--exec', 'wslpath', '-a', '-u', PureWindowsPath(value).as_posix()]
    try:
        result = subprocess.run(command, capture_output=True, text=True, errors='replace', timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        raise BenchmarkError('MISSING_TOOL', f'WSL path translation failed: {exc}', command) from exc
    converted = result.stdout.strip()
    if result.returncode or not converted.startswith('/'):
        message = (result.stdout + result.stderr).replace('\x00', '').strip()
        raise BenchmarkError('MISSING_TOOL', f'WSL path translation failed: {message}', command)
    return converted


def tool_command(config, command):
    if backend(config) == 'native':
        return [str(x) for x in command]
    converted = []
    for value in command:
        value = str(value)
        # Common flags with attached Windows paths are translated explicitly.
        for prefix in ('--sysroot=', '-I', '-L', '-B'):
            if value.startswith(prefix) and re.match(r'^[A-Za-z]:[/\\]', value[len(prefix):]):
                value = prefix + wsl_path(config, value[len(prefix):])
                break
        else:
            value = wsl_path(config, value)
        converted.append(value)
    return [*wsl_prefix(config), '--cd', wsl_path(config, ROOT), '--exec', *converted]


def probe(config, command):
    return subprocess.run(tool_command(config, command), capture_output=True, text=True, errors='replace', timeout=15)


def find_wsl_tool(config, candidate):
    # Executable is a separate argv element; no command string interpolation.
    command = [*wsl_prefix(config), '--exec', 'which', str(candidate)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, errors='replace', timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() if result.returncode == 0 else None
