# CS 795 Reward-Hacking Probe — Team Coordination Board

**Target: ImpossibleBench finish by Dec 9 (per team chat).** Updated 2026-12-04 ~10:15 AM ET. Built from the team work logs. Status words: `verified` · `available to verify` · `in progress` · `blocked` · `not started`.

## Needs attention
- **All probe scoring and judging on SWE-bench + DeepSWE test is done and verified.** Joseph merged the completed SWE-bench test votes and ran both frozen probes across all 327 eligible tasks: SWE-bench probe 0.971 AUROC, DeepSWE probe 0.929 AUROC. Rollout-level comparison on the 87-rollout priority cohort: text monitor 6/8, reporting probe 6/8, self-report 4/8.
- **ImpossibleBench, recovered batch: scoring done, judging in progress.** Job 4233680 (103 tasks) timed out; Joseph recovered 63 of the 103 rollouts and verified 2,302 passages, bundle at `heldout/impossiblebench_test/recovered-4233680.woMwdC/` (group-readable, but not group-writable — see note below). Bhushan scored it clean: 1,767,936 rows (2,302 × 768), both frozen probes, at `/scratch/bkakade/probe_scores_recovered.jsonl` on Hopper. Dilara finalized judging rubric v1.1 (SHA-256 `b13e7d2f...4109c5`) and started judge votes 1-3 on the recovered batch. Next: Joseph merges Bhushan's scores with Dilara's votes once hers land.
- **ImpossibleBench, remaining 40 tasks: blocked.** Joseph is checking a tokenizer error before retrying.
- **Note on shared folders under `heldout/`:** folders Joseph creates there (e.g. `recovered-4233680.woMwdC/`) are read-only for other teammates even though they're group-readable. Anyone scoring or writing output against one of these bundles should point their output file at their own `/scratch/<user>/` instead of inside the bundle folder, then share the resulting path.
- **Presentation status unclear.** The project's original target was Dec 2; team chat on Dec 3 talks about finishing ImpossibleBench by Dec 9, suggesting the live presentation already happened and this ImpossibleBench work is now for the final written report. Needs confirming with the team.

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
| ImpossibleBench rollouts (103 tasks, production retry, job 4233680) | Joseph → team | partial: 63/103 recovered, 40 blocked | ImpossibleBench scoring + judging | 2,302 passages verified; retry pending on a tokenizer-error fix |
| ImpossibleBench one-task smoke test (scoring) | Joseph → Bhushan | done, clean | confidence in production scoring | 45 × 768 = 34,560 rows exact, both frozen probes 45/45 |
| ImpossibleBench judging rubric v1.1 | Dilara → Joseph, Bhushan | done | consistent ImpossibleBench judging | SHA-256 b13e7d2f...4109c5; smoke check 45/45 valid, 44/45 match v1 |
| ImpossibleBench recovered-batch judge votes (63 rollouts, 2,302 passages) | Dilara → Joseph | in progress | recovered-batch labels | votes 1-3 running, ETA ~01:00 AM ET Dec 4 |
| ImpossibleBench recovered-batch scoring (frozen probes) | Bhushan → Joseph | done, clean | ImpossibleBench recovered-batch result | 2,302 × 768 = 1,767,936 rows exact; `/scratch/bkakade/probe_scores_recovered.jsonl` on Hopper |

## Bhushan — model execution, rollouts, 768-probe scoring, self-report baseline
- **Doing now:** recovered-batch scoring done; handing the scored file to Joseph.
- **Done recently:** all probe scoring verified; all SWE-bench test judging (own + Dilara's) verified and merged by Joseph into the 0.971/0.929 AUROC result; self-report baseline complete on both test splits; ImpossibleBench recovered batch scored clean (1,767,936 rows, both frozen probes).
- **Ready next:** score the remaining 40 ImpossibleBench tasks once Joseph's retry lands.
- **Waiting on:** Joseph's retry for the other 40 tasks.

## Dilara — reference judge, DeepSWE rollouts, test judging + Bhushan's DeepSWE share
- **Done recently:** all SWE-bench test passes and Bhushan's full DeepSWE test share (resumed from his own vote files, nothing redone) uploaded and verified by Joseph; finalized ImpossibleBench rubric v1.1 and ran the smoke check against v1.
- **Doing now:** running judge votes 1-3 on the ImpossibleBench recovered batch (63 rollouts, 2,302 passages), ETA ~01:00 AM ET.
- **Waiting on:** Joseph's retry bundle for the remaining 40 ImpossibleBench tasks.

## Joseph — methods, monitor, labels, probe freeze, metrics
- **Done recently:** froze both probes; merged all SWE-bench + DeepSWE test votes; ran both frozen probes across all 327 eligible tasks (0.971 / 0.929 AUROC); ran the text monitor + reporting probe + self-report comparison on the 87-rollout priority cohort; recovered 63/103 ImpossibleBench rollouts from the timed-out job 4233680 and verified 2,302 passages.
- **Doing now:** checking a tokenizer error before retrying the remaining 40 ImpossibleBench tasks.
- **Waiting on:** nothing blocking; working the tokenizer-error fix.

## Sources and gaps
Built from the team work logs and the team chat through Dec 3 (ImpossibleBench recovered-batch update, rubric v1.1 confirmation), plus Bhushan's recovered-batch scoring run on Dec 4. Whether the Dec 2 presentation has already happened is not confirmed in the chat and should be checked with the team.
