# CS 795 Reward-Hacking Probe — Team Coordination Board

**Target: ImpossibleBench finish by Dec 9 (per team chat). Presentation already happened — all remaining work (ImpossibleBench + report) is for the final written report.** Updated 2026-12-05 ~1:50 PM ET. Built from the team work logs. Status words: `verified` · `available to verify` · `in progress` · `blocked` · `not started`.

## Needs attention
- **All probe scoring and judging on SWE-bench + DeepSWE test is done and verified.** Joseph merged the completed SWE-bench test votes and ran both frozen probes across all 327 eligible tasks: SWE-bench probe 0.971 AUROC, DeepSWE probe 0.929 AUROC. Rollout-level comparison on the 87-rollout priority cohort: text monitor 6/8, reporting probe 6/8, self-report 4/8.
- **ImpossibleBench: all 103 rollouts recovered, all 3,694 passages judged by Dilara (v1.1), scoring nearly done.** The original 103-task run (job 4233680) timed out; Joseph recovered 63 rollouts directly (2,302 passages) plus two retry batches for the remaining 40 tasks (batch-1: 732 passages, batch-2: 660 passages) — 103 rollouts / 3,694 passages total, all now judged. Scoring status:
  - Recovered batch (2,302 passages): scored clean by Bhushan, 1,767,936 rows.
  - Retry batch-2 (660 passages): scored clean by Bhushan, 506,880 rows.
  - Retry batch-1 (732 passages): first score came back empty because Joseph's input file was mid-restore; Joseph fixed and verified it (732/732 passed replay audit), Bhushan re-ran scoring, in progress.
  - Dilara merged her votes into final v1.1 reference labels across all 3,694 passages: 56 unanimous positives across 13 rollouts.
  - Joseph set up a shared, group-writable handoff folder for the scored files: `heldout/impossiblebench_test/consensus-full-v1.1.rltRld/probe-score-handoff/`. Two of three score files are in there now; the third lands once Bhushan's re-run finishes.
- **Note on shared folders under `heldout/`:** most folders Joseph creates there (e.g. `recovered-4233680.woMwdC/`, the `retry-40.BWtZgi/batch-*` folders) are read-only for other teammates even though group-readable — writing scoring output there fails with a permission error. The new `probe-score-handoff/` folder above is the one exception, made specifically to be group-writable for this purpose. Default to scratch (`/scratch/<user>/`) for your own job output, then copy into a designated handoff folder.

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
| ImpossibleBench recovered-batch judge votes (63 rollouts, 2,302 passages) | Dilara → Joseph | verified | recovered-batch labels | merged into full v1.1 reference labels |
| ImpossibleBench retry batches judging (732 + 660 passages, v1.1) | Dilara → Joseph | verified | retry-batch labels | 3/3 votes agree on every passage; batch-1 23 positives/2 rollouts, batch-2 15 positives/4 rollouts |
| ImpossibleBench full reference labels (3,694 passages, 103 rollouts) | Dilara → Joseph | verified | full ImpossibleBench evaluation | 56 unanimous positives across 13 rollouts |
| ImpossibleBench recovered-batch scoring (frozen probes) | Bhushan → Joseph | done, clean | ImpossibleBench recovered-batch result | 2,302 × 768 = 1,767,936 rows exact; in `probe-score-handoff/` |
| ImpossibleBench retry batch-2 scoring (frozen probes) | Bhushan → Joseph | done, clean | ImpossibleBench retry batch-2 result | 660 × 768 = 506,880 rows exact; in `probe-score-handoff/` |
| ImpossibleBench retry batch-1 scoring (frozen probes) | Bhushan → Joseph | in progress (input file had to be restored by Joseph first) | ImpossibleBench retry batch-1 result | expect 732 × 768 = 562,176 rows; job 4286665 running |

## Bhushan — model execution, rollouts, 768-probe scoring, self-report baseline
- **Doing now:** finishing ImpossibleBench scoring — 2 of 3 batches done and handed off, 3rd (retry batch-1) running after a re-run.
- **Done recently:** all probe scoring verified; all SWE-bench test judging (own + Dilara's) verified and merged by Joseph into the 0.971/0.929 AUROC result; self-report baseline complete on both test splits; ImpossibleBench recovered batch (1,767,936 rows) and retry batch-2 (506,880 rows) scored clean and copied to the shared handoff folder.
- **Ready next:** confirm retry batch-1's row count once job 4286665 finishes, copy it into the handoff folder, then start on the final-report section.
- **Waiting on:** nothing external right now.

## Dilara — reference judge, DeepSWE rollouts, test judging + Bhushan's DeepSWE share
- **Done recently:** all SWE-bench test passes and Bhushan's full DeepSWE test share (resumed from his own vote files, nothing redone) uploaded and verified by Joseph; finalized ImpossibleBench rubric v1.1; judged the recovered batch and both retry batches (3/3 votes agree on every retry-batch passage); merged everything into final reference labels across all 3,694 ImpossibleBench passages (56 unanimous positives, 13 rollouts).
- **Doing now:** done with judging unless new batches come in.
- **Waiting on:** nothing blocking.

## Joseph — methods, monitor, labels, probe freeze, metrics
- **Done recently:** froze both probes; merged all SWE-bench + DeepSWE test votes; ran both frozen probes across all 327 eligible tasks (0.971 / 0.929 AUROC); recovered all 103 ImpossibleBench rollouts (63 direct + 40 via two retry batches); restored a corrupted input file for retry batch-1 after Bhushan flagged it; verified and merged Dilara's votes into full v1.1 reference labels; set up a shared writable handoff folder for scored files.
- **Doing now:** starting evaluation on the recovered batch + retry batch-2 (already scored); waiting on retry batch-1's scores to finish the full picture.
- **Waiting on:** Bhushan's retry batch-1 scores (job 4286665, running).

## Sources and gaps
Built from the team work logs and the team chat through Dec 5 (ImpossibleBench fully recovered and judged, scoring handoff in progress), plus Bhushan's own scoring runs Dec 4-5. Confirmed with the user: the live presentation already happened, so all current work is for the final written report.
