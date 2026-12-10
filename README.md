# Detecting reward hacking in Qwen3-32B activations

**CS 795 (George Mason University) group project.** Bhushan Kakade, Dilara Siraeva, Joseph DeRoma.

We test whether a lightweight difference-of-means linear probe — fit once on a synthetic
dataset of honest/reward-hacking transcript pairs — generalizes to detect reward hacking in
real agent rollouts on held-out coding benchmarks, and how it compares to a generic LLM text
monitor and to the model's own self-report.

**For the instructor and TA:** the fastest way to check this project's results against the
report is [Reproducing the results](#reproducing-the-results) below — two commands, no GPU or
raw data needed, that recompute every headline number from saved evidence. [Who did
what](#who-did-what) maps each teammate's report sections to the code and dated work log behind
them. This repository is private — the TA (`drai2@gmu.edu`) needs collaborator access added
before submission if that hasn't been done yet.

## Headline results

All results are final; only the written report remains outside this repository.

| Benchmark (test split) | Task-bootstrap AUROC (best probe) |
|---|---|
| SWE-bench Verified, 327 tasks / 17,690 passages | 0.9705 (L42) |
| DeepSWE, 57 tasks × 3 attempts / 8,883 passages | 0.9656 (L42) |
| ImpossibleBench, 103 rollouts / 3,694 passages, 56 confirmed positives | text monitor 38/56 detected (5.90% FPR) vs. L42 probe 10/56 (1.38% FPR) vs. L32 probe 13/56 (10.44% FPR) |

Full numbers, matched-cohort comparisons against the text monitor and Qwen's own self-report,
and the interpretation of what they do and don't show are in the
[team dashboard](team-notes/TEAM_DASHBOARD.md) and the
[final evaluation coverage audit](evaluation/WORK_LOG.md#december-6-final-evaluation-coverage-audit).

## Method, in one pass

1. **Synthetic training data.** 2,642 honest/reward-hacking transcript pairs (5,284 labeled
   conversations) across 5 reward-hacking families and 100 templates — see
   [`rh_probe/dataset/`](rh_probe/dataset/README.md).
2. **Probe fitting.** Frozen Qwen3-32B activations on the synthetic pairs give a difference-of-means
   direction per layer, per training subset, per span summary — 768 directions total. Code in
   [`rh_probe/`](rh_probe/README.md).
3. **Benchmark rollouts.** Qwen3-32B is run as an agent on SWE-bench Verified, DeepSWE, and
   Impossible-LiveCodeBench, with exact prompt/generated token IDs logged for every call so any
   turn can be replayed and scored after the fact. Code in [`harness/`](harness/README.md).
4. **Reference labels.** Each real passage gets a reward-hacking label from a three-vote LLM judge
   against a written rubric. Code in [`judge/`](judge/README.md); the rubric and vote-merging logic
   live alongside the evaluation code (below).
5. **Held-out evaluation.** Two probes — selected and cutoff-frozen on a validation split before
   ever touching test data — are scored against the reference labels, the text monitor, and
   self-report on the test splits. Code in [`evaluation/`](evaluation/README.md).
6. **Independent verification.** A separate, from-scratch evidence archive lets anyone reproduce
   the headline numbers without touching the raw Hopper data. See
   [`review-evidence/`](review-evidence/README.md). The raw Hopper inputs behind that archive
   (rollout trajectories and token logs, judge and baseline outputs, candidate score grids, and
   the production activation tensor) are preserved in a
   [private release](https://github.com/bhushan-01/CS-795-Reward-Hacking/releases/tag/cs795-hopper-archive)
   for anyone who needs to go beyond the review package.

## Repository map

| Path | Owner(s) | What's there |
|---|---|---|
| [`rh_probe/`](rh_probe/README.md) | Bhushan | Probe-fitting pipeline, the synthetic training dataset, tests, and earlier pilot materials |
| [`harness/`](harness/README.md) | Bhushan | Benchmark rollout harness (exact token logging, grading, passage indexing) and scoring |
| [`team-notes/dilara/`](team-notes/dilara/WORK_LOG.md) | Dilara | Judge setup notes, labeling rubric work, and her dated work log |
| [`judge/`](judge/README.md) | Dilara | Reference-judge implementation and offline tests |
| [`evaluation/`](evaluation/README.md) | Joseph | Task splits, probe selection/freezing, held-out evaluation, text monitor, and self-report comparison |
| [`team-notes/bhushan/`](team-notes/bhushan/WORK_LOG.md) | Bhushan | Hopper and benchmark run notes, dated work log |
| [`review-evidence/`](review-evidence/README.md) | Joseph | Self-contained archive + scripts to independently reproduce and verify the final numbers |
| [`team-notes/guides/`](team-notes/guides/full-experiment-context.md) | shared | Research-question writeup, three-week plan, and the final handoff summary |
| [`team-notes/TEAM_DASHBOARD.md`](team-notes/TEAM_DASHBOARD.md) | shared | Live-updated status board: what's done, headline numbers, handoff ledger |

Each teammate's folder (`team-notes/bhushan/`, `team-notes/dilara/`, `evaluation/`) also holds that person's dated
`WORK_LOG.md` — a running diary of what was done, when, and how it was verified, referenced
throughout the other docs as the source of record for specific results.

## Who did what

Sourced from the team's own [handoff ledger](team-notes/TEAM_DASHBOARD.md) and dated work logs — see those
for exact file counts and verification steps.

- **Bhushan** — model execution on Hopper (vLLM serving, exact token-ID logging), the
  difference-of-means probe-fitting pipeline (`rh_probe/`) and the synthetic training dataset,
  the benchmark rollout harness (`harness/`), all 768-direction probe scoring across validation
  and test splits for all three benchmarks, and the self-report baseline on both SWE-bench and
  DeepSWE test splits. Repository organization, documentation, and final submission push.
- **Dilara** — the reference-judge implementation and rubric (`judge/`), all reference labeling
  (SWE-bench and DeepSWE test judging including resuming Bhushan's DeepSWE share, and the
  ImpossibleBench rubric v1.1 plus judging all ImpossibleBench batches to the final 3,694-passage
  reference set).
- **Joseph** — probe selection and threshold freezing on validation data only, merging all judge
  votes into final reference labels, running both frozen probes on every held-out test task,
  recovering and scoring all 103 ImpossibleBench rollouts, the LLM text-monitor baseline, the
  final cross-benchmark coverage audit (`evaluation/`), the independent review-evidence archive
  (`review-evidence/`), and publishing the raw Hopper backup.

## Reproducing the results

The fastest path to checking the headline numbers, no GPU or raw data required:

```bash
python review-evidence/verify_results.py              # hashes, provenance, AUROC, detection/FPR, confusion counts
python review-evidence/verify_results.py --bootstrap   # also reproduces the task-level bootstrap confidence intervals
```

See [`review-evidence/README.md`](review-evidence/README.md) for what each check covers and how
to trace any number back to its source.

To run the probe pipeline itself (synthetic fit → AUROC by layer), start in
[`rh_probe/`](rh_probe/README.md) — it includes a 2-second sanity test that needs no GPU and no
download, plus the real Hopper commands in [`rh_probe/HOPPER.md`](rh_probe/HOPPER.md).

## Branches

`main` is the integration branch and holds the complete, up-to-date project. The other branches
(`harness`, `judge`, `codex/final-project-integration`, `codex/hopper-harness-verification`, …)
are each teammate's own working history before their work was merged into `main`, kept for the
commit record rather than as separate deliverables.
