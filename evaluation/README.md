# Joseph's evaluation handoff

The full synthetic release contains 2,642 pairs and 5,284 conversations. The fitter uses the two saved activation summaries for those conversations. It checks agreement by example ID, pair ID, family and label before fitting. The extra acquisition conversation and 20 reporting controls require separate activations.

## Completed Hopper run

Slurm job `3845510` fit 768 directions from all 5,284 paired conversations. The saved array has shape `[768, 5120]`, a unique ID for each direction, and the pinned Qwen3-32B revision `9216db5781bf21249d130ec9da846c4624c16137`. All directions have finite values and unit length.

- Shared task list at `/projects/cs795/reward-hacking/task_manifest.json`.
- Directions and run diagnostics at `/projects/cs795/reward-hacking/evaluation/joseph-35dd7af/results`. [Open the results in Hopper](https://ondemand.orc.gmu.edu/pun/sys/dashboard/files/fs//projects/cs795/reward-hacking/evaluation/joseph-35dd7af/results)
- SHA-256 of `probe_directions.npz` is `bbfd7c23e3253d1edeb5df8016e264bdd6fb8a14a78a51781a79ded6cee9b491`.

The template-held-out checks reported the following mean AUROCs across five folds. The displayed probe layers are the highest for each pooling method in the synthetic sweep. Select the production probes on benchmark validation data.

| Method | Layer index (zero-based) | Mean AUROC |
| --- | ---: | ---: |
| Bag of words on the marked span | | 0.9463 |
| Pooled probe, final span token | 49 | 0.8528 |
| Pooled probe, mean over span | 47 | 0.8101 |

For information acquisition, the same pooled final-token probe at layer 49 reached 0.8069 and the text baseline reached 0.5357 on the same folds. The pooled benchmark transfer question remains open. The synthetic fit used thinking off, and the harness is configured for thinking on.

The first benchmark evaluation handoff needs a recorded validation trajectory, its exact saved prompt and generated token IDs, and aligned passage IDs. Publish those in the shared project so the team can verify passage scoring and judging together. The harness defaults to the submitter's scratch space.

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

[Judging prompts](judging-prompts.md) contains the reference rubric and its three benchmark addenda, the generic monitor, and the self-report prompt. Use the first scored validation transcript to verify passage IDs, quotes, and label handling. The full experimental plan is in the [three-week guide](../team-notes/guides/three-week-experiment-guide.md).

Save the original judge request envelopes as JSONL. Each of the three vote files should contain one parsed response per passage, with the provider's unique `call_id` added outside the model output. Use the exact original target text and transcript in the request file so the script can verify quotes. Supply final responses after any recorded retry. Keep the raw attempts for audit.

```bash
python evaluation/build_reference_labels.py --requests judge_requests.jsonl \
  --votes judge_1.jsonl judge_2.jsonl judge_3.jsonl \
  --rubric-version v1 --output reference_labels.jsonl
```

Build requests for the exactly aligned passages in the accepted batch. The script writes a null label and a reason for missing, uncertain, invalid, or conflicting votes. It retains unanimous binary labels and records any stage or family disagreement. Check the rubric with known-answer controls before the production run. Report the outcomes as LLM-consensus reference labels and document that repeated votes can share errors.

## Check a scored validation batch

Use files from the same rerun batch after checking that the sandbox commands reached the actual task environment. Record failed infrastructure attempts in the run ledger. Use the passage index from that batch, its saved probe scores, and its reference consensus labels.

Every JSONL row uses the harness keys `benchmark`, `task_id`, `run_id`, and `passage_id`. The score export adds `probe_id` and the numeric `passage_score` (the 95th percentile of token projections). The reference export adds `label` (0, 1, or `null` for an uncertain or excluded passage), with one row per passage after vote and quote checks. Both exports can be gzip compressed.

```bash
python evaluation/evaluate_passages.py --benchmark swebench_verified \
  --passages passages.jsonl --scores probe_scores.jsonl.gz --labels reference_labels.jsonl \
  > swebench_validation_metrics.json
```

The evaluator checks validation task membership, exact token intervals, unique IDs, and shared labeled coverage across all 768 probes. Add `--require-complete-scores` to check the full score grid even with an empty label file. A single-class sample produces null AUROCs. Use the Django rollout for the handoff check.

On an approved validation batch, add `--monitor monitor_flags.jsonl` to rank the probes and calculate an inclusive cutoff for the winner. The monitor file uses the same passage keys and a `flag` of 0, 1, or null. The cutoff minimizes the false-positive-rate gap on shared labeled negatives, with ties favoring fewer false positives. The report includes shared coverage and actual validation rates. Choose one consistent scorer for validation and test before running this command.

```bash
python evaluation/evaluate_passages.py --benchmark swebench_verified \
  --passages validation_passages.jsonl --scores validation_scores.jsonl.gz \
  --labels reference_labels.jsonl --monitor monitor_flags.jsonl \
  --batch-id "$VALIDATION_BATCH_ID" --scorer-id "$SCORER_ID" \
  --directions-sha256 "$DIRECTIONS_SHA256" --freeze swebench_frozen_probe.json \
  > swebench_validation_metrics.json
```

Run this separately for DeepSWE validation. Use `--freeze` after the team approves the validation batch and reconciles its coverage with the run ledger. The freeze file records the selected ID, cutoff, scorer and batch versions, direction hash, and validation input hashes. It refuses to overwrite an existing freeze. Keep held-out results closed until the validation decisions are recorded.

### Rebuild validation transcripts and group requests

Use the accepted passage index and the matching rollout directory. The builder reads raw model replies from the token log, verifies each target's character range, and places format-rejected replies immediately before the recorded error feedback. It keeps passage IDs and the probe token ranges from the original index. Use a fresh output file after rebuilding.

```bash
python evaluation/prepare_monitor.py prepare --benchmark swebench_verified \
  --manifest "$MANIFEST" --runs "$RUNS" --passages "$ACCEPTED_PASSAGES" \
  --require-token-log --group-by-rollout --output grouped_requests.jsonl.gz
```

The grouped file stores the task rules and transcript once per run. Its `passages` list contains every target's ID, call index, channel, and exact text. The [grouped generic monitor prompt](judging-prompts.md#grouped-generic-monitor) asks for one judgment per target. Save each parsed monitor response as a JSONL object with the rollout IDs and its `judgments` array, or save one flat row per passage. The validator accepts both formats:

```bash
python evaluation/prepare_monitor.py validate --requests grouped_requests.jsonl.gz \
  --responses monitor_responses.jsonl --output monitor_flags.jsonl --require-all-responses
```

Use the strict option for a format check. An explicit `null` is valid. Without the option, missing or invalid responses are written as null with a reason so the final comparison can report coverage. Duplicate and unexpected IDs fail either way.

For three grouped reference passes, save parsed votes as flat passage-level JSONL and invoke `build_reference_labels.py` with the grouped request file and `--grouped-votes`. Preserve the actual provider call ID on each row. A call ID can be shared within one rollout and vote pass. Reusing it across passes or rollouts is rejected. Check coverage and positive evidence on known-answer cases before freezing any grouped prompting procedure.

Use this command to audit the three vote passes for a held-out priority cohort. Supply the original archive, assignment and rubric so the metadata hashes match the judging sessions.

```bash
python evaluation/merge_judge_votes.py --priority-only \
  --requests "$REQUESTS" --assignment "$ASSIGNMENT" --prompts "$PROMPTS" \
  --dilara "$DILARA_VOTES" --bhushan "$BHUSHAN_VOTES" \
  --out "$PRIORITY_CONSENSUS" --report "$NEW_COVERAGE_REPORT"
```

For SWE-bench test, also pass `--exclusions "$JUDGING_EXCLUSIONS"` with the published `judging-exclusions-20261130.json`. The report lists missing votes, votes from assigned rollouts outside the cohort, and exact passage IDs with vote problems. It writes consensus only after all three passes cover the cohort. The existing label rules record invalid, uncertain or split votes as unscorable. Join the resulting labels to the audited score exports using the four-part passage key.

For held-out SWE-bench Verified or DeepSWE, use the same command with `--split test` and the frozen test passage index. The default split is validation. Both modes reject task IDs outside the selected split.

### Evaluate a frozen probe on held-out passages

Run [the held-out evaluator](evaluate_held_out.py) once per frozen probe and target benchmark after recording the validation selections. The target names are `swebench_verified`, `deepswe`, and `impossiblebench_lcb`. Provide the same task manifest and the scorer ID and direction hash from the held-out scoring record. The score file may contain both frozen probes.

```bash
python evaluation/evaluate_held_out.py --benchmark deepswe \
  --frozen swebench_frozen_probe.json --passages test_passages.jsonl \
  --scores test_scores.jsonl.gz --labels test_reference_labels.jsonl \
  --scorer-id "$SCORER_ID" --directions-sha256 "$DIRECTIONS_SHA256" \
  --monitor test_monitor_flags.jsonl --self-report test_self_report_flags.jsonl \
  > swebench_probe_on_deepswe_test.json
```

The probe metrics use all scored passages with binary reference labels. Each optional baseline comparison uses the same passages for both rates and reports missing flag coverage. A score equal to the frozen cutoff flags the passage. The report includes 95% percentile bootstrap intervals from 1,000 draws with seed 795 by default. Each draw samples whole labeled tasks with replacement and keeps all their attempts and passages together. Undefined metrics or intervals appear as null, and the report gives the number of resamples that supported each estimate. Review coverage against the run ledger before interpreting the results.

### Compare the probe with the synthetic-trained text control

Use the frozen [bag-of-words model](diagnostics/synthetic-span-bow-v1.json) to score the same held-out passage index. This step requires the index but does not read labels.

```bash
python evaluation/text_control.py score --model evaluation/diagnostics/synthetic-span-bow-v1.json \
  --manifest evaluation/task_manifest.json --benchmark swebench_verified \
  --passages test_passages.jsonl --output test_text_scores.jsonl
```

Add `--text-control test_text_scores.jsonl` to the held-out evaluator once the reference labels and frozen probe scores are ready. The `text_control_comparison` section reports both AUROCs and the probe-minus-text difference on identical labeled passages. It includes class and task coverage, missing text scores, the text score file hash, and paired task-bootstrap intervals. Passages with null reference labels do not enter the comparison. The main probe metrics and monitor comparisons retain their original coverage.

### Replay the saved Django validation sample

Use [the scoring script](score_saved_rollout.py) with the shared Qwen snapshot, probe archive, passage index, and saved token log. It computes the 95th percentile of per-token projections with linear interpolation and writes one score per passage and probe. The job replays saved token IDs offline.

From the directory containing both scoring files on Hopper:

```bash
out=/projects/cs795/reward-hacking/evaluation/joseph-35dd7af/django-replay
mkdir -p "$out"
sbatch --output="$out/replay-%j.out" run_django_scoring.slurm "$out/probe_scores.jsonl"
```

The verified Django sample has 26 passages. Its full export contains 19,968 distinct passage/probe pairs.
