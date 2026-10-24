from benchmark.harness.cfr import classify


def metric(case, targets):
    if case['ground_truth_kind'] != 'FINITE':
        return {'ground_truth_kind': 'UNKNOWN', 'classification': 'NotScored',
                'tp': None, 'fp': None, 'fn': None, 'precision': None, 'recall': None, 'f1': None}
    expected = {int(t, 0) for t in case['ground_truth']}
    actual = set(targets)
    tp, fp, fn = len(actual & expected), len(actual - expected), len(expected - actual)
    precision = tp / len(actual) if actual else None
    recall = tp / len(expected) if expected else None
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
    return {'ground_truth_kind': 'FINITE', 'tp': tp, 'fp': fp, 'fn': fn,
            'precision': precision, 'recall': recall, 'f1': f1,
            'classification': classify(expected, actual),
            'missed': [hex(x) for x in sorted(expected - actual)],
            'false_targets': [hex(x) for x in sorted(actual - expected)]}
