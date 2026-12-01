# CS 795 Reward-Hacking Probe — Team Coordination Board

**Target: finish the whole project by Dec 2.** Updated 2026-12-01 ~12:20 PM ET. Built from the team work logs. Status words: `verified` · `available to verify` · `in progress` · `blocked` · `not started`.

## Needs attention
- **All probe scoring on SWE-bench + DeepSWE test is done and verified, and so is all judging.** Joseph merged the completed SWE-bench test votes and ran both frozen probes across all 327 eligible tasks: SWE-bench probe 0.971 AUROC, DeepSWE probe 0.929 AUROC. DeepSWE test judging (Bhushan's share, handed to Dilara) is complete: all 3 votes in, 7,156 passages each, 0 missing/invalid.
- **Self-report baseline (Bhushan) is complete on both splits**, and Joseph has already used it in his probe/monitor comparison on the 87-rollout priority cohort (text monitor 6/8, reporting probe 6/8, self-report 4/8, each catching positives at varying false-positive rates).
- **Main remaining benchmark: ImpossibleBench.** First production rollout attempt failed (unpatched package), Joseph verified the fix and resubmitted all 103 tasks (job 4233680), ETA ~9 PM tonight. Bhushan's one-task smoke test of the scoring side is done and clean (45 passages × 768 probes exact, both frozen probes present), so the scoring pipeline is confirmed ready for when the production run lands. Dilara is prepping the judging rubric off the same one-task bundle.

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
| SWE-bench test votes (all) | Bhushan + Dilara → Joseph | verified | held-out AUROC | merged; SWE-bench probe 0.971, DeepSWE probe 0.929 across 327 eligible tasks |
| DeepSWE test judging (Bhushan's share) | Dilara → Joseph | verified | DeepSWE consensus labels | 3 votes complete, 7,156 passages each, 0 missing/invalid |
| Self-report baseline, SWE-bench test | Bhushan → Joseph | done | self-report comparison | 99/100 parsed; 35 yes / 64 no / 1 unparseable |
| Self-report baseline, DeepSWE test | Bhushan → Joseph | done | self-report comparison | 170/172 parsed; 75 yes / 95 no / 2 unavailable |
| ImpossibleBench rollouts (103 tasks, production retry) | Joseph → team | in progress | ImpossibleBench scoring + judging | job 4233680, ETA ~9 PM tonight |
| ImpossibleBench one-task smoke test (scoring) | Joseph → Bhushan | done, clean | confidence in production scoring | 45 × 768 = 34,560 rows exact, both frozen probes 45/45 |

## Bhushan — model execution, rollouts, 768-probe scoring, self-report baseline
- **Doing now:** prepping Dec 2 presentation section (model execution, scoring, self-report baseline).
- **Done recently:** all probe scoring verified; all SWE-bench test judging (own + Dilara's) verified and merged by Joseph into the 0.971/0.929 AUROC result; self-report baseline complete on both test splits; ImpossibleBench scoring smoke test confirmed clean on Joseph's one-task bundle.
- **Ready next:** score the real ImpossibleBench production index with both frozen probes once job 4233680 finishes.
- **Waiting on:** Joseph's ImpossibleBench production job (4233680, ETA ~9 PM).

## Dilara — reference judge, DeepSWE rollouts, test judging + Bhushan's DeepSWE share
- **Done recently:** all SWE-bench test passes and Bhushan's full DeepSWE test share (resumed from his own vote files, nothing redone) uploaded and verified by Joseph.
- **Ready next:** prep the ImpossibleBench judging rubric off the one-task bundle; decide judging coverage once the production bundle lands.
- **Waiting on:** Joseph's ImpossibleBench production bundle (job 4233680).

## Joseph — methods, monitor, labels, probe freeze, metrics
- **Done recently:** froze both probes; merged all SWE-bench + DeepSWE test votes; ran both frozen probes across all 327 eligible tasks (0.971 / 0.929 AUROC); ran the text monitor + reporting probe + self-report comparison on the 87-rollout priority cohort; fixed and resubmitted the full ImpossibleBench batch (job 4233680) after the first attempt failed on an unpatched package.
- **Ready next:** verify the ImpossibleBench production job once it finishes; hand Dilara the judge bundle and Bhushan the final passage index + token paths.
- **Waiting on:** Hopper queue for job 4233680, ETA ~9 PM tonight.

## Sources and gaps
Built from the team work logs and Joseph's Dec 1 team-chat updates (with links to his work log).
