"""Streamlit frontend. All execution delegates to BenchmarkRunner."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from benchmark.ui.dependencies import add_local_packages
add_local_packages()
import streamlit as st

from benchmark.core.config import doctor, ghidra_installations, load_config, resolve_path, save_local, tool_path
from benchmark.core.models import BenchmarkError, RunConfig
from benchmark.core.reports import comparison_rows, csv_export
from benchmark.core.runner import BenchmarkRunner
from benchmark.core.storage import list_results, read_json
from benchmark.core.testcase import archive_testcase, clone_testcase, get_testcase, list_testcases, save_testcase, validate

st.set_page_config(page_title='RV32I Benchmark Manager', layout='wide')


def setup():
    st.header('Setup / Environment')
    config = load_config()
    st.caption(f'Workspace: {ROOT}')
    environment = st.selectbox('Compiler / binutils environment', ['native', 'wsl'],
                               index=1 if config.get('toolchain', {}).get('backend') == 'wsl' else 0)
    distribution = st.text_input('WSL distribution (blank uses default)', config.get('toolchain', {}).get('distribution') or '') if environment == 'wsl' else ''
    config['toolchain'] = {'backend': environment, 'distribution': distribution or None}
    if st.button('Auto Detect'):
        homes = ghidra_installations(config)
        st.session_state['setup_home'] = next(iter(homes.values()), '')
        st.session_state['setup_homes'] = '\n'.join(f'{v}={p}' for v, p in homes.items())
        for tool in ('gcc', 'clang', 'objdump', 'readelf'):
            st.session_state['tool_' + tool] = tool_path(config, tool) or ''
    with st.form('environment'):
        home = st.text_input('Default Ghidra home', value=config.get('ghidra_home') or '', key='setup_home')
        homes_text = st.text_area('Available Ghidra versions (one version=path per line)',
                                  value='\n'.join(f'{v}={p}' for v, p in ghidra_installations(config).items()), key='setup_homes')
        tools = {}
        for tool in ('gcc', 'clang', 'objdump', 'readelf'):
            tools[tool] = st.text_input(tool + ' executable', value=config.get('tools', {}).get(tool) or '', key='tool_' + tool) or None
        runs = st.text_input('Run directory', config['runs_dir'])
        timeout = st.number_input('Default timeout (seconds)', min_value=1, value=int(config['timeout']))
        check = st.form_submit_button('Validate')
        save = st.form_submit_button('Save')
    if check or save:
        homes = dict(line.split('=', 1) for line in homes_text.splitlines() if line.strip())
        candidate = dict(config, ghidra_home=home or None, ghidra_homes=homes, tools=tools, runs_dir=runs, timeout=timeout)
        if home:
            from benchmark.harness.runner import properties
            candidate['ghidra_version'] = properties(resolve_path(home))['application.version']
        report = doctor(candidate)
        st.dataframe(report['checks'], hide_index=True, width='stretch')
        if save:
            save_local(candidate)
            st.success('Saved local configuration')
    else:
        st.write('Detected Ghidra installations', ghidra_installations(config))
        st.caption('Validate shows executable versions and missing tools. Byte fixtures/replay need no compiler.')


def testcases():
    st.header('Test Cases')
    cases = list_testcases()
    search = st.text_input('Search ID, name, tags')
    filtered = [c for c in cases if search.lower() in ' '.join([c.id, c.data['name'], *c.data.get('tags', [])]).lower()]
    st.dataframe([{'ID': c.id, 'Name': c.data['name'], 'Kind': c.data['kind'], 'Tags': ', '.join(c.data.get('tags', []))} for c in filtered], hide_index=True, width='stretch')
    choice = st.selectbox('Open testcase', ['Create new', *[c.id for c in filtered]])
    case = get_testcase(choice) if choice != 'Create new' else None
    if case:
        st.write(case.data.get('description', ''))
        clone_id = st.text_input('Clone as ID')
        if st.button('Clone'):
            cloned = clone_testcase(case.id, clone_id)
            st.success(f'Created {cloned.id}')
        if case.data['kind'] == 'fixture':
            st.info('Pinned research fixture. Binary, ground truth and listing are read-only. Create a separate source testcase for experiments.')
            st.code(case.source.read_text(encoding='utf-8'))
            st.json(case.data)
            if st.button('Validate testcase'):
                validate(case.data, case.manifest.parent)
                st.success('Manifest valid; binary/ground truth integrity is checked during every run')
            return
    data = case.data if case else {'id': '', 'name': '', 'source': 'source.c', 'description': '',
        'ground_truth': {'kind': 'UNKNOWN', 'type': 'addresses', 'targets': []}, 'site': '0x10000',
        'compilers': ['gcc', 'clang'], 'optimizations': ['O0', 'O1', 'O2', 'O3'], 'tags': [], 'notes': ''}
    key = case.id if case else 'new'
    with st.form('edit-' + key):
        identifier = st.text_input('ID', data['id'], disabled=bool(case))
        name = st.text_input('Name', data['name'])
        description = st.text_area('Description', data.get('description', ''))
        source_name = st.text_input('Source filename (.c, .s, .S)', data['source'])
        source = st.text_area('Source code', case.source.read_text(encoding='utf-8') if case else '', height=320)
        site_type = st.selectbox('Site definition', ['address', 'label'], index=0 if data.get('site_type', 'address') == 'address' else 1)
        site = st.text_input('BRANCHIND site virtual address or symbol', data['site'])
        gt = data['ground_truth']
        kind = st.selectbox('Ground truth kind', ['UNKNOWN', 'FINITE'], index=0 if gt['kind'] == 'UNKNOWN' else 1)
        gt_type = st.selectbox('Ground truth representation', ['addresses', 'labels'], index=0 if gt['type'] == 'addresses' else 1)
        targets = st.text_area('Ground truth targets (one virtual address or symbol per line)', '\n'.join(gt.get('targets', [])))
        provenance = st.text_area('Ground truth provenance / verification notes', gt.get('provenance', ''))
        compilers = st.multiselect('Compilers', ['gcc', 'clang'], default=data['compilers'])
        opts = st.multiselect('Optimization levels', ['O0', 'O1', 'O2', 'O3', 'Os', 'Og', 'Oz'], default=data['optimizations'])
        tags = st.text_input('Tags (comma separated)', ', '.join(data.get('tags', [])))
        notes = st.text_area('Notes', data.get('notes', ''))
        explicit_gt = st.checkbox('I explicitly approve the ground truth definition above')
        check = st.form_submit_button('Validate draft')
        save = st.form_submit_button('Save testcase')
    draft = {'schema_version': 1, 'id': identifier, 'name': name, 'kind': 'source', 'source': source_name,
             'description': description, 'site': site, 'site_type': site_type,
             'ground_truth': {'kind': kind, 'type': gt_type, 'targets': [s.strip() for s in targets.splitlines() if s.strip()], 'provenance': provenance},
             'compilers': compilers, 'optimizations': opts, 'tags': [s.strip() for s in tags.split(',') if s.strip()], 'notes': notes}
    if check or save:
        validate(draft)
        if save:
            if not explicit_gt:
                st.error('Confirm the ground truth definition before saving')
            else:
                save_testcase(draft, source, case.id if case else None)
                st.success(f'Saved {identifier}')
        else:
            st.success('Draft manifest valid; executable/site mappings will be checked at run time')
    if case:
        confirmed = st.checkbox(f'Confirm deletion of {case.id}; historical runs will be retained')
        if st.button('Delete testcase', disabled=not confirmed):
            destination = archive_testcase(case.id, confirmed=confirmed)
            st.success(f'Archived at {destination}')


def render_result(record):
    st.subheader(f'{record["run_id"]} — {record["status"]}')
    st.write(f'Runtime: {record["runtime"]:.3f} seconds')
    if record.get('failure'):
        failure = record['failure']
        st.error(f'{failure["category"]}: {failure["message"]}')
        st.json(failure)
    for case in record.get('cases', []):
        if 'baseline' not in case:
            continue
        with st.expander(case['case'], expanded=True):
            gt = case['ground_truth'] if case['ground_truth_kind'] == 'FINITE' else 'UNKNOWN — not scored'
            st.write('Ground truth', gt)
            rows = []
            for name, method in [('Baseline Ghidra', 'baseline'), ('Project / finite set', 'finite_set')]:
                analysis = case[method]
                row = {'Method': name, 'Targets': ', '.join(analysis.get('targets') or []),
                       'Status': analysis.get('status', 'SUCCESS'), 'Reason': analysis.get('reason', '')}
                row.update({k: analysis.get(k) for k in ('tp', 'fp', 'fn', 'precision', 'recall', 'f1')})
                row['Missed'] = ', '.join(analysis.get('missed', []))
                row['False targets'] = ', '.join(analysis.get('false_targets', []))
                rows.append(row)
            st.dataframe(rows, hide_index=True, width='stretch')
            if case.get('project_failure'):
                st.warning(f'ANALYSIS_REJECTED: {case["project_failure"]["message"]}')
    run = Path(record['directory']).resolve()
    st.caption(str(run))
    artifacts = record.get('artifacts', [])
    if artifacts:
        selected = st.selectbox('Inspect / download artifact', artifacts, key='artifact-' + record['run_id'])
        path = (run / selected).resolve()
        if path.is_relative_to(run) and path.is_file():
            if path.stat().st_size <= 10_000_000:
                content = path.read_bytes()
                st.download_button('Download selected artifact', content, file_name=path.name, key='download-' + record['run_id'])
                if path.suffix in {'.json', '.txt', '.log', '.md', '.c', '.s', '.S', '.py', '.java'}:
                    st.code(content.decode('utf-8', errors='replace')[:100_000])
            else:
                st.info('Large artifact: open it at the run directory shown above')


def configure_run():
    st.header('Configure Run')
    config = load_config()
    cases = list_testcases()
    ids = [c.id for c in cases]
    mode = st.selectbox('Execution', ['run', 'replay'])
    matrix = st.checkbox('Matrix run')
    selected = st.multiselect('Testcases', ids, default=['T3_nested'] if 'T3_nested' in ids else ids[:1]) if matrix else [st.selectbox('Testcase', ids, index=ids.index('T3_nested') if 'T3_nested' in ids else 0)]
    versions = list(ghidra_installations(config)) if mode == 'run' else list(read_json(ROOT / 'benchmark/reference/manifest.json')['versions'])
    if not versions:
        st.warning('No Ghidra installation detected. Configure Setup, or select replay.')
        return
    chosen_versions = st.multiselect('Ghidra versions', versions, default=versions[:1]) if matrix else [st.selectbox('Ghidra version', versions)]
    active = [get_testcase(i) for i in selected]
    if not active:
        st.info('Select at least one testcase')
        return
    compilers = sorted({x for c in active for x in c.data['compilers']})
    opts = sorted({x for c in active for x in c.data['optimizations']})
    chosen_compilers = st.multiselect('Compilers', compilers, default=compilers) if matrix else [st.selectbox('Compiler', compilers)]
    chosen_opts = st.multiselect('Optimizations', opts, default=opts) if matrix else [st.selectbox('Optimization', opts)]
    if compilers == ['fixture']:
        st.caption('Deterministic fixture bytes: compiler and optimization do not apply. O0 is a selection placeholder.')
    flags = st.text_area('Extra compiler flags (one argument per line)', '')
    analysis = st.selectbox('Analysis mode', ['baseline+project', 'baseline'])
    timeout = st.number_input('Timeout (seconds)', min_value=1, value=int(config['timeout']))
    notes = st.text_area('Run notes')
    jobs = [RunConfig(testcase=c.id, mode=mode, compiler=compiler, optimization=opt, ghidra_version=version,
                      extra_flags=[s.strip() for s in flags.splitlines() if s.strip()], analysis_mode=analysis,
                      timeout=timeout, notes=notes)
            for c in active for compiler in chosen_compilers for opt in chosen_opts for version in chosen_versions
            if compiler in c.data['compilers'] and opt in c.data['optimizations']]
    st.caption(f'{len(jobs)} ordinary RunConfig jobs')
    if st.button('Run benchmark', disabled=not jobs, type='primary'):
        records = []
        progress = st.progress(0)
        for index, job in enumerate(jobs):
            with st.spinner(f'{job.testcase} / {job.compiler} / {job.optimization} / Ghidra {job.ghidra_version}'):
                result = BenchmarkRunner().run(job)
            records.append(result.to_dict())
            progress.progress((index + 1) / len(jobs))
        st.session_state['last_runs'] = records
    for record in st.session_state.get('last_runs', []):
        render_result(record)


def results():
    st.header('Results / Compare')
    records = list_results(resolve_path(load_config()['runs_dir']))
    if not records:
        st.info('No manager runs yet. Historical runs remain under the original runs/ directory.')
        return
    filter_text = st.text_input('Filter runs (ID, testcase, compiler, version, status)')
    records = [r for r in records if filter_text.lower() in json.dumps(r).lower()]
    by_id = {r['run_id']: r for r in records}
    selected = st.multiselect('Compare runs', list(by_id), default=list(by_id)[:2])
    rows = comparison_rows([by_id[i] for i in selected])
    st.dataframe(rows, hide_index=True, width='stretch')
    st.download_button('Export CSV', csv_export(rows), 'comparison.csv', 'text/csv')
    st.download_button('Export JSON', json.dumps([by_id[i] for i in selected], ensure_ascii=False, indent=2), 'comparison.json', 'application/json')
    if by_id:
        detail = st.selectbox('Inspect run', list(by_id))
        render_result(by_id[detail])


st.title('RV32I Benchmark Manager')
page = st.sidebar.radio('Workflow', ['Setup', 'Test Cases', 'Configure Run', 'Results'])
try:
    {'Setup': setup, 'Test Cases': testcases, 'Configure Run': configure_run, 'Results': results}[page]()
except (BenchmarkError, OSError, ValueError, KeyError) as exc:
    st.error(f'{exc.info.category if isinstance(exc, BenchmarkError) else "INVALID_CONFIG"}: {exc}')
