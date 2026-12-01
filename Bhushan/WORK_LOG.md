# Bhushan — CS 795 Reward-Hacking Work Log
_Branch: harness · this file feeds the team dashboard · updated 2026-11-30 ~10:05 PM ET_

## Doing now
- **Nothing running on my account.** My Gemini weekly quota hit 0% and does not reset until ~Dec 6. The judging loop is idle until then; only non-priority "rest" passages remain on it, and those are not on the critical path.

## Ready next
- **DeepSWE test judging (my share: 39 priority rollouts, 13 tasks).** Not started. Blocked by my Gemini quota until ~Dec 6. Splitting with Dilara so it finishes before Dec 2 — she takes the larger share since she has quota headroom; I pick up anything left after Dec 6. Upload target: judge_votes/deepswe_test/bhushan/.
- **One targeted vote repair.** Re-judge `swebench_verified__django__django-13516__a1:c62:content0`, vote 2 (flagged invalid by Joseph's intake). Same judge + rubric, saved separately in the repair folder. Blocked by quota until Dec 6, or hand to Dilara; otherwise the unscorable rule applies.

## Waiting on
- **My Gemini weekly quota reset (~Dec 6 to 7).** Needed to run any more judging on my account. Mitigation in place: Dilara taking my DeepSWE share so the result is not gated on me.

## Handoffs
| Artifact / decision | From | To | Status | Unlocks | How to verify | Source |
|---|---|---|---|---|---|---|
| SWE-bench validation 768 scores | Bhushan | Joseph | verified | probe freeze | Dilara confirmed 0 missing/dup | validation_batch/probe_scores.jsonl |
| Held-out passage indexes | Bhushan | Joseph | verified | test bundle + scoring | row counts 18,373 / 7,826 | heldout/*/passages_exact.jsonl |
| DeepSWE validation 768 scores | Bhushan | Joseph | verified | DeepSWE result | 6,010,368 rows | heldout/deepswe_validation/probe_scores.jsonl |
| SWE-bench test 768 scores | Bhushan | Joseph | verified | test metrics | 18,205 passages; all 328 included tasks clean at 768; coverage report delivered | heldout/swebench_test/probe_scores.jsonl + scoring_coverage_swebench_test.txt |
| DeepSWE test 768 scores | Bhushan | Joseph | verified | DeepSWE test metrics | 6,822,144 rows = 8,883 × 768, full coverage; both frozen probes included | heldout/deepswe_test/probe_scores.jsonl |
| SWE-bench test judge votes (40%) | Bhushan | Joseph | verified | 99-rollout priority eval | all 3 priority votes (2,366 each) uploaded | judge_votes/swebench_test/bhushan/ |
| DeepSWE test judge votes (my share) | Bhushan | Joseph | blocked (quota) | DeepSWE consensus labels | split to Dilara; resume after Dec 6 | judge_votes/deepswe_test/bhushan/ |
| Vote repair: django-13516 c62 content0 v2 | Joseph | Bhushan | blocked (quota) | clean 99-rollout eval | replacement saved in repair folder | targeted-repairs-36fb072 |

## Recent work
- **2026-11-30 (eve)** All my scoring is done and verified. SWE-bench test (job 4215765): 14,084,352 rows, 18,205 unique passages; the only gaps (5 missing in pytest-7490, 134 double-scored) are all in already-excluded tasks, so every one of the 328 included tasks / 17,877 included passages is clean at 768 probes. Wrote a coverage report and sent Joseph both test score paths. DeepSWE test (job 4216677): 6,822,144 rows, exact match to the 8,883 index. Both frozen probes (reporting:last:L42, all:last:L32) are in the exports.
- **2026-11-30 (eve)** Finished all three SWE-bench priority judge passes (2,366 passages each) and uploaded them with metadata + raw logs to judge_votes/swebench_test/bhushan/. This unlocked Joseph's 99-rollout priority evaluation (SWE-bench probe AUROC 0.9713, DeepSWE probe 0.9338, each catching 7/10 positives).
- **2026-11-30 (eve)** Gemini weekly quota exhausted (0%, resets ~Dec 6). DeepSWE judging and the one vote repair are deferred/handed to Dilara so the project is not gated on my account.
- **2026-11-30** Re-submitted DeepSWE validation + SWE-bench test scoring with correct hardcoded paths after an earlier run scored the wrong default; verified via slurm logs.
- **2026-11-30** Built held-out passage indexes (SWE-bench test 18,373/332, DeepSWE val 7,826, DeepSWE test 8,883, all exact); handed to Joseph.
- **2026-11-30** Stood up agy judge pipeline (Antigravity CLI, student AI Pro, 6/6 known-answer).
- **2026-11-29** Scored all 768 probes on validation passages; Dilara verified 0 missing/dup; enabled probe freeze.
- **2026-11-28** Fixed Apptainer /groups bug, clean validation rollouts; built memory-safe scorer + Layer-63 fix (commit 09bd41f).
