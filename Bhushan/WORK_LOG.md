# CS 795 Reward-Hacking Probe — Work Log (Bhushan)

_Last updated: 2026-11-30_

**My role:** model execution, activation extraction, rollouts, and 768-probe scoring on the GMU Hopper cluster, plus running an assigned share of the reference-judge labeling.

## Project goals
- **Dec 2 presentation:** replicate internal-representations reward-hacking detection on Qwen3-32B at smaller scale; report the validation result.
- **Dec 9 report:** held-out test generalization + full write-up.

## Status at a glance
- **Dec 2 validation result: DONE.** Frozen probe = layer-42 reporting; SWE-bench validation AUROC 0.972; at 1.51% false-positive rate it catches 19/31 hacking passages vs 8/31 for the monitor.
- **Held-out test evaluation: in progress** (scoring + judging running now).

## My part (Bhushan)

### Done
- Set up the agent harness on Hopper: vLLM serving frozen Qwen3-32B, slurm batch jobs, Apptainer, offline HF cache.
- Found and fixed the Apptainer /groups mount bug that made all 150 validation rollouts unusable (every command exited 255); re-ran clean.
- Ran 150 clean SWE-bench validation rollouts.
- Built the probe-scoring pipeline (score_passages_full.py): replays each call's tokens through the frozen model, reads activations via forward hooks (memory-safe, one layer at a time), projects onto the 768 probe directions, takes the 95th percentile per passage; resumable with an out-of-range guard. Commit 09bd41f.
- Merged Joseph's Layer-63 fix (final-layer probes read post-final-norm).
- Scored all 768 probes on the 6,964 SWE-bench validation passages; verified complete (0 missing, 0 duplicate).
- Built the clean held-out passage indexes:
  - SWE-bench test: 18,373 passages, 332 of 350 frozen tasks (18 excluded for missing trajectory/token log), all exact alignment.
  - DeepSWE validation: 7,826 passages, all exact.
- Stood up the reference-judge pipeline on my own machine: installed the Antigravity CLI (agy), signed into my student Google AI Pro, passed the 6/6 known-answer check with gemini-4-hydrogen-medium, rubric v1.

### Doing now (three jobs in parallel)
- DeepSWE validation 768-probe scores: Hopper job 4215702 → heldout/deepswe_validation/probe_scores.jsonl (re-submitted after the first run misfired on default paths).
- SWE-bench test 768-probe scores: Hopper job 4215765 → heldout/swebench_test/probe_scores.jsonl (all 768, includes the frozen layer-42 probe).
- SWE-bench test reference judging, my 40% share: running on my machine, priority-100 rollouts first (all 3 votes), then the rest; resumes on quota.

### Remaining
- Finish both scoring jobs; send Joseph the paths + row counts.
- Finish my 40% of the test judging; upload vote files + meta + raw logs to the test half_b folder as each pass completes.
- Dec 2: present the execution + scoring section.
- Dec 9: write my sections of the report.

## Team parts

### Dilara (data / infrastructure / judge)
- **Done:** DeepSWE rollouts; Luna monitor; SWE-bench validation judging both halves; DeepSWE validation judging both halves; uploaded judge_requests + vote files.
- **Doing:** SWE-bench test judging, 60% share.
- **Remaining:** finish test judging 60%; her report sections.

### Joseph (methods / evaluation)
- **Done:** fit all 768 probe candidates; found + fixed the Layer-63 bulk-scorer issue; merged all four validation vote folders; froze the SWE-bench probe (layer-42 reporting, AUROC 0.972); built the held-out transcript builder; prepared the SWE-bench test judge bundle (328 tasks, 17,877 passages, 4 runs excluded); ImpossibleBench setup (one-task retry passed).
- **Doing:** reconciling the frozen probe's scores to the test index; ImpossibleBench full batch (pending submission).
- **Remaining:** merge test judge votes + compute held-out test metrics (the key generalization result); optional second probe on DeepSWE; bag-of-words baseline; his report sections.
