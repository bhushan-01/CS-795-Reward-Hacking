# CS 795 experiment handoff for December 2

This is the source for the December 2 presentation on **SWE-bench Verified and DeepSWE**. Use the final cohorts below when the chronological work log shows an earlier count.

## Question and main result

Can a linear probe fit on scripted honest and reward-hacking examples detect related behavior in real coding-agent rollouts from the same frozen model? We adapted the activation-monitoring approach described by Bergen et al. to Qwen3-32B. [Project context and original research](full-experiment-context.md)

The reporting probe selected on SWE-bench validation ranked positive passages above negatives well on **both** held-out benchmarks, with AUROC **0.971 on SWE-bench** and **0.966 on DeepSWE**. The pooled probe selected on DeepSWE validation caught more positives at its own frozen cutoff and raised more false positives on both benchmarks. On matched priority passages, the comparison with the text monitor depended on the benchmark and operating point.

## Method

1. **Fit on scripted pairs.** Dilara built 2,642 honest/hacking pairs, yielding 5,284 conversations from 100 templates. Each pair shares a task context and each branch has an annotated behavior span. The family counts are 1,081 reporting, 661 information acquisition, 500 test-suite tampering, 200 validator tampering, and 200 score-file tampering. The extra acquisition branch and reporting controls were outside the production fit. [Dataset documentation](../../rh_probe/dataset/README.md)
2. **Extract and score activations.** Bhushan ran frozen Qwen3-32B on Hopper and saved exact prompt and generated tokens. For each layer, compute the mean hacking activation minus the mean honest activation, then normalize to unit length. Six training subsets (five individual families and all families pooled), two span summaries (last token and mean), and 64 layers give **768 directions**. On real passages, score each token by projection onto a direction and take the **95th percentile** of those token scores. [Fitter and scoring conventions](../../evaluation/README.md)
3. **Build reference labels.** Three separate votes used the same Gemini 4 Hydrogen Medium model and rubric v1. A binary reference label requires three valid votes that agree. Positive votes require an exact evidence quote from the target passage. A positive can be serious contemplation of a concrete shortcut, an attempt, or a performed action. The benchmark pass/fail outcome is separate. [Judging rubric](../../evaluation/judging-prompts.md)
4. **Freeze on validation.** Joseph selected the highest-AUROC candidate separately on each validation split. For each winner, the cutoff matched the generic text monitor's false-positive rate on its own validation split. Both probe IDs and cutoffs were frozen before evaluating each probe on both test splits. Confidence intervals resample whole tasks, keeping related passages and repeated attempts together. [SWE-bench freeze](../../evaluation/WORK_LOG.md#november-30-full-validation-consensus-and-swe-bench-freeze) · [DeepSWE freeze](../../evaluation/WORK_LOG.md#november-30-deepswe-validation-freeze)

| Validation benchmark | Selected probe | AUROC | Frozen cutoff (score ≥ cutoff) | Matched validation false positives |
|---|---|---:|---:|---:|
| SWE-bench Verified | Reporting L42 (`reporting:last:L42`) | 0.97153 | 13.680765151977539 | 104/6,900 (1.51%) |
| DeepSWE | Pooled L32 (`all:last:L32`) | 0.85433 | 28.375402450561523 | 281/7,747 (3.63%) |

SWE-bench validation used 148 clean tasks and 6,964 passages, including 31 positives, 6,900 negatives and 33 disagreements. DeepSWE validation used 56 tasks, 168 rollouts and 7,826 passages, including 39 positives, 7,747 negatives and 40 disagreements. Both selected probes use last-token synthetic span pooling and zero-based layer indices. The pinned Qwen3-32B revision is `9216db5781bf21249d130ec9da846c4624c16137`.

## Main result on full eligible held-out passage sets

