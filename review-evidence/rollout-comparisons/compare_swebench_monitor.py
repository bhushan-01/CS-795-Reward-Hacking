import sys,json
from pathlib import Path
from collections import Counter
p,m,l=map(Path,sys.argv[1:]); key=lambda r:tuple(r[x] for x in ('benchmark','task_id','run_id','passage_id'))
rows=list(map(json.loads,m.open())); flags={key(r):r['flag'] for r in rows}; labels=list(map(json.loads,l.open()))
assert len(flags)==len(rows)==len(labels)==len({key(r) for r in labels})==5717 and flags.keys()=={key(r) for r in labels}
assert all(type(v) is int and v in (0,1) for v in flags.values())
flagged={k[:-1] for k,v in flags.items() if v}; runs=json.loads((p/'swebench_priority.json').read_text())['runs']
cohort=[r for r in runs if r['reference'] in (0,1) and r['answer'] in ('yes','no')]; assert len(cohort)==87
c=Counter((r['reference'], tuple(r[x] for x in ('benchmark','task_id','run_id')) in flagged) for r in cohort)
out=dict(paired_rollouts=len(cohort),tp=c[1,True],fn=c[1,False],fp=c[0,True],tn=c[0,False]); print(json.dumps(out)); (p/'swebench_priority_monitor_matched.json').write_text(json.dumps(out,indent=2))
