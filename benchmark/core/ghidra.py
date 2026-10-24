from pathlib import Path
import shutil

from benchmark.harness.runner import properties
from .process import invoke


def ghidra_command(home, run, import_path, script_dir, site=None):
    home, run = Path(home), Path(run)
    work = run / 'ghidra'
    command = [shutil.which('java') or 'java', '-Xmx2G', '-XX:ParallelGCThreads=2', '-XX:CICompilerCount=2',
               '-Djava.system.class.loader=ghidra.GhidraClassLoader', '-Dfile.encoding=UTF-8']
    for prop, folder in (('settingsdir', 'settings'), ('cachedir', 'cache'), ('tempdir', 'temp')):
        command.append('-Dapplication.' + prop + '=' + str(work / folder))
    command += ['-cp', str(home / 'Ghidra/Framework/Utility/lib/Utility.jar'),
                'ghidra.Ghidra', 'ghidra.app.util.headless.AnalyzeHeadless', str(work / 'project'),
                'RecoveryBaseline', '-import', str(import_path), '-processor', 'RISCV:LE:32:default',
                '-cspec', 'gcc', '-scriptPath', str(script_dir), '-postScript', 'DumpRecovery.java', str(run / 'raw')]
    if site:
        command.append(site)
    return command + ['-log', str(run / 'headless.log'), '-scriptlog', str(run / 'script.log'),
                      '-max-cpu', '2', '-analysisTimeoutPerFile', '60']


def analyze(home, run, timeout, site=None):
    for name in ('project', 'settings', 'cache', 'temp'):
        (run / 'ghidra' / name).mkdir(parents=True)
    (run / 'raw').mkdir()
    command = ghidra_command(home, run, run / 'binary/*.elf', run / 'implementation/benchmark/ghidra_scripts', site)
    shutil.copy2(home / 'Ghidra/application.properties', run / 'application.properties')
    invoke(command, run, 'ghidra', timeout, 'GHIDRA_FAILED')
    return run / 'raw', {**properties(home), 'home': str(home), 'command': command, 'measurement': 'FRESH_GHIDRA_ANALYSIS'}
