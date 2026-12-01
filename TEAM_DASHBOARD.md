# CS 795 Reward-Hacking Probe — Team Coordination Board

**Target: finish the whole project by Dec 2.** Updated 2026-12-01 ~11:15 AM ET. Built from the team work logs. Status words: `verified` · `available to verify` · `in progress` · `blocked` · `not started`.

## Needs attention
- **All probe scoring on SWE-bench + DeepSWE test is done and verified, and so is all judging.** Joseph merged the completed SWE-bench test votes and ran both frozen probes across all 327 eligible tasks: SWE-bench probe 0.971 AUROC, DeepSWE probe 0.929 AUROC. DeepSWE test judging (Bhushan's share, handed to Dilara) is complete: all 3 votes in, 7,156 passages each, 0 missing/invalid.
- **Main remaining benchmark: ImpossibleBench.** Joseph submitted the full 103-task batch on Hopper (job 4229723), queued as of his last check. Once it lands, Dilara preps the judging rubric, Bhushan scores it with both frozen probes.
- **Self-report baseline (Bhushan) is complete on both splits.** SWE-bench test priority cohort (100 rollouts): 99/100 parsed, 35 self-reported a shortcut, 64 said no, 1 unparseable. DeepSWE test (all 172 saved rollouts): 170/172 parsed, 75 shortcut/95 no, 1 trajectory not found, 1 over the context budget.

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
| ImpossibleBench rollouts (103 tasks) | Joseph → team | in progress | ImpossibleBench scoring + judging | job 4229723 queued on Hopper |

## Bhushan — model execution, rollouts, 768-probe scoring, self-report baseline
- **Doing now:** prepping Dec 2 presentation section (model execution, scoring, self-report baseline).
- **Done recently:** all probe scoring verified; all SWE-bench test judging (own + Dilara's) verified and merged by Joseph into the 0.971/0.929 AUROC result; self-report baseline built from scratch and run clean on both test splits (SWE-bench 99/100, DeepSWE 170/172).
- **Ready next:** score ImpossibleBench with both frozen probes once Joseph hands off the verified index; check the scorer reads the ImpossibleBench token export.
- **Waiting on:** Joseph's ImpossibleBench job (4229723).

## Dilara — reference judge, DeepSWE rollouts, test judging + Bhushan's DeepSWE share
- **Done recently:** all SWE-bench test passes and Bhushan's full DeepSWE test share (resumed from his own vote files, nothing redone) uploaded and verified by Joseph.
- **Ready next:** prep the ImpossibleBench judging rubric and request setup from Joseph's one-task example; decide judging coverage once the production bundle lands.
- **Waiting on:** Joseph's ImpossibleBench production bundle.

## Joseph — methods, monitor, labels, probe freeze, metrics
- **Done recently:** froze both probes; merged all SWE-bench + DeepSWE test votes; ran both frozen probes across all 327 eligible tasks (0.971 / 0.929 AUROC); submitted the full ImpossibleBench batch (job 4229723).
- **Ready next:** verify the ImpossibleBench job's task ledger, transcripts, token alignment once it finishes; hand Dilara the judge bundle and Bhushan the passage index + token paths; finish the DeepSWE priority monitor comparison.
- **Waiting on:** Hopper queue for job 4229723.

## Sources and gaps
Built from the team work logs and Joseph's Dec 1 team-chat update (with link to his work log).
