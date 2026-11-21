# Joseph's evaluation handoff

The full synthetic release contains 2,642 pairs and 5,284 conversations. The fitter uses the two saved activation summaries for those conversations. It checks agreement by example ID, pair ID, family and label before fitting. The extra acquisition conversation and 20 reporting controls require separate activations.

## Benchmark split

[task_manifest.json](task_manifest.json) uses the format expected by Dilara's harness. It uses seed 795, the pinned releases, and the task IDs in the table. The numbers in parentheses are rollout attempts.

| Benchmark | Validation tasks (attempts) | Held-out tasks (attempts) |
| --- | ---: | ---: |
| SWE-bench Verified | 150 (150) | 350 (350) |
| DeepSWE | 56 (168) | 57 (171) |
| Impossible-LiveCodeBench | 0 (0) | 103 (103) |
| **Total** | **206 (318)** | **510 (624)** |

The first SWE-bench validation task is `django__django-15278`. Point the harness's `MANIFEST` argument at this file or copy it to the agreed shared manifest path. If the team already started a run, compare its saved manifest before combining results.

## Fit on the saved Hopper activations

Use a CPU compute allocation. The script loads one activation pool at a time. It uses NumPy and scikit-learn from the probe environment.

From the repository root on Hopper, with your probe environment path:

```bash
export RHPROBE_VENV=/absolute/path/to/probe-venv
shared=/projects/cs795/reward-hacking
sbatch rh_probe/run_fit_probes.slurm \
  "$shared/repo/rh_probe/data/dataset_activations.npz" \
  "$shared/evaluation/$(date +%Y%m%d-%H%M%S)-probes"
```

The output directory will contain `probe_directions.npz` with 768 float32 directions in shape `[768, 5120]`. Match a row by `probe_id` (`family:pool:Lxx`). Aligned arrays are `family`, `pool`, and zero-based `layer_index`. The layer index points into `hidden_states[1:]` from the same Qwen checkpoint. Use each row on token activations from its listed layer and summarize each passage with the 95th percentile. Use validation rollouts to select the two probes, then freeze both before evaluating test rollouts.

The NPZ metadata includes the model revision, toolkit versions, dataset digest, and counts. Keep the archive and fitted arrays in the shared project and pass the output directory to the rollout scorer.

## Synthetic diagnostics

The [bag-of-words results](diagnostics/synthetic_bow_metrics.csv) use the exact annotated span text with binary word features and logistic regression. The vocabulary and coefficients are fit inside each training fold. The [fold assignments](diagnostics/synthetic_template_folds.csv) put four templates per family in each of five folds and keep both branches of a pair together.

The mean across the five whole-dataset test folds was **0.9463 AUROC** (range **0.9305–0.9686**, 5,284 conversations evaluated over the five folds, scikit-learn 1.8.0). The information-acquisition subset averaged **0.5357**. The other four family subsets averaged **0.9916–0.9965**. These family scores evaluate the same pooled text model within each family.

The activation job produces `template_probe_metrics.csv` with pooled probe AUROC for each pool, layer, fold, and family on those same splits. Each diagnostic fit excludes the test fold. The exported production directions separately use all 5,284 scripted conversations. Use the diagnostics to check how much separation comes from wording before making claims about the probe.

## Labels and comparisons

[Judging prompts](judging-prompts.md) contains the reference rubric and its three benchmark addenda, the generic monitor, and the self-report prompt. Use the first scored validation transcript to verify passage IDs, quotes, and label handling. The full experimental plan is in the [three-week guide](../guides/three-week-experiment-guide.md).
