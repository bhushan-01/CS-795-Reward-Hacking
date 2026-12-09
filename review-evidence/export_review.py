from pathlib import Path
from shutil import copyfile
from hashlib import file_digest
import csv, gzip, json, sys

p = Path('/projects/cs795/reward-hacking')
a = p/'evaluation/joseph-35dd7af/judge-intake-20261129'
s = a/'swebench_test/judge-handoff-20261130'
d = a/'deepswe_test/judge-handoff-20261130'
b = p/'heldout/impossiblebench_test/consensus-full-v1.1.rltRld'
i = b/'evaluation.CViaOe'
m = b/'baselines.fdW08G/monitor-evaluation.ioegIV'
v1, v2 = a/'swebench_validation_intake', a/'deepswe_validation'
s1, d1 = (x/'full-consensus-complete-36fb072' for x in (s,d))
sp, dp = s/'priority-consensus-after-repairs', d/'priority-monitor-luna-low'
out = Path(sys.argv[1])
manifest = {}

def digest(path):
    with path.open('rb') as handle:
        return file_digest(handle, 'sha256').hexdigest()

def keep(src, dest):
    path = out/dest
    path.parent.mkdir(parents=True, exist_ok=True)
    copyfile(src, path)
    manifest[str(dest)] = {'source': str(src.relative_to(p)), 'sha256': digest(path), 'bytes': path.stat().st_size}

def keep_many(src, dest, names):
    for name in names.split():
        keep(src/name, Path(dest)/name)

probe_metrics = 'metrics-reporting-L42.json metrics-all-L32.json'
ib_metrics = 'metrics-L42.json metrics-L32.json'
keep_many(s1, 'swebench/full', probe_metrics)
keep_many(d1, 'deepswe/full', probe_metrics)
keep_many(i, 'impossiblebench/full', ib_metrics+' coverage-audit.json')
keep_many(sp, 'swebench/priority', probe_metrics)
keep_many(dp, 'deepswe/priority', 'metrics-reporting_last_L42.json metrics-all_last_L32.json')
keep_many(m, 'impossiblebench/monitor', ib_metrics+' validation.json evaluate-monitor.sh')
keep_many(v1, 'validation/swebench', 'swebench-frozen-20261130.json swebench-validation-20261130.json coverage-complete-20261130.json')
keep_many(v2, 'validation/deepswe', 'deepswe-frozen-20261130.json deepswe-validation-20261130.json deepswe-ranking-20261130.json coverage-complete-20261130.json judge-assignment-deepswe-validation.csv')
keep_many(s, 'swebench', 'judge-assignment-swebench-test.csv judging-exclusions-20261130.json exclusions.json full-intake-complete-36fb072.json')
keep_many(d, 'deepswe', 'judge-assignment-deepswe-test.csv full-intake-complete-36fb072.json')
keep(s/'score-audit-20261130/coverage.json', 'swebench/score-coverage.json')
keep(d/'score-audit-20261130/coverage.json', 'deepswe/score-coverage.json')
keep_many(a/'self-report-eval-6d12dfb', 'rollout-comparisons', 'swebench_priority.json deepswe_priority.json deepswe_full.json swebench_priority_matched.json deepswe_priority_matched.json deepswe_full_matched.json swebench_priority_monitor_matched.json deepswe_priority_monitor_matched.json compare_rollouts.py compare_swebench_monitor.py compare_deepswe_monitor.py')
keep_many(b/'baselines.fdW08G', 'impossiblebench/self-report', 'self-report-matched-metrics.json evaluate_self_report_matched.py self_report_impossiblebench.slurm self_report_inspect.py prepare_inputs.py')
keep_many(p/'evaluation/joseph-35dd7af/results', 'fit', 'probe_directions.npz template_probe_metrics.csv synthetic_bow_metrics.csv synthetic_template_folds.csv')
assert manifest['fit/probe_directions.npz']['sha256'] == 'bbfd7c23e3253d1edeb5df8016e264bdd6fb8a14a78a51781a79ded6cee9b491'

keys = 'benchmark task_id run_id passage_id'.split()
probes = ('reporting:last:L42', 'all:last:L32')

def as_key(row):
    return tuple(row[field] for field in keys)

def index(path, id_field=None):
    rows = {}
    with path.open() as handle:
        for line in handle:
            row = json.loads(line)
            key = as_key(row)+(row[id_field],) if id_field else as_key(row)
            if key in rows:
                raise ValueError(f'Duplicate key in {path}: {key}')
            rows[key] = row
    return rows

def export(name, labels_path, score_paths, flags_path, n, n_flags):
    labels = index(labels_path)
    scores = {}
    for path in score_paths:
        for key, row in index(path, 'probe_id').items():
            if key in scores:
                raise ValueError(f'Duplicate score across files: {key}')
            scores[key] = row['passage_score']
    flags = index(flags_path)
    assert len(labels) == n and len(flags) == n_flags and flags.keys() <= labels.keys()
    assert all((*key, probe) in scores for key in labels for probe in probes)
    path = out/name/'passage-evidence.csv.gz'
    with gzip.open(path, 'wt', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(keys+['label','label_status','family','stage','score_L42','score_L32','monitor_covered','monitor_flag'])
        for key, label in sorted(labels.items()):
            writer.writerow([*key, label['label'], label['status'], label['family'], label['stage'], *(scores[*key, probe] for probe in probes), int(key in flags), flags.get(key, {}).get('flag')])
    manifest[str(path.relative_to(out))] = {'sha256': digest(path), 'bytes': path.stat().st_size, 'rows': n, 'source_inputs': [{ 'source': str(x.relative_to(p)), 'sha256': digest(x)} for x in (labels_path, *score_paths, flags_path)]}
    print(name, n, len(flags), flush=True)
score_names = ['all_last_L32.jsonl', 'reporting_last_L42.jsonl']
export('swebench', s1/'reference_labels.jsonl', [s/'score-audit-20261130'/x for x in score_names], s/'priority-monitor-luna-low/monitor_flags.jsonl', 17690, 5717)
export('deepswe', d1/'reference_labels.jsonl', [d/'score-audit-20261130'/x for x in score_names], dp/'monitor_flags.jsonl', 8883, 5112)
export('impossiblebench', b/'reference_labels.jsonl', [i/'frozen_scores.jsonl'], m/'validated-flags.jsonl', 3694, 3694)
(out/'source-manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True)+chr(10))
