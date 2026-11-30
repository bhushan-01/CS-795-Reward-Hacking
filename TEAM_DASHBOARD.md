# CS 795 Reward-Hacking Probe — Team Coordination Board

**Target: finish the whole project by Dec 2.** Updated 2026-11-30 ~2:15 PM ET. Built from the team work logs. Status words: `verified` · `available to verify` · `in progress` · `blocked` · `not started`.

## Needs attention
- **Blocker:** The held-out SWE-bench test result is the critical path to Dec 2, gated on the test judging — ~55k judgments split Dilara 60% / Bhushan 40%, limited by each account's Gemini quota windows. Unlocks consensus labels + held-out AUROC (Joseph).
- **Ready to verify:** SWE-bench test scores (job 4215765) finishing today → Joseph verifies coverage, then uses them. (DeepSWE validation scores already delivered and verified: 6,010,368 rows.)
- **Ready to pick up:** SWE-bench test judge bundle is published (requests + assignment + rubric v1). Both judges run priority-100 first, all 3 votes, then the rest.
- **Owner unclear:** DeepSWE test judging has no request file, split, or assigned judge. DeepSWE validation monitor is marked "to confirm".

## Handoff ledger
| Artifact / decision | From → To | Status | Unlocks | How to verify |
|---|---|---|---|---|
| SWE-bench validation 768 scores | Bhushan → Joseph | verified | probe freeze | 0 missing/dup |
| Held-out passage indexes | Bhushan → Joseph | verified | test bundle + scoring | 18,373 / 7,826 rows |
| Validation judge votes (4 halves) | Dilara → Joseph | verified | probe freeze | merged |
| SWE-bench test judge bundle | Joseph → Dilara, Bhushan | verified | test judging | known-answer 6/6 |
| DeepSWE validation 768 scores | Bhushan → Joseph | verified | DeepSWE result | 6,010,368 rows, commit 09bd41f |
| SWE-bench test 768 scores | Bhushan → Joseph | in progress | test metrics | job 4215765 done + coverage |
| SWE-bench test votes (40%) | Bhushan → Joseph | in progress | test consensus labels | 3 votes uploaded to half_b |
| SWE-bench test votes (60%) | Dilara → Joseph | in progress | test consensus labels | 3 votes uploaded |
| Consensus labels + held-out AUROC | Joseph → team | blocked | the headline result | needs test scores + all votes |
| DeepSWE test judging | unassigned → Joseph | blocked | DeepSWE test result | needs request file + owner |

## Bhushan — model execution, rollouts, 768-probe scoring, test judge share
- **Doing now:** SWE-bench test scores (job 4215765, 103/332 runs); SWE-bench test judging 40% (priority-100: votes 1 & 2 done, vote 3 in progress).
- **Done recently:** DeepSWE validation scores delivered + verified (6,010,368 rows); scored all 768 probes on 6,964 validation passages → probe freeze; built held-out indexes → test bundle; stood up agy judge (6/6 known-answer).
- **Ready next:** send Joseph the test score path + count when it finishes; upload test votes to half_b as passes finish.
- **Waiting on:** nothing blocking; test judging limited only by my own Gemini quota.

## Dilara — reference judge, DeepSWE rollouts, test judging 60%
- **Doing now:** SWE-bench test judging, 60% (priority-100 first).
- **Done recently:** judged all four validation halves → consensus labels + probe freeze; DeepSWE rollouts; uploaded judge_requests + vote files.
- **Ready next:** finish 60% of test judging; upload each pass for Joseph.
- **Waiting on:** nothing blocking; limited by her own Gemini quota.

## Joseph — methods, monitor, labels, probe freeze, metrics
- **Doing now:** ImpossibleBench rollouts (job 4181375); reconciling frozen-probe scores to the test index; DeepSWE validation result (scores just landed).
- **Done recently:** froze the SWE-bench probe (layer-42 reporting); prepared the test judge bundle (328 tasks, 17,877 passages); built the held-out transcript builder.
- **Ready next:** merge test votes + compute held-out AUROC once scores and votes are in; optional DeepSWE second probe + bag-of-words baseline.
- **Waiting on:** SWE-bench test scores (Bhushan, 4215765); all test judge votes (Dilara + Bhushan).

## Sources and gaps
Built from the team work logs and status as of Nov 30 ~2:15 PM ET. Needs confirming: owner of DeepSWE test judging + its request file/split; DeepSWE validation monitor status; whether teammates' live logs moved since.
