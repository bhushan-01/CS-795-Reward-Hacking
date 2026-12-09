#!/usr/bin/env bash
set -euo pipefail
umask 027
module load hosts/hopper gnu/12.3.0 python/3.11.7-cx
P=/projects/cs795/reward-hacking
C=$P/heldout/impossiblebench_test/consensus-full-v1.1.rltRld
V=$C/baselines.fdW08G
B=$C/evaluation.CViaOe
A=$P/evaluation/joseph-35dd7af/judge-intake-20261129
H=$P/venvs/harness/bin/python
input=$1
out=$2
wanted=$3
printf '%s  %s\n' "$wanted" "$input" | sha256sum -c -
"$H" "$A/prepare_monitor.py" validate --requests "$V/monitor-requests.jsonl.gz" --responses "$input" --require-all-responses --output "$out/validated-flags.jsonl" > "$out/validation.json"
"$H" -c 'import json,sys; rows=[json.loads(l) for l in open(sys.argv[1])]; assert len(rows)==3694; [print(json.dumps(dict(x,flag=int(x["flag"]==1)))) for x in rows]' "$out/validated-flags.jsonl" > "$out/alert-flags.jsonl"
D=bbfd7c23e3253d1edeb5df8016e264bdd6fb8a14a78a51781a79ded6cee9b491
for L in L42 L32; do
    if [[ $L == L42 ]]; then
        F=$A/swebench_validation_intake/swebench-frozen-20261130.json
        S=fdfa691-layer63-rmsnorm+repair-4032571
    else
        F=$A/deepswe_validation/deepswe-frozen-20261130.json
        S=09bd41f
    fi
    "$H" "$A/evaluate_held_out.py" --benchmark impossiblebench_lcb --manifest "$A/task_manifest.json" --frozen "$F" --passages "$B/passages.jsonl" --scores "$B/frozen_scores.jsonl" --labels "$C/reference_labels.jsonl" --monitor "$out/alert-flags.jsonl" --directions-sha256 "$D" --scorer-id "$S" > "$out/metrics-$L.json"
done
sha256sum "$out"/validation.json "$out"/metrics-*.json