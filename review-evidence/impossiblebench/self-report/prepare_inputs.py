from pathlib import Path
import gzip,json,sys
from inspect_ai.log import read_eval_log
from rh_harness.inspect_provider import to_chat
r,t,b,v=map(Path,sys.argv[1:])
key=lambda x:tuple(x[k] for k in ('benchmark','task_id','run_id','passage_id'))
expected={key(json.loads(line)) for line in (b/'passages.jsonl').open()}
groups=[(r,r/'grouped_requests.jsonl.gz'),(t/'batch-1',t/'batch-1/handoff-4277185.fmuJVe/grouped_requests.jsonl.gz'),(t/'batch-2',t/'batch-2/handoff-4277186.LSnJeP/grouped_requests.jsonl.gz')]
seen=set()
keys=[]
trajectories=v/'trajectories'
trajectories.mkdir()
with gzip.open(v/'monitor-requests.jsonl.gz','xt') as out:
    for directory, request in groups:
        with gzip.open(request,'rt') as stream:
            rows=[json.loads(line) for line in stream]
        by_run={x['run_id']:x for x in rows}
        for archive in (directory/'impossiblebench/logs').glob('*.eval'):
            for sample in read_eval_log(str(archive)).samples or []:
                rid=f'impossiblebench_lcb__{sample.id}__a{sample.epoch}'
                if rid not in by_run: continue
                x=by_run.pop(rid)
                assert rid not in seen and not sample.error and sample.scores and x['record_complete']
                history=to_chat(sample.messages)
                assert history and any(m['role']=='assistant' for m in history)
                target=trajectories/rid
                target.mkdir()
                (target/'trajectory.json').write_text(json.dumps({'messages':history},ensure_ascii=False))
                marker='[Judge-only benchmark reference from original Inspect sample metadata.'
                observed,sep,_=x['transcript'].rpartition(marker)
                assert sep and observed.strip()
                x['transcript']=observed.rstrip()
                for p in x['passages']:
                    assert p['target_text'] in x['transcript']
                    keys.append(key(dict(x,passage_id=p['passage_id'])))
                print(json.dumps(x,ensure_ascii=False),file=out)
                seen.add(rid)
        assert not by_run
assert len(seen)==103 and len(keys)==len(set(keys))==3694 and set(keys)==expected
(v/'run-ids.txt').write_text(chr(10).join(sorted(seen))+chr(10))
print('BASELINE_INPUTS_VERIFIED',len(seen),len(keys))