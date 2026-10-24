from pathlib import Path
import subprocess

from .models import BenchmarkError
from .paths import ROOT
from .storage import read_json, write_json


def invoke(command, run, label, timeout, category, cwd=None):
    logs = Path(run) / 'logs'
    logs.mkdir(exist_ok=True)
    stdout, stderr = logs / (label + '.stdout.txt'), logs / (label + '.stderr.txt')
    commands = Path(run) / 'commands.json'
    history = read_json(commands) if commands.exists() else []
    entry = {'stage': label, 'argv': [str(x) for x in command], 'cwd': str(cwd or ROOT), 'timeout': timeout,
             'stdout': str(stdout.relative_to(run)), 'stderr': str(stderr.relative_to(run))}
    history.append(entry)
    write_json(commands, history)
    try:
        with stdout.open('w', encoding='utf-8') as out, stderr.open('w', encoding='utf-8') as err:
            proc = subprocess.run(entry['argv'], cwd=cwd or ROOT, stdout=out, stderr=err, timeout=timeout)
        entry['returncode'] = proc.returncode
        if proc.returncode:
            raise BenchmarkError(category, f'{label} exited with status {proc.returncode}; inspect logs', entry['argv'], entry['stdout'], entry['stderr'])
    except subprocess.TimeoutExpired as exc:
        raise BenchmarkError('TIMEOUT', f'{label} exceeded {timeout}s', entry['argv'], entry['stdout'], entry['stderr']) from exc
    except OSError as exc:
        raise BenchmarkError(category, f'{label}: {exc}', entry['argv'], entry['stdout'], entry['stderr']) from exc
    finally:
        write_json(commands, history)
    return stdout.read_text(encoding='utf-8', errors='replace')
