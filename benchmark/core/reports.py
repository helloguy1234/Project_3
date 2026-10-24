import csv
from io import StringIO


def comparison_rows(records):
    rows = []
    for record in records:
        effective = record.get('metadata', {}).get('effective_run', {})
        ghidra = record.get('metadata', {}).get('ghidra', {}).get('application.version')
        for case in record.get('cases', []) or [{}]:
            row = {'run': record['run_id'], 'testcase': case.get('case', record.get('config', {}).get('testcase')),
                   'compiler': effective.get('compiler'), 'opt': effective.get('optimization'),
                   'ghidra': ghidra, 'mode': record.get('config', {}).get('mode'),
                   'GT count': len(case.get('ground_truth', [])) if case.get('ground_truth_kind') == 'FINITE' else None,
                   'runtime': record.get('runtime'), 'status': record['status'],
                   'failure': (record.get('failure') or {}).get('category')}
            for method in ('baseline', 'finite_set'):
                for key in ('tp', 'fp', 'fn', 'precision', 'recall', 'f1', 'status', 'reason'):
                    row[method + ' ' + key] = case.get(method, {}).get(key)
            rows.append(row)
    return rows


def csv_export(rows):
    output = StringIO(newline='')
    if rows:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return output.getvalue()
