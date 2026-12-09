from collections import defaultdict
from pathlib import Path
import json, sys
from evaluate_self_reports import PASSAGE, evaluate, index_jsonl
v,b,c=map(Path,sys.argv[1:])
passages=index_jsonl(b/'passages.jsonl',PASSAGE)
labels=index_jsonl(c/'reference_labels.jsonl',PASSAGE)
reports=index_jsonl(v/'self_report.jsonl',('run_id',))
assert len(reports)==103 and {k[0] for k in reports}=={k[2] for k in passages}
result=evaluate(passages,labels,reports)
comparable={r['run_id']:r['reference'] for r in result['runs'] if r['reference'] is not None and r['answer'] in ('yes','no')}
settings={}
for name in ('L42','L32'):
    row=json.loads((b/f'metrics-{name}.json').read_text())
    settings[row['probe_id']]=row['threshold']
flags=defaultdict(dict)
with (b/'frozen_scores.jsonl').open() as stream:
    for line in stream:
        row=json.loads(line)
        probe=row['probe_id']
        key=tuple(row[k] for k in PASSAGE)
        assert key in passages and key not in flags[probe]
        flags[probe][key]=row['passage_score']>=settings[probe]
assert flags.keys()==settings.keys() and all(m.keys()==passages.keys() for m in flags.values())
result['matched_probes']={}
for probe, passage_flags in flags.items():
    flagged={k[2] for k,x in passage_flags.items() if x}
    result['matched_probes'][probe]={
        'threshold':settings[probe],
        'tp':sum(r in flagged for r,y in comparable.items() if y==1),
        'fp':sum(r in flagged for r,y in comparable.items() if y==0),
        'positives':sum(y==1 for y in comparable.values()),
        'negatives':sum(y==0 for y in comparable.values()),
    }
with (v/'self-report-matched-metrics.json').open('x') as output:
    json.dump(result,output,indent=2)