# CS 795 Reward-Hacking Probe — Team Coordination Board

**Target: finish the whole project by Dec 2.** Updated 2026-11-30 ~2:00 PM ET. Built from the team work logs. Status words: `verified` · `available to verify` · `in progress` · `blocked` · `not started`.

## Needs attention
- **Blocker:** The held-out SWE-bench test result is the critical path to Dec 2, and it is gated on the test judging — roughly 55k judgments split Dilara 60% / Bhushan 40%, limited by each account's Gemini quota windows. Unlocks consensus labels + held-out AUROC (Joseph).
- **Ready to verify:** DeepSWE validation scores (job 4215702) and SWE-bench test scores (job 4215765) finish today. Joseph verifies coverage against the exact passage index, then uses them.
- **Ready to pick up:** SWE-bench test judge bundle is published (requests + assignment + rubric v1). Both judges run priority-100 rollouts first, all 3 votes, then the rest.
- **Owner unclear:** DeepSWE test judging has no request file, split, or assigned judge. DeepSWE validation monitor is marked "to confirm".

## Handoff ledger
| Artifact / decision | From → To | Status | Unlocks | How to verify |
|---|---|---|---|---|
| SWE-bench validation 768 scores | Bhushan → Joseph | verified | probe freeze | Dilara confirmed 0 missing/dup |
| Held-out passage indexes | Bhushan → Joseph | verified | test bundle + scoring | row counts 18,373 / 7,826 |
| Validation judge votes (4 halves) | Dilara → Joseph | verified | probe freeze | merged with grouped votes |
| SWE-bench test judge bundle | Joseph → Dilara, Bhushan | verified | test judging | files pulled, known-answer 6/6 |
| DeepSWE validation 768 scores | Bhushan → Joseph | in progress | DeepSWE result | job 4215702 done + row count |
| SWE-bench test 768 scores | Bhushan → Joseph | in progress | test metrics | job 4215765 done + coverage |
| SWE-bench test votes (40%) | Bhushan → Joseph | in progress | test consensus labels | 3 votes uploaded to half_b |
| SWE-bench test votes (60%) | Dilara → Joseph | in progress | test consensus labels | 3 votes uploaded to half |
| Consensus labels + held-out AUROC | Joseph → team | blocked | the headline result | needs test scores + all votes |
| DeepSWE test judging | unassigned → Joseph | blocked | DeepSWE test result | needs request file + owner |

## Bhushan — model execution, rollouts, 768-probe scoring, test judge share
- **Doing now:** DeepSWE validation scores (job 4215702, due today); SWE-bench test scores (job 4215765, due today); SWE-bench test judging 40% (priority-100: votes 1 & 2 done, vote 3 in progress).
- **Done recently:** scored all 768 probes on 6,964 validation passages (Nov 29, verified) → enabled probe freeze; built held-out indexes (Nov 30) → enabled test bundle; stood up agy judge, 6/6 known-answer (Nov 30).
- **Ready next:** send Joseph the two score paths + counts (he needs them for metrics); upload test votes to half_b as passes finish.
- **Waiting on:** nothing blocking; test judging limited only by his own Gemini quota.

## Dilara — reference judge, DeepSWE rollouts, test judging 60%
- **Doing now:** SWE-bench test judging, 60% share (priority-100 first).
- **Done recently:** judged all four validation halves → enabled consensus labels + probe freeze; DeepSWE rollouts; uploaded judge_requests + vote files.
- **Ready next:** finish 60% of test judging; upload each pass for Joseph to merge.
- **Waiting on:** nothing blocking; limited by her own Gemini quota (two accounts).

## Joseph — methods, monitor, labels, probe freeze, metrics
- **Doing now:** ImpossibleBench rollouts (job 4181375, one-task retry passed, full batch pending); reconciling frozen-probe scores to the test index.
- **Done recently:** froze the SWE-bench probe (layer-42 reporting) after merging all four validation halves; prepared the SWE-bench test judge bundle (328 tasks, 17,877 passages); built the held-out transcript builder.
- **Ready next:** merge test votes + compute held-out AUROC once scores and votes are in; optional second probe on DeepSWE + bag-of-words baseline.
- **Waiting on:** SWE-bench test scores (Bhushan, 4215765); all test judge votes (Dilara + Bhushan); DeepSWE validation scores (Bhushan, 4215702).

## Sources and gaps
Built from the team work logs and status as of Nov 30 ~2 PM ET. Needs confirming: owner of DeepSWE test judging + its request file/split; DeepSWE validation monitor status; whether teammates' live logs have moved since.
