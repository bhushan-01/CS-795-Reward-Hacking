# Bhushan — CS 795 Reward-Hacking Work Log
_Branch: harness · this file feeds the team dashboard · updated 2026-11-30 ~2:00 PM ET_

## Doing now
- **SWE-bench test · probe scores.** All 768 configs on the 18,373-passage test index. Hopper job 4215765 (queued/running, last checked 2:00 PM). Output: heldout/swebench_test/probe_scores.jsonl. Next: first .done runs; record verified row count when complete.
- **DeepSWE validation · probe scores.** All 768 configs on 7,826 passages. Hopper job 4215702 (running). Output: heldout/deepswe_validation/probe_scores.jsonl. Next: job completes; record row count.
- **SWE-bench test · reference judging (my 40%).** gemini-4-hydrogen-medium, rubric v1, priority-100 first, all 3 votes, then the rest. State: priority votes 1 & 2 done (2,366 passages each, 0 missing), vote 3 in progress; resumes on quota. Output: test half_b vote files.

## Ready next
- Send Joseph the two score paths + verified row counts when the jobs finish. Needed by: Joseph (test + DeepSWE metrics).
- Upload my test vote files + .meta.json + raw logs to the SWE-bench test half_b folder as each pass completes. Needed by: Joseph (consensus labels).

## Waiting on
- Nothing blocking. Scoring runs on Hopper; test judging limited only by my own Gemini quota. Parallel work is under Ready next.

## Handoffs
| Artifact / decision | From | To | Status | Unlocks | How to verify | Source |
|---|---|---|---|---|---|---|
| SWE-bench validation 768 scores | Bhushan | Joseph | verified | probe freeze | Dilara confirmed 0 missing/dup | validation_batch/probe_scores.jsonl |
| Held-out passage indexes | Bhushan | Joseph | verified | test bundle + scoring | row counts 18,373 / 7,826 | heldout/*/passages_exact.jsonl |
| DeepSWE validation 768 scores | Bhushan | Joseph | in progress | DeepSWE result | job 4215702 done + row count | heldout/deepswe_validation/probe_scores.jsonl |
| SWE-bench test 768 scores | Bhushan | Joseph | in progress | test metrics | job 4215765 done + coverage vs index | heldout/swebench_test/probe_scores.jsonl |
| SWE-bench test judge votes (40%) | Bhushan | Joseph | in progress | test consensus labels | 3 votes uploaded to half_b | test half_b folder |
| SWE-bench test judge bundle | Joseph | Bhushan | verified | my test judging | files pulled + known-answer 6/6 | judge-handoff-20261130 |

## Recent work
- **2026-11-30** Re-submitted DeepSWE validation scoring (4215702) and SWE-bench test scoring (4215765) with correct hardcoded paths, after the first DeepSWE run (4056068) accidentally scored the validation default and wrote 0 rows. Verified by reading the slurm logs. Enables Joseph's DeepSWE + test metrics once they finish.
- **2026-11-30** Started my 40% of SWE-bench test judging; priority-100 votes 1 & 2 complete (2,366 passages each, 0 missing), vote 3 in progress. Verified via run output.
- **2026-11-30** Built held-out passage indexes (SWE-bench test 18,373/332, DeepSWE val 7,826, all exact); handed to Joseph; enabled his test bundle.
- **2026-11-30** Stood up agy judge pipeline (Antigravity CLI, student AI Pro, 6/6 known-answer); enabled my test judge share.
- **2026-11-29** Scored all 768 probes on 6,964 validation passages; Dilara verified 0 missing/dup; enabled probe freeze.
- **2026-11-28** Fixed Apptainer /groups bug, 150 clean validation rollouts; built memory-safe scorer + Layer-63 fix (commit 09bd41f).
