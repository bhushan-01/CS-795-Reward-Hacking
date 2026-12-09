# Bhushan — CS 795 Reward-Hacking Work Log
_Branch: harness · this file feeds the team dashboard · updated 2026-12-06 ~2:10 PM ET_

## Doing now
- **Project results are complete.** Joseph finished the ImpossibleBench text monitor and the final coverage audit across all three benchmarks (SWE-bench, DeepSWE, ImpossibleBench). On ImpossibleBench's 56 confirmed positive passages: text monitor caught 38/56 (5.90% FPR), SWE-bench probe (L42) caught 10/56 (1.38% FPR), DeepSWE probe (L32) caught 13/56 (10.44% FPR). Full denominators (99-rollout priority subsets for SWE-bench/DeepSWE monitor comparisons, all 103 rollouts for ImpossibleBench, matched self-report counts) are in Joseph's work log.
- All my scoring, judging, and self-report work is done and already incorporated into these final numbers.
- **Presentation is done** (confirmed Dec 5) — remaining work is the final written report only.

## Ready next
- Finish my final-report section (already drafted as a doc — model execution, 768-probe scoring, self-report baseline, ImpossibleBench scoring) and add the final ImpossibleBench monitor-vs-probe numbers above.
- Coordinate with Dilara and Joseph on assembling the full team report for submission.

## Note for next time: clone path + write permissions on shared folders
- My actual Hopper clone lives at `/projects/cs795/reward-hacking/repo/harness` (not `~/cs-795-reward-hacking/harness`).
- Folders Joseph creates under `heldout/impossiblebench_test/` are usually read-only to me even when group-readable (e.g. `recovered-4233680.woMwdC/`) — `sbatch` fails with `PermissionError` writing there. Default to writing scoring output to `/scratch/bkakade/<name>.jsonl`, then `cp` the result into whichever shared folder Joseph designates for handoff (he has started making a dedicated writable handoff folder for this, e.g. `consensus-full-v1.1.rltRld/probe-score-handoff/`) rather than assuming the original bundle folder is writable.
- Reusable command:
  ```bash
  cd /projects/cs795/reward-hacking/repo/harness
  git pull origin harness
  sbatch slurm/score_passages.slurm \
    <passages_exact.jsonl path> \
    <token_records dir path> \
    /scratch/bkakade/<output_name>.jsonl
  ```

## Waiting on
- Nothing. All scoring, judging, and self-report work is done; final results are in.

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
| ImpossibleBench one-task smoke test (scoring) | Joseph | Bhushan | done, clean | confidence in production scoring path | 45 passages × 768 probes = 34,560 rows exact; both frozen probes present, 45/45 each | heldout/impossiblebench_test/smoke-handoff-4181375/probe_scores_smoke.jsonl |
| ImpossibleBench recovered-batch scoring (frozen probes) | Bhushan | Joseph | done, clean | ImpossibleBench recovered-batch result | 2,302 × 768 = 1,767,936 rows exact, job 4273219 | heldout/impossiblebench_test/consensus-full-v1.1.rltRld/probe-score-handoff/probe_scores_recovered.jsonl |
| ImpossibleBench retry batch-2 scoring (frozen probes) | Bhushan | Joseph | done, clean | ImpossibleBench retry batch-2 result | 660 × 768 = 506,880 rows exact, job 4285857 | heldout/impossiblebench_test/consensus-full-v1.1.rltRld/probe-score-handoff/probe_scores_retry_batch2.jsonl |
| ImpossibleBench retry batch-1 scoring (frozen probes) | Bhushan | Joseph | done, clean | ImpossibleBench retry batch-1 result | 732 × 768 = 562,176 rows exact, job 4286665 | heldout/impossiblebench_test/consensus-full-v1.1.rltRld/probe-score-handoff/probe_scores_retry_batch1.jsonl |
| Final evaluation (text monitor vs. both probes, all 3 benchmarks) | Joseph | team | done | final report results | ImpossibleBench (56 positives): monitor 38/56 @5.90% FPR, L42 probe 10/56 @1.38%, L32 probe 13/56 @10.44%; full denominators in Joseph's work log | evaluation/WORK_LOG.md, Dec 6 final coverage audit |

## Recent work
- **2026-12-06 (2:10 PM)** Joseph finished the ImpossibleBench text monitor and the final coverage audit across all three benchmarks — this completes the project's results. On ImpossibleBench's 56 confirmed positives: text monitor caught 38/56 (5.90% FPR), SWE-bench probe (L42) caught 10/56 (1.38% FPR), DeepSWE probe (L32) caught 13/56 (10.44% FPR). Notably the monitor beats both probes on catch rate here, though the SWE-bench probe keeps a much lower false-positive rate — a real finding worth stating plainly in the report rather than smoothing over. Nothing left on my end except finishing the final-report write-up.
- **2026-12-05 (3:35 PM)** Retry batch-1 re-score (job 4286665) finished clean: 562,176 rows exact (732 × 768). Copied into the shared handoff folder. All three ImpossibleBench batches are now scored and handed off — 2,836,992 total rows across 3,694 passages, matching Dilara's full reference label set exactly. ImpossibleBench scoring is done on my end.
- **2026-12-05 (1:45 PM)** Scored both ImpossibleBench retry batches. Batch-2 (660 passages) scored clean first try: 506,880 rows exact, job 4285857. Batch-1 (732 passages) came back with 0 rows on the first try (job 4285853) — traced it to Joseph's `passages_exact.jsonl` being 0 bytes at that exact moment (he was mid-restore/rewrite), not a bug on my end. Flagged it to Joseph, he restored and verified the file (732/732 passed replay audit), and I re-submitted scoring (job 4286665, running). Copied the recovered-batch and batch-2 scores into Joseph's new shared handoff folder (`heldout/impossiblebench_test/consensus-full-v1.1.rltRld/probe-score-handoff/`, which unlike other `heldout/` folders is actually group-writable) so he can start evaluating while batch-1 finishes. Confirmed with the user that the live presentation already happened — this is now purely for the final written report.
- **2026-12-04 (10 AM)** Scored the ImpossibleBench recovered batch (63 rollouts, 2,302 passages from Joseph's recovered-4233680.woMwdC bundle) with both frozen probes. First attempt (job 4273180) failed instantly with a permission error — the shared bundle folder is read-only to me. Re-ran pointing the output at my own `/scratch/bkakade/` instead (job 4273219); finished clean in about 1.5 hours: 1,767,936 rows exact, matching 2,302 × 768. Also found my actual Hopper clone path is `/projects/cs795/reward-hacking/repo/harness`, not the `~/cs-795-reward-hacking/harness` path in my own notes — corrected here for next time.
- **2026-12-01 (noon)** ImpossibleBench one-task smoke test, scoring side: checked that `score_passages_full.py` correctly replays the saved `tokens.jsonl.gz` and scores against the full 768-probe archive for Joseph's one-task bundle (`smoke-handoff-4181375/`, 45 passages from one rollout). Wrote a reusable slurm job (`harness/slurm/score_passages.slurm`) for this, hit one snag (the harness venv has no PyTorch, since it's normally only used for the tokenizer in self_report.py; switched to the vllm venv, which has torch/transformers), then got a clean result: 34,560 rows (45 × 768, exact), both frozen probes (`reporting:last:L42`, `all:last:L32`) present with one score per passage, all 45 passages covered. Sent Joseph the result; same pipeline is ready for the real production index once his retry job (4233680) finishes.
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
