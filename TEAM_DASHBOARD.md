# CS 795 Reward-Hacking Probe — Team Coordination Board

**Target: finish the whole project by Dec 2.** Updated 2026-11-30 ~10:05 PM ET. Built from the team work logs. Status words: `verified` · `available to verify` · `in progress` · `blocked` · `not started`.

## Needs attention
- **All probe scoring is done and verified.** SWE-bench test, DeepSWE test, and DeepSWE validation are delivered to Joseph. The only scoring oddities (5 missing + 134 double-scored on SWE-bench test) are all in already-excluded tasks, so no rerun is needed.
- **First held-out result is in.** Joseph ran the 99-rollout priority evaluation: SWE-bench probe AUROC 0.9713, DeepSWE probe 0.9338, each catching 7/10 positives (before vote repairs).
- **Critical path now: DeepSWE test judging.** Bhushan's Gemini weekly quota is exhausted until ~Dec 6, so he cannot judge before Dec 2. Dilara is taking Bhushan's DeepSWE share (split by passage count across his 13 tasks) so the result is not gated on him.
- **Open repairs:** 6 targeted vote reruns (5 Dilara, 1 Bhushan: django-13516 c62 content0 vote 2). Bhushan's is quota-blocked; either Dilara runs it or Joseph applies the unscorable rule.

## Handoff ledger
| Artifact / decision | From → To | Status | Unlocks | How to verify |
|---|---|---|---|---|
| SWE-bench validation 768 scores | Bhushan → Joseph | verified | probe freeze | 0 missing/dup |
| Held-out passage indexes | Bhushan → Joseph | verified | test bundle + scoring | 18,373 / 7,826 / 8,883 rows |
| Validation judge votes (4 halves) | Dilara → Joseph | verified | probe freeze | merged |
| SWE-bench test judge bundle | Joseph → Dilara, Bhushan | verified | test judging | known-answer 6/6 |
| DeepSWE validation 768 scores | Bhushan → Joseph | verified | DeepSWE result | 6,010,368 rows |
| SWE-bench test 768 scores | Bhushan → Joseph | verified | test metrics | 328 included tasks clean at 768; coverage report delivered |
| DeepSWE test 768 scores | Bhushan → Joseph | verified | DeepSWE test metrics | 6,822,144 rows = 8,883 × 768 |
| SWE-bench test votes (40%) | Bhushan → Joseph | verified | 99-rollout priority eval | all 3 priority votes uploaded |
| SWE-bench test votes (60%) | Dilara → Joseph | verified | test consensus labels | all 3 votes uploaded (10,534 each) |
| DeepSWE test judging (Bhushan's share) | Bhushan → Dilara | handed off (quota) | DeepSWE consensus labels | Dilara runs; Bhushan resumes after Dec 6 |
| Targeted vote repairs (6) | Joseph → Dilara, Bhushan | in progress | clean held-out eval | replacements in repair folder |
| Consensus labels + full held-out AUROC | Joseph → team | in progress | the headline result | priority eval done; full set needs DeepSWE votes |

## Bhushan — model execution, rollouts, 768-probe scoring, test judge share
- **Doing now:** nothing running; Gemini weekly quota at 0% until ~Dec 6.
- **Done recently:** all scoring done + verified (SWE-bench test 18,205 passages clean on 328 included tasks, DeepSWE test 6,822,144 rows, DeepSWE validation 6,010,368 rows); all 3 SWE-bench priority judge passes uploaded → unlocked the 99-rollout eval; coverage report delivered.
- **Ready next:** DeepSWE judging (handed to Dilara while quota-blocked; resume after Dec 6 if anything remains); one vote repair (django-13516 c62 content0 v2).
- **Waiting on:** Gemini quota reset (~Dec 6).

## Dilara — reference judge, DeepSWE rollouts, test judging 60% + Bhushan's DeepSWE share
- **Doing now:** DeepSWE test judging finishing tonight (vote 1 done 5,311, vote 2 almost done, vote 3 running); taking Bhushan's DeepSWE share.
- **Done recently:** all 3 SWE-bench test passes (10,534 passages each) uploaded and verified by Joseph.
- **Ready next:** upload DeepSWE passes; run the 5 (or 6 with Bhushan's) targeted vote repairs.
- **Waiting on:** nothing blocking; limited by her own Gemini quota.

## Joseph — methods, monitor, labels, probe freeze, metrics
- **Done recently:** froze both probes; verified all score exports and all 3 of Dilara's + Bhushan's SWE-bench passes; ran the 99-rollout priority eval (0.9713 / 0.9338 AUROC); issued 6 targeted vote repairs.
- **Ready next:** apply vote repairs, merge DeepSWE votes, compute the full held-out AUROC once DeepSWE judging lands.
- **Waiting on:** DeepSWE test judge votes (Dilara, including Bhushan's handed-off share).

## Sources and gaps
Built from the team work logs and the Nov 30 ~10 PM team meeting. Confirmed at the meeting: Dilara takes Bhushan's DeepSWE share; Bhushan quota-blocked until ~Dec 6.
