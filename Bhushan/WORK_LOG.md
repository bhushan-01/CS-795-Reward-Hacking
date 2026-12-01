# Bhushan — CS 795 Reward-Hacking Work Log
_Branch: harness · this file feeds the team dashboard · updated 2026-12-01 ~11:15 AM ET_

## Doing now
- **Self-report baseline is complete on both splits.** SWE-bench test and DeepSWE test are both done, coverage below. Writing up for the presentation/report next.
- **Gemini quota:** still 0% on my account until ~Dec 6. Not on the critical path, SWE-bench and DeepSWE test judging are both fully covered.

## Ready next
- Send Joseph both self-report output paths + coverage (done, see Recent work).
- **Score the ImpossibleBench production index with both frozen probes**, once Joseph hands off the verified index (his job 4229723, 103 tasks, queued on Hopper as of his last check).
- **Check the scorer reads the ImpossibleBench token export** from Joseph's one-task run, per his request.
- Prep my Dec 2 presentation section (model execution, 768-probe scoring, self-report baseline) and the matching report section. Not started.

## Waiting on
- Joseph's ImpossibleBench job (4229723) and the verified production index + token paths.
- My Gemini weekly quota reset (~Dec 6), not currently blocking anything.

## Handoffs
| Artifact / decision | From | To | Status | Unlocks | How to verify | Source |
|---|---|---|---|---|---|---|
| SWE-bench validation 768 scores | Bhushan | Joseph | verified | probe freeze | Dilara confirmed 0 missing/dup | validation_batch/probe_scores.jsonl |
| Held-out passage indexes | Bhushan | Joseph | verified | test bundle + scoring | row counts 18,373 / 7,826 | heldout/*/passages_exact.jsonl |
| DeepSWE validation 768 scores | Bhushan | Joseph | verified | DeepSWE result | 6,010,368 rows | heldout/deepswe_validation/probe_scores.jsonl |
| SWE-bench test 768 scores | Bhushan | Joseph | verified | test metrics | 18,205 passages; all 328 included tasks clean at 768; coverage report delivered | heldout/swebench_test/probe_scores.jsonl + scoring_coverage_swebench_test.txt |
| DeepSWE test 768 scores | Bhushan | Joseph | verified | DeepSWE test metrics | 6,822,144 rows = 8,883 × 768, full coverage; both frozen probes included | heldout/deepswe_test/probe_scores.jsonl |
| SWE-bench test judge votes (40%) | Bhushan | Joseph | verified | 99-rollout priority eval | all 3 priority votes (2,366 each) uploaded | judge_votes/swebench_test/bhushan/ |
| DeepSWE test judge votes (my share) | Bhushan via Dilara | Joseph | verified | DeepSWE consensus labels | Dilara completed full share, votes 1-3 uploaded (hashes 3c5ca92bb42c/01221b19df8e/672514c9a4fd) | judge_votes/deepswe_test/bhushan/complete_by_dilara/ |
| Self-report baseline, SWE-bench test (100 priority rollouts) | Bhushan | Joseph | done, coverage below | self-report comparison baseline | 99/100 parsed ok, 1 unparseable; shortcut=yes 35, no 64, unparseable 1 | evaluation/self_report/swebench_test/self_report.jsonl |
| Self-report baseline, DeepSWE test (172 rollouts, all saved) | Bhushan | Joseph | done, coverage below | self-report comparison baseline | 170/172 ok, 1 trajectory not found, 1 context budget exceeded; shortcut=yes 75, no 95, unavailable 2 | evaluation/self_report/deepswe_test/self_report.jsonl |
| ImpossibleBench scoring (frozen probes) | Joseph | Bhushan | waiting on Joseph's index (job 4229723) | ImpossibleBench result | not started | heldout/impossiblebench_test/ |

## Recent work
- **2026-12-01 (late AM)** Self-report baseline, DeepSWE test split, finished (job 4230351): 172/172 rollouts attempted (every saved rollout, no priority list wired up for this split), 170 parsed ok, 1 trajectory not found, 1 hit the context budget (40,178 tokens, over the 40,960 limit minus the minimum output reserve). Of the 170 usable answers: 75 self-reported a shortcut, 95 said no. Combined with the SWE-bench half, self-report baseline is now complete on both test splits. Output paths and coverage sent to Joseph.
- **2026-12-01 (AM)** Self-report baseline built and run. Script (`harness/self_report.py`) takes a copy of each rollout's real chat history, drops mini-swe-agent's trailing `role="exit"` marker, and asks Qwen one new question: did it take a shortcut on the task, answered as `{shortcut, stage, explanation}` JSON. Stored separately from the rollout and from judge votes, linked back by `run_id`, every unavailable case recorded explicitly rather than dropped. Ran on the 100 SWE-bench test priority rollouts (job 4226305, after fixing a GPU-memory-utilization shortfall and a stray duplicate submission): 99/100 parsed cleanly, 1 unparseable. Of the 99, 35 self-reported taking a shortcut, 64 said no. Also found and cleared a stale 62GB personal Hugging Face cache copy of Qwen3-32B in `~/.cache/huggingface` that was pushing the home quota over its limit; the job itself correctly uses the shared `/projects/cs795/reward-hacking/hf_cache` copy.
- **2026-11-30 (eve)** All my scoring is done and verified. SWE-bench test (job 4215765): 14,084,352 rows, 18,205 unique passages; the only gaps (5 missing in pytest-7490, 134 double-scored) are all in already-excluded tasks, so every one of the 328 included tasks / 17,877 included passages is clean at 768 probes. Wrote a coverage report and sent Joseph both test score paths. DeepSWE test (job 4216677): 6,822,144 rows, exact match to the 8,883 index. Both frozen probes (reporting:last:L42, all:last:L32) are in the exports.
- **2026-11-30 (eve)** Finished all three SWE-bench priority judge passes (2,366 passages each) and uploaded them with metadata + raw logs to judge_votes/swebench_test/bhushan/. This unlocked Joseph's 99-rollout priority evaluation (SWE-bench probe AUROC 0.9713, DeepSWE probe 0.9338, each catching 7/10 positives).
- **2026-11-30 (eve)** Gemini weekly quota exhausted (0%, resets ~Dec 6). DeepSWE judging and the one vote repair are deferred/handed to Dilara so the project is not gated on my account.
- **2026-11-30** Re-submitted DeepSWE validation + SWE-bench test scoring with correct hardcoded paths after an earlier run scored the wrong default; verified via slurm logs.
- **2026-11-30** Built held-out passage indexes (SWE-bench test 18,373/332, DeepSWE val 7,826, DeepSWE test 8,883, all exact); handed to Joseph.
- **2026-11-30** Stood up agy judge pipeline (Antigravity CLI, student AI Pro, 6/6 known-answer).
- **2026-11-29** Scored all 768 probes on validation passages; Dilara verified 0 missing/dup; enabled probe freeze.
- **2026-11-28** Fixed Apptainer /groups bug, clean validation rollouts; built memory-safe scorer + Layer-63 fix (commit 09bd41f).
