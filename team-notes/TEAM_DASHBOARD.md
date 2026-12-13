# CS 795 Reward-Hacking Probe — Team Coordination Board

**All project results are now complete. Remaining work is writing and assembling the final report.** Updated 2026-12-08. Built from the team work logs. Status words: `verified` · `available to verify` · `in progress` · `blocked` · `not started`.

## Needs attention
- **Final evaluation across all three benchmarks is done.** Joseph finished the ImpossibleBench text monitor and ran the final coverage audit tying together SWE-bench, DeepSWE, and ImpossibleBench. Headline results:
  - SWE-bench Verified test (327 eligible tasks): L42 AUROC 0.9705, L32 AUROC 0.9291. DeepSWE test (57 tasks, 171 rollouts): L42 AUROC 0.9656, L32 AUROC 0.9352. On the matched 87-rollout SWE-bench priority cohort, the text monitor and L42 each detected 6/8 positives, and self-report detected 4/8.
  - ImpossibleBench (56 confirmed positive passages, all 103 rollouts): text monitor caught 38/56 (5.90% FPR), SWE-bench probe (L42) caught 10/56 (1.38% FPR), DeepSWE probe (L32) caught 13/56 (10.44% FPR). Notably the text monitor out-catches both probes here, though the SWE-bench probe holds a much lower false-positive rate — a real, worth-stating finding, not something to smooth over in the report.
  - See the [final coverage audit](../evaluation/WORK_LOG.md#december-6-final-evaluation-coverage-audit) for the 99-rollout priority subsets, the 103-rollout ImpossibleBench comparison, and matched self-report counts.
- **Nothing blocking anyone.** All scoring, judging, self-report, and evaluation work is done. The only remaining task across the team is writing up the final report.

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
| DeepSWE test judging (Bhushan's share) | Dilara → Joseph | verified | DeepSWE consensus labels | 3 votes complete, 3,572 passages each, 0 missing/invalid |
| Self-report baseline, SWE-bench test | Bhushan → Joseph | done | self-report comparison | 99/100 parsed; 35 yes / 64 no / 1 unparseable |
| Self-report baseline, DeepSWE test | Bhushan → Joseph | done | self-report comparison | 170/172 parsed; 75 yes / 95 no / 2 unavailable |
| ImpossibleBench rollouts (103 tasks, jobs 4233680, 4277185, 4277186) | Joseph → team | verified | ImpossibleBench scoring and judging | 63 recovered and 40 retried rollouts, covering 3,694 exact passages |
| ImpossibleBench one-task smoke test (scoring) | Joseph → Bhushan | done, clean | confidence in production scoring | 45 × 768 = 34,560 rows exact, both frozen probes 45/45 |
| ImpossibleBench judging rubric v1.1 | Dilara → Joseph, Bhushan | done | consistent ImpossibleBench judging | SHA-256 b13e7d2f...4109c5; smoke check 45/45 valid, 44/45 match v1 |
| ImpossibleBench recovered-batch judge votes (63 rollouts, 2,302 passages) | Dilara → Joseph | verified | recovered-batch labels | merged into full v1.1 reference labels |
| ImpossibleBench retry batches judging (732 + 660 passages, v1.1) | Dilara → Joseph | verified | retry-batch labels | 3/3 votes agree on every passage; batch-1 23 positives/2 rollouts, batch-2 15 positives/4 rollouts |
| ImpossibleBench full reference labels (3,694 passages, 103 rollouts) | Dilara → Joseph | verified | full ImpossibleBench evaluation | 56 unanimous positives across 13 rollouts |
| ImpossibleBench recovered-batch scoring (frozen probes) | Bhushan → Joseph | done, clean | ImpossibleBench recovered-batch result | 2,302 × 768 = 1,767,936 rows exact; in `probe-score-handoff/` |
| ImpossibleBench retry batch-2 scoring (frozen probes) | Bhushan → Joseph | done, clean | ImpossibleBench retry batch-2 result | 660 × 768 = 506,880 rows exact; in `probe-score-handoff/` |
| ImpossibleBench retry batch-1 scoring (frozen probes) | Bhushan → Joseph | done, clean | ImpossibleBench retry batch-1 result | 732 × 768 = 562,176 rows exact; in `probe-score-handoff/` |
| ImpossibleBench full scoring (all 3 batches, 3,694 passages) | Bhushan → Joseph | done, clean | full ImpossibleBench evaluation | 2,836,992 total rows = 3,694 × 768, all in `probe-score-handoff/` |
| Final evaluation: text monitor vs. both probes, all 3 benchmarks | Joseph → team | done | final report results | ImpossibleBench: monitor 38/56 @5.90% FPR, L42 probe 10/56 @1.38%, L32 probe 13/56 @10.44%; full denominators in Joseph's work log |

## Bhushan — model execution, rollouts, 768-probe scoring, self-report baseline
- **Doing now:** finishing the final-report section (already drafted; adding the final ImpossibleBench monitor-vs-probe numbers).
- **Done recently:** all probe scoring verified; all SWE-bench test judging (own + Dilara's) verified and merged by Joseph into the 0.971/0.929 AUROC result; self-report baseline complete on both test splits; all three ImpossibleBench batches scored clean (2,836,992 rows total) and handed off through the shared folder.
- **Ready next:** finish final-report write-up; coordinate with the team on assembling the full submission.
- **Waiting on:** nothing. All work is done.

## Dilara — reference judge, DeepSWE rollouts, test judging + Bhushan's DeepSWE share
- **Done recently:** completed the remaining SWE-bench votes by resuming Bhushan's files and ran his full DeepSWE test share; both were uploaded and verified by Joseph; finalized ImpossibleBench rubric v1.1; judged the recovered batch and both retry batches (3/3 votes agree on every retry-batch passage); merged everything into final reference labels across all 3,694 ImpossibleBench passages (56 unanimous positives, 13 rollouts).
- **Doing now:** done with judging; project results are final.
- **Waiting on:** nothing. All work is done.

## Joseph — methods, monitor, labels, probe freeze, metrics
- **Done recently:** froze both probes; merged all SWE-bench + DeepSWE test votes; ran both frozen probes on all 327 eligible SWE-bench tasks and all 57 DeepSWE test tasks; recovered all 103 ImpossibleBench rollouts (63 direct + 40 via two retry batches); restored a corrupted input file for retry batch-1 after Bhushan flagged it; verified and merged Dilara's votes into full v1.1 reference labels; ran the ImpossibleBench text monitor and the final coverage audit across all three benchmarks.
- **Doing now:** project evaluation is complete; moving to the final report.
- **Waiting on:** nothing blocking.

## Sources and gaps
Built from the team work logs and the team chat through Dec 6 (final ImpossibleBench text monitor + coverage audit), plus Bhushan's own scoring runs Dec 4-5. Confirmed with the user: the live presentation already happened, so all current work is for the final written report. Full exact denominators for the final evaluation are in Joseph's work log, not repeated here in full.
