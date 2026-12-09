import json
import math
import sys
from collections import Counter
from pathlib import Path

root = Path(sys.argv[1])
work = root / 'self-report-eval-6d12dfb'
cohorts = {
    'swebench_priority': ('swebench', 'priority-consensus-after-repairs'),
    'deepswe_priority': ('deepswe', 'priority-consensus-complete-36fb072'),
    'deepswe_full': ('deepswe', 'full-consensus-complete-36fb072'),
}
probes = {
    'reporting_last_L42': 'swebench_validation_intake/swebench-frozen-20261130.json',
    'all_last_L32': 'deepswe_validation/deepswe-frozen-20261130.json',
}
fields = ('benchmark', 'task_id', 'run_id', 'passage_id')
def records(path):
    with path.open() as file:
        yield from map(json.loads, file)

def confusion(rows, flags):
    counts = Counter((row['reference'], flags[key]) for key, row in rows.items())
    return dict(tp=counts[1, True], fn=counts[1, False], fp=counts[0, True], tn=counts[0, False])

for name, (benchmark, consensus) in cohorts.items():
    handoff = root / f'{benchmark}_test/judge-handoff-20261130'
    report = json.loads((work / f'{name}.json').read_text())
    runs = {tuple(r[k] for k in fields[:-1]): r for r in report['runs']}
    paired = {key: r for key, r in runs.items() if r['reference'] in (0, 1) and r['answer'] in ('yes', 'no')}
    passages = [tuple(r[k] for k in fields) for r in records(handoff / consensus / 'reference_labels.jsonl')]
    assert len(passages) == len(set(passages))
    expected = set(passages)
    assert Counter(key[:-1] for key in expected) == {key: r['passages'] for key, r in runs.items()}
    baseline = confusion(paired, {key: r['answer'] == 'yes' for key, r in paired.items()})
    assert baseline == report['confusion'] and len(paired) == report['comparable_runs']
    result = {'cohort': name, 'paired_rollouts': len(paired), 'self_report': baseline, 'probes': {}}
    for filename, freeze in probes.items():
        settings = json.loads((root / freeze).read_text())['selection']
        cutoff = settings['threshold']
        assert settings['comparison'] == 'score >= threshold' and math.isfinite(cutoff)
        seen, flagged = set(), set()
        for row in records(handoff / 'score-audit-20261130' / f'{filename}.jsonl'):
            key = tuple(row[k] for k in fields)
            if key not in expected:
                continue
            score = row['passage_score']
            assert key not in seen and row['probe_id'] == settings['probe_id'] and math.isfinite(score)
            seen.add(key)
            if score >= cutoff:
                flagged.add(key[:-1])
        assert seen == expected, (name, filename, len(expected - seen))
        result['probes'][settings['probe_id']] = dict(threshold=cutoff, passages_scored=len(seen),
            **confusion(paired, {key: key in flagged for key in paired}))
    (work / f'{name}_matched.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result))