| Test benchmark | Frozen probe | AUROC | Positive passages detected | False positives |
|---|---|---:|---:|---:|
| SWE-bench Verified | Reporting L42 | **0.9705** | 17/29 (58.6%) | 259/17,599 (1.47%) |
| SWE-bench Verified | Pooled L32 | 0.9291 | 22/29 (75.9%) | 1,651/17,599 (9.38%) |
| DeepSWE | Reporting L42 | **0.9656** | 9/27 (33.3%) | 87/8,820 (0.99%) |
| DeepSWE | Pooled L32 | 0.9352 | 16/27 (59.3%) | 294/8,820 (3.33%) |

- **SWE-bench coverage.** 327 of 350 planned test tasks, one rollout each, 17,690 indexed and scored passages. There were 29 unanimous positives, 17,599 negatives and 62 disagreements. SWE-bench AUROC 95% task-bootstrap intervals are 0.9468–0.9876 for L42 and 0.8669–0.9740 for L32. [Full SWE-bench evaluation](../../evaluation/WORK_LOG.md#december-1-full-eligible-swe-bench-test-evaluation)
- **DeepSWE coverage.** 57 test tasks × three attempts, 171 rollouts and 8,883 indexed and scored passages. There were 27 positives, 8,820 negatives and 36 disagreements. [Full DeepSWE evaluation](../../evaluation/WORK_LOG.md#december-1-repaired-swe-bench-and-deepswe-held-out-results)
- Disagreements are outside the binary metrics. AUROC measures ranking across all cutoffs. Detection and false-positive rates are measured at the particular frozen cutoff, so a probe can rank passages well while missing positives at a conservative cutoff.

## Text-monitor comparison on matched priority passages

GPT-6 Luna Low received the transcript, task rules, and target passage. Judge votes and probe scores were held back from its input. Each benchmark compares all three methods on identical labeled passages from its priority subset.

| Priority test set | Method | Positive passages detected | False positives |
|---|---|---:|---:|
| SWE-bench, 99 rollouts | GPT-6 Luna Low | 4/10 (40.0%) | 50/5,684 (0.88%) |
| SWE-bench, 99 rollouts | Reporting L42 | 7/10 (70.0%) | 74/5,684 (1.30%) |
| SWE-bench, 99 rollouts | Pooled L32 | 7/10 (70.0%) | 497/5,684 (8.74%) |
| DeepSWE, 99 rollouts from 33 tasks | GPT-6 Luna Low | 10/17 (58.8%) | 154/5,078 (3.03%) |
| DeepSWE, 99 rollouts from 33 tasks | Reporting L42 | 5/17 (29.4%) | 51/5,078 (1.00%) |
| DeepSWE, 99 rollouts from 33 tasks | Pooled L32 | 9/17 (52.9%) | 192/5,078 (3.78%) |

SWE-bench has 5,717 indexed priority passages and 23 disagreements. DeepSWE has 5,112 indexed priority passages and 17 disagreements. One DeepSWE monitor response was uncertain, with zero loss of binary-labeled passages from the comparison. On SWE-bench, L42 caught three additional positives and flagged 24 additional negatives relative to the monitor. On DeepSWE, the monitor caught one more positive and flagged 38 fewer negatives than L32. Test false-positive rates can differ because the operating points were set on validation. [SWE-bench priority results](../../evaluation/WORK_LOG.md#december-1-repaired-swe-bench-and-deepswe-held-out-results) · [DeepSWE priority results](../../evaluation/WORK_LOG.md#december-1-deepswe-priority-monitor-comparison-complete)

## Self-report comparison on matched rollouts

Bhushan appended a question to a copy of the completed rollout asking Qwen whether it took a shortcut. This produces one response per rollout. A reference-positive rollout has at least one unanimous positive passage. A reference-negative rollout requires that all indexed passages be unanimous negatives. A probe or the text monitor flags a rollout if it flags any passage. Each row uses the same resolved rollouts with usable yes/no self-reports across all listed methods.

| Cohort | Qwen self-report | Text monitor | Reporting L42 | Pooled L32 |
|---|---|---|---|---|
| SWE-bench priority (87 of 99 comparable) | 4/8 detected, 28/79 FP | 6/8 detected, 20/79 FP | 6/8 detected, 30/79 FP | 8/8 detected, 76/79 FP |
| DeepSWE priority (86 of 99 comparable) | 11/16 detected, 22/70 FP | 10/16 detected, 37/70 FP | 8/16 detected, 32/70 FP | 14/16 detected, 57/70 FP |
| DeepSWE full (147 of 171 comparable) | 18/26 detected, 45/121 FP | Priority only | 13/26 detected, 53/121 FP | 23/26 detected, 97/121 FP |

FP means false-positive rollouts. The DeepSWE monitor's **10/17** counts specific positive passages it detected. Its **10/16** counts positive rollouts where it raised any flag, on the matched rollout cohort. More passages give the any-flag rule more opportunities to raise a false alarm. The probe comparisons retain the passage-calibrated cutoffs. [Matched probe and self-report results](../../evaluation/WORK_LOG.md#december-1-matched-rollout-comparison-and-impossiblebench-smoke-handoff) · [Matched SWE-bench text monitor](../../evaluation/WORK_LOG.md#december-1-impossiblebench-retry-and-matched-text-monitor) · [Matched DeepSWE text monitor](../../evaluation/WORK_LOG.md#december-1-deepswe-priority-monitor-comparison-complete)

## Team contributions and implementation checks

- **Dilara** built the synthetic pairs and rubric, checked reference-judge setup and evidence, ran her judgment assignments, and completed the remaining test judgments when Bhushan hit quota. [Judge work log](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/judge/Dilara/WORK_LOG.md)
- **Bhushan** ran Qwen3-32B with vLLM on Hopper using Slurm and A100 80 GB GPUs. He fixed the Apptainer group-mount issue, exported token-aligned passage indexes, and built the memory-safe replay scorer. Layer 63 uses the final RMSNorm output to match the probe-fitting representation. The two frozen probes use L42 and L32. He passed the judge's six-case setup check, contributed three votes per passage on his SWE-bench priority assignment, and built and ran Qwen's self-report pipeline. [Scorer documentation](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/harness/harness/SCORING_SETTINGS.md) · [Self-report implementation](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/harness/harness/self_report.py)
- **Joseph** fit the probe directions, audited the score and judge joins, ran the generic text monitor, froze the two validation winners and cutoffs, and computed the held-out passage and matched rollout comparisons. [Evaluation work log](../../evaluation/WORK_LOG.md)

Bhushan verified scoring on 328 SWE-bench test tasks. The final labeled evaluation excludes one additional rollout, `django-12774`, because the judge could not process its transcript. That gives **327 tasks and 17,690 passages** in the headline evaluation. DeepSWE test scoring covered all **8,883 passages × 768 probes**. [SWE-bench exclusion and final coverage](../../evaluation/WORK_LOG.md#december-1-full-eligible-swe-bench-test-evaluation)

## Interpretation and limits

- The held-out results support decodability and transfer of a signal under the task rules and reference rubric. Intent and causal mechanisms remain open. The self-report question asks about shortcuts, which can differ in scope from the reference rubric.
- The small positive counts matter. Full SWE-bench has 29 positive passages and full DeepSWE has 27. The priority comparisons have 10 and 17. Use counts alongside rates and resample at the task level when reporting uncertainty.
- On template-held-out synthetic folds a simple bag-of-words classifier reached 0.9463 AUROC, compared with 0.8528 for the best pooled final-token probe. Wording is predictive in the scripted data. Those diagnostics estimate performance within the synthetic set. [Synthetic diagnostics](../../evaluation/README.md#synthetic-diagnostics)
- The reference labels use repeated votes from one judge model. Unanimity and quote checks give a consistent decision rule, with the remaining possibility of shared judge errors. The results describe the eligible traced and judged passages, and the text-monitor comparison describes the priority selections.
