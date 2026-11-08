"""One authoritative pipeline for CLI, GUI, matrix jobs and legacy commands."""
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys
import time
import traceback

from benchmark.harness import runner as adapters
from benchmark.harness.cfr import va_to_offset
from .compiler import compile_source, symbols, validate_elf, validate_disassembler
from .config import ghidra_home, load_config, resolve_path, tool_path
from .ghidra import analyze
from .models import BenchmarkError, FailureInfo, RunConfig, RunResult
from .paths import ROOT
from .process import invoke
from .storage import new_run, read_json, sha, write_json
from .testcase import get_testcase, list_testcases
from .toolchain import tool_command


class BenchmarkRunner:
    def run(self, config: RunConfig) -> RunResult:
        started = time.perf_counter()
        # Directory errors cannot be persisted at an unsafe/existing destination.
        try:
            settings = load_config(config.profile)
            run = new_run(config.output, config.mode, resolve_path(settings['runs_dir']))
        except (OSError, ValueError, KeyError) as exc:
            raise BenchmarkError('INVALID_CONFIG', str(exc)) from exc
        result = RunResult(run.name, str(run), config=asdict(config), metadata={
            'created_utc': datetime.now(timezone.utc).isoformat(), 'python': sys.version,
            'invocation': sys.argv, 'effective_settings': settings})
        write_json(run / 'run.json', result.to_dict())
        stage = 'INVALID_CONFIG'
        try:
            if config.mode not in {'run', 'replay', 'verify', 'export-cfr'}:
                raise BenchmarkError('INVALID_CONFIG', 'Invalid execution mode')
            timeout = config.timeout if config.timeout is not None else settings['timeout']
            if min(config.k, config.budget, timeout) < 1:
                raise BenchmarkError('INVALID_CONFIG', 'k, budget and timeout must be positive')
            if config.analysis_mode not in {'baseline+project', 'baseline'}:
                raise BenchmarkError('INVALID_CONFIG', 'Unsupported analysis mode')
            stage = 'INVALID_TESTCASE'
            selected = [get_testcase(config.testcase)] if config.testcase else [c for c in list_testcases() if c.data['kind'] == 'fixture' and 'pinned-fixture' in c.data.get('tags', [])]
            if not selected:
                raise BenchmarkError('INVALID_TESTCASE', 'No testcases selected')
            source_case = selected[0] if len(selected) == 1 and selected[0].data['kind'] == 'source' else None
            if any(c.data['kind'] == 'source' for c in selected) and not source_case:
                raise BenchmarkError('INVALID_TESTCASE', 'Use one RunConfig per source testcase')
            for case in selected:
                shutil.copytree(case.manifest.parent, run / 'testcases' / case.id)
            result.metadata['testcases'] = {case.id: {
                'manifest_sha256': sha(run / 'testcases' / case.id / 'testcase.json'),
                'source_sha256': sha(run / 'testcases' / case.id / case.data['source']),
                'manifest': case.data} for case in selected}
            self._snapshot_implementation(run, result)
            compiler = config.compiler or (source_case.data['compilers'][0] if source_case else 'fixture')
            optimization = config.optimization or (source_case.data['optimizations'][0] if source_case else 'O0')
            version = config.ghidra_version or settings['ghidra_version']
            if source_case and compiler not in source_case.data['compilers']:
                raise BenchmarkError('INVALID_CONFIG', 'Compiler is not enabled in testcase manifest')
            if source_case and optimization not in source_case.data['optimizations']:
                raise BenchmarkError('INVALID_CONFIG', 'Optimization is not enabled in testcase manifest')
            if source_case and not config.compiler and settings.get('compiler') in source_case.data['compilers']:
                compiler = settings['compiler']
            if source_case and not config.optimization and settings.get('optimization') in source_case.data['optimizations']:
                optimization = settings['optimization']
            if not source_case and (compiler != 'fixture' or optimization != 'O0' or config.extra_flags):
                raise BenchmarkError('INVALID_CONFIG', 'Pinned byte fixtures have no compiler/optimization/extra flags')
            home = None
            if config.mode == 'run':
                home = ghidra_home(settings, config.ghidra_version or (None if config.ghidra_home else version), config.ghidra_home)
            if source_case and config.mode != 'run':
                raise BenchmarkError('INVALID_CONFIG', 'Source testcases require a fresh run; replay is locked to pinned fixture binaries')
            stage = 'GROUND_TRUTH_INVALID'
            if source_case:
                # Preflight dependencies before compiling or starting Ghidra.
                for name in (compiler, 'objdump'):
                    tool_path(settings, name, required=True)
                validate_disassembler(settings, run)
                if source_case.data['ground_truth']['type'] == 'labels' or source_case.data.get('site_type') == 'label':
                    tool_path(settings, 'readelf', required=True)
                (run / 'fixtures').mkdir()
                (run / 'source').mkdir()
                shutil.copytree(run / 'testcases' / source_case.id, run / 'source', dirs_exist_ok=True)
                stage = 'COMPILE_FAILED'
                binary, compiler_info = compile_source(settings, source_case, run, compiler, optimization,
                                                       [*settings.get('extra_flags', []), *config.extra_flags], timeout)
                result.metadata['compiler'] = compiler_info
                data = validate_elf(binary)
                stage = 'GROUND_TRUTH_INVALID'
                values = symbols(settings, binary, run, timeout) if source_case.data['ground_truth']['type'] == 'labels' or source_case.data.get('site_type') == 'label' else {}
                gt = source_case.data['ground_truth']
                targets = [hex(values[x]) for x in gt['targets']] if gt['type'] == 'labels' else gt['targets']
                site = hex(values[source_case.data['site']]) if source_case.data.get('site_type') == 'label' else source_case.data['site']
                cases = [{'name': source_case.id, 'file': binary.name, 'site': site,
                          'ground_truth': targets, 'ground_truth_kind': gt['kind'], 'sha256': sha(binary)}]
                for target in [site, *targets]:
                    va_to_offset(data, int(target, 0))
                write_json(run / 'fixtures/manifest.json', cases)
                objdump = tool_path(settings, 'objdump', required=True)
                listing = invoke(tool_command(settings, [objdump, '-d', str(binary)]), run, 'disassembly', timeout, 'MISSING_TOOL')
                (run / 'disassembly').mkdir()
                (run / 'disassembly' / (source_case.id + '.txt')).write_text(listing, encoding='utf-8')
                result.metadata['ground_truth_validation'] = 'User-declared manifest; symbols and executable file mappings checked; not a reachability proof'
            else:
                stage = 'GROUND_TRUTH_INVALID'
                cases, verified, export = adapters.build_and_verify(run)
                by_name = {c['name']: c for c in cases}
                selected_cases = []
                for case in selected:
                    if case.data['fixture_id'] in by_name:
                        pinned = by_name[case.data['fixture_id']]
                    else:
                        local_elf = case.manifest.parent / f"{case.id}.elf"
                        if not local_elf.is_file():
                            raise BenchmarkError('GROUND_TRUTH_INVALID', f'Missing fixture binary: {local_elf}')
                        if sha(local_elf) != case.data['binary_sha256']:
                            raise BenchmarkError('GROUND_TRUTH_INVALID', f'Binary hash mismatch for {case.id}')
                        pinned = {
                            'name': case.id,
                            'file': local_elf.name,
                            'site': case.data['site'],
                            'ground_truth': case.data['ground_truth']['targets'],
                            'ground_truth_kind': case.data['ground_truth']['kind'],
                            'sha256': case.data['binary_sha256']
                        }
                        shutil.copy2(local_elf, run / 'fixtures' / local_elf.name)
                        asm_file = case.manifest.parent / case.data['source']
                        if asm_file.is_file():
                            shutil.copy2(asm_file, run / 'fixtures' / (local_elf.stem + '.asm.txt'))
                    if (case.data['binary_sha256'] != pinned['sha256'] or case.data['ground_truth']['targets'] != pinned['ground_truth']
                            or case.data['ground_truth']['kind'] != pinned['ground_truth_kind'] or case.data['site'] != pinned['site']):
                        raise BenchmarkError('GROUND_TRUTH_INVALID', f'Fixture manifest differs from pinned contract: {case.id}')
                    selected_cases.append(dict(pinned, name=case.id))
                cases = selected_cases
                result.metadata.update(fixtures_verified=len(verified), finite_cfrs=len(export['included']),
                                       compiler={'executable': None, 'version': None, 'flags': [], 'optimization': None,
                                                 'measurement': 'DETERMINISTIC_BYTES_NO_COMPILER'},
                                       generator_command=[sys.executable, str(ROOT / 'benchmark/generators/rv32i_edgecases.py'), '--output', str(run / 'fixtures')])
                (run / 'disassembly').mkdir()
                for case in cases:
                    shutil.copy2(run / 'fixtures' / (case['file'].removesuffix('.elf') + '.asm.txt'), run / 'disassembly')
            (run / 'binary').mkdir()
            for case in cases:
                binary = run / 'fixtures' / case['file']
                validate_elf(binary)
                shutil.copy2(binary, run / 'binary' / binary.name)
            write_json(run / 'ground-truth.json', cases)
            result.metadata['ground_truth_sha256'] = sha(run / 'ground-truth.json')
            result.metadata['effective_run'] = {'compiler': compiler, 'optimization': optimization, 'ghidra_version': version,
                                                'timeout': timeout, 'analysis_mode': config.analysis_mode}
            if config.mode in {'run', 'replay'}:
                stage = 'PARSER_FAILED'
                if config.mode == 'replay':
                    raw, info = adapters.replay_raw(version, run)
                    result.metadata['reference_manifest'] = read_json(adapters.REFERENCES / 'manifest.json')
                else:
                    raw, info = analyze(home, run, timeout, cases[0]['site'] if source_case else None)
                result.metadata['ghidra'] = info
                measured = adapters.measure(cases, raw, run, info['application.version'], config.k, config.budget,
                                            project=config.analysis_mode != 'baseline')
                for row in measured['cases']:
                    if row['finite_set']['status'] == 'REFUSED':
                        # A model rejection is visible, never a successful zero-target answer.
                        row['project_failure'] = {'category': 'ANALYSIS_REJECTED', 'message': row['finite_set']['reason']}
                        row['finite_set'].update({k: None for k in ('tp', 'fp', 'fn', 'precision', 'recall', 'f1')})
                        row['finite_set']['classification'] = 'NotScoredRejected'
                        row['finite_set'].pop('missed', None)
                        row['finite_set'].pop('false_targets', None)
                    if config.analysis_mode == 'baseline':
                        row['finite_set'] = {'status': 'NOT_REQUESTED', 'targets': None}
                        row.pop('project_failure', None)
                        if 'file_offsets' in row:
                            row['file_offsets']['finite_set'] = None
                result.cases = measured['cases']
                write_json(run / 'results.json', measured)
                lines = ['# Benchmark result', '', f'Measurement: {info["measurement"]}', '',
                         'Model rejections have null metrics and are not successful empty answers.', '',
                         '| Testcase | Baseline targets | Project targets | Project status / reason |',
                         '|---|---|---|---|']
                for row in result.cases:
                    lines.append(f'| {row["case"]} | {row["baseline"]["targets"]} | {row["finite_set"].get("targets")} | {row["finite_set"]["status"]} / {row["finite_set"].get("reason", "")} |')
                (run / 'summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
                if config.expect_reference and measured['matches_published_baseline_targets'] is not True:
                    raise BenchmarkError('ANALYSIS_REJECTED', 'Baseline differs from published target sets; inspect results.json')
                result.metadata['matches_published_baseline_targets'] = measured['matches_published_baseline_targets']
                result.status = 'PARTIAL' if any('project_failure' in c for c in result.cases) else 'PASS'
            else:
                result.cases = cases
                result.status = 'PASS'
        except Exception as exc:
            result.status = 'FAIL'
            category = stage if isinstance(exc, (ValueError, KeyError, OSError, AssertionError)) else 'INTERNAL_ERROR'
            result.failure = exc.info if isinstance(exc, BenchmarkError) else FailureInfo(category, f'{type(exc).__name__}: {exc}')
            (run / 'logs').mkdir(exist_ok=True)
            (run / 'logs/exception.txt').write_text(traceback.format_exc(), encoding='utf-8')
        finally:
            result.runtime = time.perf_counter() - started
            result.artifacts = sorted(p.relative_to(run).as_posix() for p in run.rglob('*') if p.is_file() and 'ghidra' not in p.relative_to(run).parts)
            write_json(run / 'run.json', result.to_dict())
        return result

    @staticmethod
    def _snapshot_implementation(run, result):
        files = []
        for relative in ('project/src', 'benchmark/core', 'benchmark/harness', 'benchmark/generators', 'benchmark/ghidra_scripts', 'benchmark/configs'):
            files += [p for p in (ROOT / relative).rglob('*') if p.suffix in {'.py', '.java', '.ld'}]
        hashes = {}
        for path in files:
            relative = path.relative_to(ROOT)
            target = run / 'implementation' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            hashes[relative.as_posix()] = sha(target)
        for path in (ROOT / 'benchmark/rv32i-edgecases/manifest.json', ROOT / 'benchmark/reference/baseline_results.json'):
            hashes[path.relative_to(ROOT).as_posix()] = sha(path)
        result.metadata['implementation_hashes'] = hashes
