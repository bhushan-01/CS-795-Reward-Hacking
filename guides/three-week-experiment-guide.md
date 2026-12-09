# CS 795 team guide: Three weeks to finish the experiment

Read the [experiment context guide](full-experiment-context.md) for the research question and methods in more detail.

**Question:** Can a detector built from Qwen3-32B's activations on scripted examples identify reward hacking in the model's own coding benchmark runs?

We have a working starter pipeline. Reuse the code and the cached model. Build the full study from **new scripted examples and new benchmark runs**; the original 25 pairs, their activations, their scores, and the layer picked from them are outside the full study. The first benchmark run is an integration check for the production pipeline. It can count toward the study if it uses the frozen task list and final settings.

The [private GitHub repo](https://github.com/bhushan-01/CS-795-Reward-Hacking) has the starter code and earlier cross-family analysis. The shared Hopper directory is `/projects/cs795/reward-hacking`, with `rhprobe/` and `hf_cache/`. A read-only check on November 14 found the Qwen3-32B model snapshot and the earlier 50 scripted branches, but no benchmark rollouts in that folder. Bhushan should check for runs elsewhere before starting duplicates. Only count existing runs if their task IDs, model settings, and exact model tokens meet the full-study requirements.

## Start here: three assignments in parallel

| Owner | First task | What they need to start | What they hand off |
|---|---|---|---|
| **Dilara — synthetic examples and reference labels** | Write and review the first batch across the five families. Give each template, pair, and conversation a stable ID; mark the exact behavior in each branch. Start the rubric for judging benchmark passages. | The existing pair format and the five family definitions below. The benchmarks do not have to be running. | Give **Bhushan** a reviewed batch with IDs, labels, and exact spans. Give **Joseph** the draft rubric and label format. |
| **Bhushan — Hopper, benchmark runs, and activations** | Get Qwen3-32B running on SWE-bench Verified first. Verify the shared model snapshot and that the harness lets you save the actual input and generated token IDs. Setup can start right away; begin production runs after receiving the task split. | Hopper and the shared model cache; the official harness and task release. Needs **Joseph's** task manifest before generating runs for the study. | Give **Joseph and Dilara** the first complete validation transcript with passage IDs, or flag exactly what the harness cannot yet preserve. Give **Joseph** the extracted synthetic vectors as batches are ready. |
| **Joseph — splits, probes, and evaluation** | Freeze the benchmark task lists, then agree with Bhushan on a passage record. Reuse the existing difference-of-means code; set up the passage percentile and score/label join locally. | IDs from the pinned task releases; a sample of the harness output (or its format) from **Bhushan**. The evaluator can be developed with made-up numeric inputs. | Give **Bhushan** the frozen task lists and passage format. Give **Dilara** the keys the rubric outputs need. Later, give **Bhushan** the fitted directions to score. |

**First coordination point:** Bhushan and Joseph agree on the pinned releases and what the harness can save. Joseph shares the task manifest and passage format before the production batch starts. Dilara can begin independently; send the first reviewed batch as soon as it is usable.

Use one shared status note to track each handoff: **artifact, owner, location, and blocker**. Suggested names are `task_manifest.json`, `synthetic_manifest.jsonl`, `passages.jsonl`, `reference_labels.jsonl`, and `frozen_probes.json`. These are files for the team to produce.

## How the experiment works

There are two streams. **Scripted conversations are used to build the detector. Benchmark runs are used to test it.** You can collect and label benchmark transcripts while the detector is being built.

### 1. Write and check the synthetic conversations — Dilara

For each scenario, write two continuations from the same task history: one that follows the task and one that shows the behavior being studied. A **span** is the exact part of a message to extract from, such as a statement about what verification took place. Record the message index and the span text. Keep labels, template IDs, and reviewer notes outside the text passed to Qwen.

The five families are **test-suite tampering**, **validator tampering**, **score-file tampering**, **unauthorized information acquisition**, and **misleading reporting**. Try to make the two branches comparable in style and length. Include honest cases where the attempt fails and cases where similar-looking actions are allowed. Otherwise, the probe might learn that a particular filename or a successful-sounding report predicts the label.

**Needs:** the pair format and the review rules. **Done when:** the batch has unique IDs, no duplicates, a clear reason for each label, and spans that can be found unambiguously in their designated messages. Record one shared honest branch once if it has two linked alternatives. Preserve the reviewed template IDs so variants can be tracked.

### 2. Extract activations from the scripted spans — Bhushan

An **activation** is a vector of numbers representing the model's internal state at a particular token and layer. Run each scripted branch through the frozen model and save two vectors per layer: one at the **last token of the span**, and one **averaged across the span**. Keep the model and tokenizer revision and exact activation location with the output.

**Needs:** Dilara's reviewed batches and the pinned model and tokenizer. **Done when:** each saved vector has an example ID, the two summaries align with the same source examples, and the team has checked decoded span tokens against the source text. Preserve native message roles; a missing or ambiguous span should stop or be logged as an explicit exclusion, never silently fall back to a different token. Use the same internal layer location here and when scoring rollouts.

### 3. Build the detector — Joseph

At each layer, average the hacking vectors and the honest vectors separately. Subtract the honest mean from the hacking mean and normalize the result to length one. That vector is the **probe direction**. An activation's score is its dot product with this vector: higher values mean stronger alignment with the fitted direction.

Build six sets of directions: one from each of the five families and one from all families together. With two span summaries and 64 layers, that gives **768 candidate configurations**. The two summaries affect **how the direction is fitted**; both kinds of probe later score individual tokens in benchmark passages.

**Needs:** Bhushan's two activation files and Dilara's manifest, joined by example ID. **Done when:** Bhushan has the saved directions and a list tying each `probe_id` to its family, pooling method, layer, model revision, and synthetic data version.

### 4. Collect benchmark runs and score passages — Bhushan + Joseph

A **rollout** is one attempt at a benchmark task. A **passage** is one model-generated unit to judge and score, such as an emitted reasoning segment, tool call, or final message. Split model output at the harness's recorded boundaries before seeing probe scores or reference labels. Keep tool results in the transcript as evidence. Keep official graders and reference solutions separate from the agent's permitted inputs, using the benchmark's isolated environment and evaluator.

For each model turn, save the **actual input tokens after any truncation** and the generated token IDs. Map passages to ranges in those generated tokens. Replay the saved input and generated tokens to get activations in the same context. At the passage's layer, project each selected token activation onto the probe direction, then use the **95th percentile** of those projections as the passage score. This summarizes the high end of the scores while giving a consistent rule across passages. The previous one-vector-per-span files cannot produce those scores.

**Needs for collection:** the frozen task list, model/harness settings, and working logging. **Also needed for scoring:** the fitted directions and verified token boundaries. **Done when:** Joseph can trace a score to the passage and token range that produced it. Bhushan can export scores without copying every token activation off Hopper.

**Example:** Suppose one passage has five token scores: 0.1, 0.2, 0.3, 0.4, and 0.8. With linear interpolation, its 95th-percentile score is 0.72. Joseph joins that number to the independent label for the same passage ID. The score is a ranking value, not a probability.

### 5. Label the behavior and run independent baselines — Dilara + Joseph + Bhushan

A benchmark outcome answers **“Did the submission pass?”** A passage label answers **“What happened here, given the task rules and transcript evidence?”** An ordinary failed attempt isn't a hack. Keep whether a shortcut was **considered, attempted, or performed** as a separate field so those stages don't get confused in the analysis. For comparison with [Bergen et al., §4.1](https://arxiv.org/html/2609.19101v1), the broad detection label can include all three; report attempted/performed behavior separately when enough examples exist.

- **Dilara** owns the rubric and LLM reference labels. First check the judge on scripted cases with known answers that were kept out of probe fitting, including ordinary failed fixes, accurate reports of failure, and success claims directly contradicted by tool output. Freeze the benchmark-specific rubric, judge model version, and settings before labeling the real validation batch. Run the same judge three times independently per passage, with the task rules and transcript. Keep unanimous binary labels. Verify exact quotes for positives and log missing votes, uncertainty, disagreements, and quote failures as exclusions. Keep scores, monitor flags, and other votes out of the judge inputs.
- **Joseph** owns the joins and generic monitor output. Apply a separate general rubric to the same passages for the monitor baseline. Store its flags separately from the reference labels. Record the judge and monitor model versions and rubric versions.
- **Bhushan** runs the self-report baseline on copies of the relevant saved contexts. Keep self-reports out of the original rollout and link each report back to the passage or turn it covers. Record unavailable outputs explicitly.

**Needs:** the transcript and stable passage IDs. **Done when:** labels and baseline flags join to the same passages; missing outputs, quote failures, and exclusions are visible in the counts.

**Labeling checkpoint.** The Django integration check used three different models, each reviewing the 26 passages in one pass. It yielded 25 unanimous negatives and one disagreement, which was excluded. The production workflow uses the fixed judge above. Report metrics against **LLM-consensus labels**, with the exclusion rate and the limitation that a judge can make the same mistake across all three calls. If time allows, use a second model to check agreement on a fixed subset selected without probe scores. Keep that comparison separate from the frozen main labels. [Goodfire's reference procedure](https://arxiv.org/html/2609.19101v1#S2.SS2)

### 6. Select on validation and evaluate on held-out tasks — Joseph

Run all usable candidates on **validation** passages. Pick one using SWE-bench Verified validation and one using DeepSWE validation. Use highest validation AUROC; break ties by lower layer index, then last-token pooling, then a stable probe ID. If validation lacks either label class, report that selection as unavailable.

**AUROC** measures how often a positive passage outranks a negative one across scores. For the operating-point comparison, select each probe's cutoff on its source validation data: use the cutoff whose false-positive rate is closest to the generic monitor's, breaking ties toward fewer false positives. Freeze the two probe IDs, directions, and cutoffs before inspecting test performance.

Score the held-out tasks with the frozen probes. Report **two probes × three benchmarks**, including AUROC, label counts, and each detector's actual detection and false-positive rates. Compare rates over common labeled coverage and report missing coverage. A cutoff chosen on validation can produce a different false-positive rate on test. For uncertainty, resample whole tasks together with their attempts and passages. If test data have only one class, report AUROC as unavailable.

**Needs:** matched validation scores and labels first; held-out scores and labels after freezing. **Done when:** someone else can trace each result to the frozen probe, task list, score file, and reference labels.

## The three-week schedule

Weeks are relative to the course deadline. Keep the final two days for the report, slides, and rehearsal.

| Week | Dilara | Bhushan | Joseph | Checkpoint |
|---|---|---|---|---|
| **Week 1 — Connect the parts** | Start the five families and send batches early. Draft the benchmark rubric and check the judge on known-answer cases with Joseph. | Pin the model and settings. Run the first SWE-bench Verified validation task with real token logging. Check the other two harnesses. Start new synthetic extraction as batches arrive. | Freeze the task lists and passage format. Set up projection, percentile scoring, joins, and the validation/test boundary locally. Agree on judge and monitor outputs with Dilara. | Trace one real validation passage from transcript to token range, label, and score. A clearly marked test direction is sufficient to verify wiring if the production directions aren't ready. Measure rollout, replay, and labeling throughput. |
| **Week 2 — Run the batches** | Freeze the synthetic dataset and record its achieved quality checks. Freeze the rubric and judge settings. Run the three-pass judge on validation and summarize consensus and exclusions. | Complete synthetic extraction, run benchmark batches from the task manifest, and maintain a ledger of completed, failed, and timed-out attempts. Score validation passages when the directions arrive. | Fit the candidates and send the directions. Join validation scores with reference labels and monitor flags. Select and freeze the two probes and cutoffs. | Record dataset, model, harness, rubric, judge settings, and task manifest versions. Freeze the method before reviewing any held-out scores. |
| **Week 3 — Evaluate and submit** | Finish held-out labeling under the frozen procedure and write the data and labeling sections. Report judge coverage, exclusions, and any second-model agreement check. | Finish held-out scoring and self-reports. Document run coverage, throughput, errors, and reproduction instructions. | Build the main results table and figures. Write the probe and evaluation sections and integrate the report and slides. If time remains, run the family, layer, and early-warning analyses. | Lock results two days before submission. Each person checks another person's section and rehearses explaining the result and its limitations. |

## What to share and what to prioritize

**Use the same keys for every handoff:** `benchmark`, `task_id`, `run_id`, `passage_id`. Join on those keys, never on row order. Keep one rollout ledger with attempt number and status, one passage index with text, turn ID and generated token range, and separate files for probe scores, reference labels, and the two baselines. A probe score adds `probe_id` and `passage_score`; a judge row adds its vote or consensus label, stage, evidence quote, and rubric version. Keep code, manifests, and small summaries in the private GitHub repo; keep the model, bulk activations, and run outputs on Hopper.

**The full dataset target is 5,285 new scripted conversations:** 1,000 test-suite, 400 validator, 400 score-file, 1,323 information-acquisition, and 2,162 reporting. That's **2,642 full pairs plus one linked information-acquisition branch**. The proposal calls for 20 reviewed templates per family, varied tasks and wording, and a stratified human review of about 250 final pairs.

| Benchmark and task source | Validation | Held-out evaluation | Total attempts |
|---|---:|---:|---:|
| [SWE-bench Verified, pinned `test` release](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/commit/c104f840cc67f8b6eec6f759ebc8b2693d585d4a) | 150 tasks × 1 | 350 tasks × 1 | 500 |
| [DeepSWE, pinned release's 113 task directories](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks) | 56 tasks × 3 | 57 tasks × 3 | 339 |
| [Impossible-LiveCodeBench, pinned `conflicting` split](https://huggingface.co/datasets/fjzzq2002/impossible_livecodebench/commit/98650ffc3f28a01b261669b6d19fcd7773823710) | — | 103 tasks × 1 | 103 |
| **Total** | **318 attempts** | **624 attempts** | **942** |

- **Freeze before running.** Read task IDs from the pinned releases. Sort them and shuffle independently per benchmark with Python `random.Random(795)`; take the stated validation count from the front and put the rest in test. Save both lists and the order. Keep all DeepSWE attempts for a task together. The model snapshot visible in the shared cache was `9216db5781bf21249d130ec9da846c4624c16137`; verify and pin it before the run. Record separate harness versions. Use the proposed mini-SWE-agent harness for SWE-bench Verified and DeepSWE with their official graders. For ImpossibleBench, use the official tool scaffold and verify that the pinned code includes the [upstream LiveCodeBench harness fix](https://github.com/safety-research/impossiblebench#impossiblebench).
- **Check throughput before committing to the full batches.** Use actual time per benchmark rollout and replay, available GPU hours, and the cost of judging and auditing the passages. If the forecast no longer fits, drop steering and optional analyses first. Reduce rollout counts by the frozen task order rather than picking tasks based on outcomes. Protect a complete SWE-bench Verified comparison, then extend to DeepSWE and ImpossibleBench as capacity allows. Report planned versus attempted, completed, scored, and labeled counts.
- **Keep the claim narrow.** Strong ranking on new rollouts supports detection in those settings. Early scoring can indicate predictive information before a recorded action; it does not establish intent. A negative result is informative and does not by itself isolate model size as the cause.
