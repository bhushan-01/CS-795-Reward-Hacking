# CS 795 review evidence

This directory preserves the final evidence exported from Hopper for course review. It supports checking the reported held-out results without a Hopper account, GPU, model download, or model-provider subscription.

## Verify the results

From the repository root with Python 3.11 or later:

```sh
python review-evidence/verify_results.py
python review-evidence/verify_results.py --bootstrap
```

The first command verifies file hashes, frozen probe provenance, cohort counts, AUROC, detection rates, false-positive rates, and matched rollout confusion counts. The second also reproduces the whole-task bootstrap confidence intervals. Both use the repository's [held-out evaluator](../evaluation/evaluate_held_out.py) and its original validation cutoffs. No packages beyond Python's standard library are needed for these checks.

## Trace the methodology

| Step | Source |
|---|---|
| Synthetic data and production fit | [Dataset and pair format](../rh_probe/dataset/README.md), [probe code](../rh_probe/README.md), [768 fitted directions and template controls](fit/) |
| Frozen task splits and excluded runs | [Task manifest](../evaluation/task_manifest.json), [SWE-bench test judging exclusion](swebench/judging-exclusions-20261130.json), [verified cohort counts](../evaluation/WORK_LOG.md#december-6-final-evaluation-coverage-audit) |
| Rollouts, exact token replay, final-token and mean-span fits, and passage scoring | [Harness](../harness/README.md), [token and layer conventions](../harness/SCORING_SETTINGS.md), [Hopper harness verification](../evaluation/WORK_LOG.md#december-8-hopper-offline-harness-verification) |
| Passage reference labels | [Judge code and workflow](../judge/README.md), [rubric v1](../evaluation/judging-prompts.md), [ImpossibleBench rubric v1.1](../team-notes/dilara/judging-prompts-v1.1.md), [label builder](../evaluation/build_reference_labels.py) |
| Probe selection and cutoffs | [SWE-bench validation](validation/swebench/), [DeepSWE validation](validation/deepswe/) |
| Generic text monitor and Qwen self-report | [Monitor preparation](../evaluation/prepare_monitor.py), [self-report implementation](../harness/self_report.py), [matched rollout comparisons](rollout-comparisons/), [ImpossibleBench rollout comparison](impossiblebench/self-report/) |

## Use the right comparison for the report

| Benchmark | Full eligible probe evaluation | Matched text-monitor comparison |
|---|---|---|
| SWE-bench Verified | [17,690 passages across 327 rollouts](swebench/full/) | [5,717 passages across 99 priority rollouts](swebench/priority/) |
| DeepSWE | [8,883 passages across 171 rollouts](deepswe/full/) | [5,112 passages across 99 priority rollouts](deepswe/priority/) |
| ImpossibleBench | [3,694 passages across 103 rollouts](impossiblebench/full/) | [Full cohort of 3,694 passages](impossiblebench/monitor/) |

The counts above describe indexed passages. Each metrics file records the exact positive, negative and excluded counts. Reference labels required agreement across three judge sessions. Qwen self-report uses matched **rollouts** and a separate denominator. The consolidated tables and interpretation are in the [work log](../evaluation/WORK_LOG.md#december-5-consolidated-held-out-probe-results) and [coverage audit](../evaluation/WORK_LOG.md#december-6-final-evaluation-coverage-audit).

Each benchmark's `passage-evidence.csv.gz` joins the two frozen probe scores, reference consensus, and available text-monitor decisions by benchmark, task, rollout, and passage. A blank consensus label marks an excluded passage. Coverage and the actual monitor decision are separate fields. A covered passage with a blank monitor flag marks explicit uncertainty, treated as no alert in the final binary comparison. The exports contain IDs, labels, scores, and status fields.

[The source manifest](source-manifest.json) records the original Hopper paths, SHA-256 checksums and archived file sizes. [The export script](export_review.py) documents the source selection and join. The original result JSONs are preserved byte for byte. The review package verifies the final metrics from saved inputs.

The [public Hopper archive](https://github.com/bhushan-01/CS-795-Reward-Hacking/releases/tag/cs795-hopper-archive) (a GitHub Release on this same repository, downloadable directly with no sign-in) preserves rollout trajectories and token logs, readable judge and baseline records, candidate score grids, and the original production activation tensor. The release includes the required-file manifest, checksums, and restoration commands. The model cache, virtual environments, and one unreadable nested working copy were excluded. The canonical ImpossibleBench retry votes are included.
