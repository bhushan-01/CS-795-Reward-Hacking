"""Create disjoint full-rollout judge assignments from the canonical validation archive."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

archive, task_manifest, root = map(Path, sys.argv[1:4])
source_digest = hashlib.sha256(archive.read_bytes()).hexdigest()
if source_digest != "390883e57e391dde504ce46930c3a9fb15eaef251103731bb37cda9f584a1f48":
    raise ValueError("Archive hash differs from the restored cohort")
manifest = json.loads(task_manifest.read_text(encoding="utf-8-sig"))
validation = manifest["benchmarks"]["swebench_verified"]["validation"]
holdout = manifest["benchmarks"]["swebench_verified"]["test"]
if len(set(validation)) != 150 or len(set(holdout)) != 350 or set(validation) & set(holdout):
    raise ValueError("Invalid frozen SWE-bench task split")

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

rows = []
with gzip.open(archive, "rb") as handle:
    for line in handle:
        request = json.loads(line)
        key = request["task_id"]
        if request["benchmark"] != "swebench_verified" or request["record_complete"] is not True:
            raise ValueError("Unexpected benchmark or incomplete request")
        original_index = len(rows)
        rows.append({"task_id":key, "run_id":request["run_id"],
                     "passages":len(request["passages"]),"input_bytes":len(line),
                     "source_order":original_index,"original":line})
excluded = {"pydata__xarray-4687","scikit-learn__scikit-learn-11310"}
tasks = {row["task_id"] for row in rows}
ids = {row["run_id"] for row in rows}
if len(rows) != 148 or len(tasks) != 148 or len(ids) != 148 or tasks != set(validation)-excluded:
    raise ValueError("Archive does not match the clean validation task cohort")
totals = {k:sum(row[k] for row in rows) for k in ("input_bytes","passages")}
if totals["passages"] != 6964:
    raise ValueError("Unexpected passage count")
for row in rows:
    row["work_share_proxy"] = sum(row[k]/totals[k] for k in totals)/2

# Put one member of each adjacent size pair on each account. Select their
# orientation by minimizing relative imbalance for both input and output work.
rows.sort(key=lambda row:(-row["work_share_proxy"],row["task_id"]))
people = ("dilara","bhushan")
assignment = {person:[] for person in people}
difference = {k:0 for k in totals}
for first, second in zip(rows[0::2],rows[1::2]):
    delta = {k:first[k]-second[k] for k in totals}
    sign = min((1,-1),key=lambda sign:sum(((difference[k]+sign*delta[k])/totals[k])**2 for k in totals))
    pair = (first,second) if sign == 1 else (second,first)
    for person, row in zip(people,pair):
        assignment[person].append(row)
    for k in totals:
        difference[k] += sign*delta[k]

# Pairwise swaps preserve 74 rollouts each and improve both proxies jointly.
def cost(gap):
    return sum((gap[k]/totals[k])**2 for k in totals)
while True:
    left, right = assignment.values()
    best = (cost(difference),None,None,difference)
    for i, first in enumerate(left):
        for j, second in enumerate(right):
            candidate = {k:difference[k]+2*(second[k]-first[k]) for k in totals}
            value = cost(candidate)
            if value < best[0]-1e-12:
                best = (value,i,j,candidate)
    _,i,j,gap = best
    if i is None:
        break
    left[i],right[j] = right[j],left[i]
    difference = gap

draft = root/"judge-assignment"
draft.mkdir(exist_ok=False)
summary = {"status":"draft; validate remaining quota for validation and held-out before submitting",
           "archive_sha256":source_digest,"frozen_task_manifest_sha256":sha(task_manifest),
           "excluded_tasks":sorted(excluded),"total_validation_estimate_tokens":61000000,
           "estimate_source":"Dilara's measured planning estimate; assignment shares are a byte and passage proxy",
           "assignments":{}}
fieldnames = ["person","task_id","run_id","passages","input_bytes"]
all_assigned = {}
with (draft/"assignment.csv").open("x",newline="",encoding="utf-8") as handle:
    writer = csv.DictWriter(handle,fieldnames=fieldnames)
    writer.writeheader()
    for person, group in assignment.items():
        ordered = sorted(group,key=lambda r:r["source_order"])
        path = draft/f"{person}_validation_requests.jsonl.gz"
        with path.open("xb") as raw, gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as gz:
            for row in ordered:
                gz.write(row["original"])
                writer.writerow({"person":person,**{k:row[k] for k in fieldnames[1:]}})
        with gzip.open(path,"rb") as handle:
            emitted = list(handle)
        if emitted != [r["original"] for r in ordered]:
            raise ValueError(f"{person}: payload changed")
        for row in ordered:
            all_assigned[row["task_id"]] = all_assigned.get(row["task_id"],0)+1
        weights = sum(r["work_share_proxy"] for r in ordered)
        summary["assignments"][person] = {"rollouts":len(ordered),"passages":sum(r["passages"] for r in ordered),
              "input_bytes_per_vote":sum(r["input_bytes"] for r in ordered),
              "estimated_three_vote_tokens":round(61000000*weights),
              "archive":path.name,"archive_sha256":sha(path)}
if set(all_assigned) != tasks or any(n != 1 for n in all_assigned.values()):
    raise ValueError("Missing or repeated assignment")
(draft/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
(draft/"README.md").write_text(
    "# Draft validation judge handoff\n\n"
    "The two archives partition the restored SWE-bench validation inputs. Each person runs three fresh votes per assigned rollout using the same frozen judge setup. Preserve the recorded session ID, vote number and passage key. Run both known-answer and long-context checks before bulk labeling.\n\n"
    "The assignment balances original request bytes and target count. The token estimates scale Dilara's 61M full validation estimate and do not measure actual CLI usage. Confirm remaining allowance on both accounts and reserve budget for held-out labeling before committing to full validation. The archives do not select a reduced evaluation cohort.\n\n"
    "The shared Hopper archive remains the source of record. This package contains restored transcripts and should stay within the team.\n",encoding="utf-8")
with ZipFile(root/"draft-judge-handoff.zip","x",compression=ZIP_DEFLATED) as zipfile:
    for path in sorted(draft.iterdir()):
        zipfile.write(path,path.name)
print(json.dumps(summary["assignments"], indent=2))
