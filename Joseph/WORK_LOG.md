# CS 795 work log

This is the running record of Joseph's project work. Future entries should distinguish completed work, checks, draft decisions, and unresolved dependencies.

## November 28–29, 2026

### SWE-bench validation input audit

- Reconstructed shared judge and monitor requests from the exact model token logs, including unparsed replies. The immutable grouped archive is `grouped_requests_79a2ecc.jsonl.gz`, SHA-256 `390883e57e391dde504ce46930c3a9fb15eaef251103731bb37cda9f584a1f48`.
- Reconciled 148 clean tasks and 6,964 passages. The two excluded runs, `pydata__xarray-4687` and `scikit-learn__scikit-learn-11310`, had conflicting passage IDs following restarts.
- Audited 5,348,352 exactly joined clean score rows for 768 normalized Qwen3-32B probe directions. Production row-generating jobs 3980593 and 4032571 both started after the Layer 63 RMSNorm correction in `fdfa691`. The earlier job failed before loading its passage index.
- Staged the clean score grid and monitor flags on Hopper. CPU job 4037970 verified the scoring and monitor joins using an empty reference-label file. Selection remains pending the production reference labels.
- [Hopper staged inputs and preflight log](https://ondemand.orc.gmu.edu/pun/sys/dashboard/files/fs//projects/cs795/reward-hacking/evaluation/joseph-35dd7af/swebench-monitor-clean-148/validation-ready-20261129)

### Generic monitor

- Ran GPT-6 Luna Low using one fresh signed-in Codex CLI session per request, with a fixed generic monitor prompt, read-only sessions and tool-activity checks. Reused validated sample records and split oversized target groups while retaining full transcript and rules. Reconciled invalid or missing target outputs and validated the final passage keys and positive quotes.
- All 6,964 passages have a binary flag. There are 118 flags and 6,846 unflagged passages. Production usage moved from 26% to 60% of the five-hour window and from 48% to 53% of the weekly allowance. No API key was used. The canonical monitor flag file SHA-256 is `7d52a7f9d86a87f0067b9c39dcc49b614330ab94ba6ce98339a797d64805e35c`.

### Methodology and handoff audit

- Verified disjoint validation and test task lists, checked reference-label and score join code, and independently exercised tied AUROC, matched cutoff selection, held-out metrics and task-level bootstrap with fixtures.
- Found 331 of 350 SWE-bench test tasks on Hopper with both a trajectory and token log. DeepSWE had all 168 validation and 171 test artifact pairs. Clean test indexes and production reference labels remained unverified at the time of review.
- Enabled `--split test` in the shared request builder and verified validation and test task membership on fixtures. Updated the reference-label instructions to describe the current LLM consensus procedure. The synthetic fit used 2,642 pairs, with documented human approval for 24 pairs at the original dataset release.

### Draft reference judge assignment

- Split the canonical restored archive into 74 complete SWE-bench validation rollouts and 3,482 passages per account. Original serialized input sizes per vote are 12,516,818 bytes for Dilara and 12,516,862 bytes for Bhushan. Both estimates are about 30.5M tokens for three votes, scaled from Dilara's 61M planning estimate using request bytes and passage counts as cost proxies.
- Verified each original request appears in exactly one partition with byte-identical payload and original ordering within the shard. This is a draft handoff. Confirm remaining per-account quota and reserve capacity for held-out judging before the full validation run.
- [Assignment manifest](diagnostics/judge-assignment-validation.csv) and [archive checksums](diagnostics/judge-assignment-validation.json).


### Synthetic-trained text control

- Fit binary-unigram logistic regression (`min_df=2`, LIBLINEAR, `C=1`, seed 795) to all 5,284 marked spans. The input pair-set digest is `06bdc406b9f4334f8eb061687995c32860be2627c457bda51b6a4e92c29a0031`. The model has 1,305 coefficients, and its portable JSON SHA-256 is `7d1d7ff58169abefdf6fe3b8f2e34ef5ccb66a338594b5de6f015186d1d8bb48`.
- Reproduced mean synthetic template-held-out AUROC of 0.946316. Verified exported weights against all 5,284 scikit-learn decision scores, with maximum absolute error below 8e-15. The scoring command accepted a held-out fixture and rejected a validation fixture.
- [Fitted model and settings](diagnostics/synthetic-span-bow-v1.json) and [scoring CLI](text_control.py). Apply the frozen weights to exact held-out passage text and compare AUROC on the same consensus-labeled rows as the probe. Actual benchmark scoring and AUROC remain pending the clean held-out index and reference labels.

### Held-out probe versus text control

- Added `--text-control` to the held-out evaluator. It joins exact passages by benchmark, task, run and passage IDs. The comparison reports both AUROCs on the same binary-labeled rows, the signed probe-minus-text gap, coverage for each label class, and paired whole-task confidence intervals. The text score file hash is included for reproducibility.
- Verified the CLI on a hand-checkable fixture. Shared probe AUROC was 1.00, text AUROC was 0.25, and the gap was +0.75 with the expected task-bootstrap interval. Checked missing text scores, null reference labels, duplicate and off-index rows, mixed model IDs, nonnumeric scores, and one-class bootstrap resamples. The original held-out report matched the report with the optional comparison removed.
- Real comparison remains pending the cleaned held-out index, frozen probe scores and reference labels. This work did not use real held-out results.

### Reference judge integration check

- Reviewed Dilara's judge branch at `5fa6b28` and independently ran the full offline test script against the evaluation-branch rubric and label builder. It exited successfully. Checks covered assignment filtering, grouped-vote compatibility, transcript-part acknowledgements, missing turns, rejected tool or model sessions, and quota-stop/resume behavior.
- The offline suite uses fake clients and sessions. Dilara reported completing Vote 1 for her 3,482 passages on the live Antigravity workflow. Production consensus and the remaining vote passes are pending. Joseph's live model access and quota were not verified, and no live judging or three-person assignments were started for this check.

### Judge vote intake for the presentation

- Added an offline merge tool for the current Dilara/Bhushan SWE-bench validation assignment. It checks each shard against the exact archive, assignment and rubric hashes, confirms a common Antigravity model/settings, rejects duplicate or out-of-assignment keys and reused session IDs, and reports missing votes by person and pass.
- The tool emits an interim coverage report while files are incomplete. Once all three votes are present, it calls the existing consensus builder, preserving its unanimity and quote checks. Verified partial and complete fixtures, duplicate rejection, and rejection of settings drift. No live judge calls were used for these checks.
