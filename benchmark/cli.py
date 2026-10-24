"""Unified RV32I benchmark commands; execution lives in BenchmarkRunner."""
import argparse
from dataclasses import asdict
import json
import subprocess
import sys

from .core.config import doctor, load_config, resolve_path
from .core.models import BenchmarkError, RunConfig
from .core.paths import ROOT
from .core.runner import BenchmarkRunner
from .core.storage import list_results
from .core.testcase import get_testcase, list_testcases


def parser():
    main = argparse.ArgumentParser(description=__doc__)
    commands = main.add_subparsers(dest='command', required=True)
    sub = commands.add_parser('doctor')
    sub.add_argument('--ghidra-home')
    commands.add_parser('list')
    sub = commands.add_parser('show')
    sub.add_argument('testcase')
    for command in ('run', 'run-all', 'replay', 'verify', 'export-cfr'):
        sub = commands.add_parser(command)
        if command in {'run', 'replay'}:
            sub.add_argument('testcase', nargs='?')
        sub.add_argument('--compiler', choices=['fixture', 'gcc', 'clang'])
        sub.add_argument('--opt', dest='optimization')
        sub.add_argument('--ghidra-home')
        sub.add_argument('--version', '--ghidra-version', dest='ghidra_version')
        sub.add_argument('--extra-flag', action='append', default=[])
        sub.add_argument('--analysis-mode', choices=['baseline+project', 'baseline'], default='baseline+project')
        sub.add_argument('--timeout', type=int)
        sub.add_argument('--k', type=int, default=8)
        sub.add_argument('--budget', type=int, default=200)
        sub.add_argument('--profile')
        sub.add_argument('--notes', default='')
        sub.add_argument('--out', dest='output')
        sub.add_argument('--expect-reference', action='store_true')
    sub = commands.add_parser('results')
    sub.add_argument('--json', action='store_true')
    sub = commands.add_parser('ui')
    sub.add_argument('--port', type=int, default=8501)
    return main


def launch_ui(port=8501):
    from .ui.dependencies import add_local_packages
    add_local_packages()
    try:
        import streamlit
    except ImportError:
        raise BenchmarkError('MISSING_TOOL', 'Streamlit is missing. Install: python -m pip install -r benchmark/requirements-ui.txt')
    import os
    environment = dict(os.environ)
    environment['PYTHONPATH'] = os.pathsep.join([str(ROOT / '.local/python'), str(ROOT), environment.get('PYTHONPATH', '')])
    return subprocess.call([sys.executable, '-m', 'streamlit', 'run', str(ROOT / 'benchmark/ui/app.py'),
                            '--server.address=127.0.0.1', '--server.port=' + str(port),
                            '--global.developmentMode=false', '--server.headless=true',
                            '--browser.gatherUsageStats=false'], cwd=ROOT, env=environment)


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == 'doctor':
            config = load_config(overrides={'ghidra_home': args.ghidra_home})
            if args.ghidra_home:
                from .harness.runner import properties
                config['ghidra_version'] = properties(resolve_path(args.ghidra_home))['application.version']
            print(json.dumps(doctor(config), ensure_ascii=False, indent=2))
            return 0
        if args.command == 'list':
            for case in list_testcases():
                print(f'{case.id}\t{case.data["kind"]}\t{case.data["name"]}\t{", ".join(case.data.get("tags", []))}')
            return 0
        if args.command == 'show':
            print(json.dumps(get_testcase(args.testcase).data, ensure_ascii=False, indent=2))
            return 0
        if args.command == 'results':
            records = list_results(resolve_path(load_config()['runs_dir']))
            if args.json:
                print(json.dumps(records, ensure_ascii=False, indent=2))
            else:
                for record in records:
                    print(f'{record["run_id"]}\t{record["status"]}\t{record["runtime"]:.2f}s\t{record["directory"]}')
            return 0
        if args.command == 'ui':
            return launch_ui(args.port)
        values = vars(args).copy()
        command = values.pop('command')
        values['extra_flags'] = values.pop('extra_flag')
        values['mode'] = 'run' if command == 'run-all' else command
        jobs = [RunConfig(**values)]
        if command == 'run-all':
            if values.get('output'):
                raise BenchmarkError('INVALID_CONFIG', 'run-all creates a unique directory per job; omit --out')
            jobs = []
            for case in list_testcases():
                compilers = [values['compiler']] if values['compiler'] else case.data['compilers']
                opts = [values['optimization']] if values['optimization'] else case.data['optimizations']
                for compiler in compilers:
                    for opt in opts:
                        if compiler in case.data['compilers'] and opt in case.data['optimizations']:
                            jobs.append(RunConfig(**dict(values, testcase=case.id, compiler=compiler, optimization=opt)))
            if not jobs:
                raise BenchmarkError('INVALID_CONFIG', 'No jobs match compiler/optimization selections')
        status = 0
        for config in jobs:
            result = BenchmarkRunner().run(config)
            print(f'Run directory: {result.directory}')
            print(f'{result.status}; {result.runtime:.2f}s')
            for row in result.cases:
                if 'baseline' in row:
                    print(f'{row["case"]}: baseline={row["baseline"]["targets"]}; project={row["finite_set"]}')
            if result.failure:
                print(json.dumps(asdict(result.failure), ensure_ascii=False), file=sys.stderr)
                status = 1
        return status
    except (BenchmarkError, OSError, ValueError, KeyError) as exc:
        print(f'FAIL: {exc.info.category if isinstance(exc, BenchmarkError) else type(exc).__name__}: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
