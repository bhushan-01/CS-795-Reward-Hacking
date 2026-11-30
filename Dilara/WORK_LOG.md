# CS 795 work log

**Owner:** Dilara

**Team deadline:** December 2, 2026

**Snapshot updated:** November 30, 2026, 17:00, from the local vote files, the Hopper line counts checked after upload, and the team updates linked in the Source columns.

## Doing now

| Task | Status | Next observable milestone | Source |
|---|---|---|---|
| SWE-bench test, assignment `dilara`, `priority_100=1` (60 rollouts, 3,538 passages), vote 1 | Stopped on quota at 15:05 with 3,277 saved. One priority rollout, `swebench_verified__django__django-12774__a1` (187 passages), has a 71.7M-character transcript (next largest in the archive: 0.8M); its two attempts used about 1.26B tokens, saved nothing and exhausted both judging accounts (one until about Dec 6, 12:40). It is held out of the run pending Joseph's decision. The other 59 priority rollouts (3,351 passages) have 3,277 vote-1 rows; 74 remain, then votes 2 and 3. Resumes when quota is available (next about 18:55). Each finished pass goes to `/projects/cs795/reward-hacking/evaluation/judge_votes/swebench_test/dilara/`. If the Antigravity quota runs out, the run stops cleanly and resumes after the reset time given in the quota error, so a pass can arrive up to about 5 hours later. | Vote 1 complete with 3,538 saved and 0 missing, then uploaded for intake. All three priority votes are expected the same day unless a quota pause intervenes. | [SWE-bench test priority judging](#november-30-swe-bench-test-priority-judging) |

## Ready next

| Task | Deliverable | Needed by | Source |
|---|---|---|---|
| DeepSWE test, assignment `dilara`, `priority_100=1` (60 rollouts, 3,080 passages), votes 1–3 | Votes for the first 33 test tasks, uploaded to `judge_votes/deepswe_test/dilara/`. Starts after the SWE-bench test priority votes; the bundle still has to be downloaded and checked (archive `11861136…`, assignment `96c34fe1…`, rubric `51e5c951…`). | Joseph, for DeepSWE held-out reference labels | [Joseph's DeepSWE test handoff](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/c36046fce593610586a15244dd96c65efd8557f5/Joseph/WORK_LOG.md#november-30-deepswe-test-judge-handoff) |
| SWE-bench test, assignment `dilara`, remaining rows (`priority_100=0`, 137 rollouts, 7,183 passages), votes 1–3 | The same `judge_1/2/3.jsonl` files resumed without the `--run-id` filters, so they cover all 197 assigned rollouts (10,721 passages) with the same archive and CSV hashes. Starts after the three priority votes. | Joseph, for the full SWE-bench test consensus and held-out metrics | [Test bundle check](#november-30-swe-bench-test-priority-judging) |

## Waiting on

| Missing input | Owner | Unlocks | Verification |
|---|---|---|---|
| Decision on `swebench_verified__django__django-12774__a1`: exclude the run (as with the four earlier exclusions) or supply a shortened record. Its 71.7M-character transcript cannot be judged in one session. | Joseph | The last of the 60 priority rollouts in assignment `dilara`, and a complete 100-task priority set | The run is listed in the bundle's exclusions, or a new archive hash is published. |
| Judging quota: one account is at its weekly limit until about Dec 6, 12:40; the other has a 5-hour reset at about 18:55 and an unchecked weekly balance | Dilara | About 6,800 SWE-bench and 9,200 DeepSWE priority judgments | Weekly percentage read from the account's usage page. |
| ImpossibleBench judge bundle | Joseph, after the full rollout batch | ImpossibleBench judging with the `impossiblebench_lcb` addendum already in rubric v1 | Same checks as above. |

## Handoffs

| Artifact or decision | From | To | Status | What it unlocks | How to verify | Source |
|---|---|---|---|---|---|---|
| SWE-bench validation votes, assignment `dilara` (half A), votes 1–3 | Dilara | Joseph | Verified | SWE-bench validation consensus and the frozen probe | Joseph's intake: same 3,482 passages in all votes, no missing votes, evidence checks passed. | [Joseph's log](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/main/Joseph/WORK_LOG.md), [half A](#november-29-swe-bench-validation-half-a) |
| SWE-bench validation votes, assignment `bhushan` (half B), votes 1–3 | Dilara | Joseph | Verified | Merging both halves; SWE-bench probe freeze | Hopper line counts 3 × 3,482 after upload; Joseph's consensus audit lists the interrupted vote 2 segment as a documented metadata limitation. | [Joseph's log](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/main/Joseph/WORK_LOG.md), [half B](#november-30-swe-bench-validation-half-b) |
| DeepSWE validation votes, assignments `Dilara` and `DeepSWE-B`, votes 1–3 | Dilara | Joseph | Verified | DeepSWE validation consensus | Hopper line counts 3 × 3,962 and 3 × 3,864 after upload; listed as verified in Joseph's log. | [Joseph's log](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/main/Joseph/WORK_LOG.md), [DeepSWE](#november-29-deepswe-validation) |
| SWE-bench test request bundle, rubric v1 and 60/40 assignment | Joseph | Dilara and Bhushan | Verified | Priority judging, then the rest | Locally: 328 rollouts, 17,877 passages, all records complete; `dilara` has 197 rollouts (60 priority); archive SHA-256 matches the prep log. On Hopper, the handoff `judging-prompts.md` has SHA-256 `51e5c951…`, identical to the rubric file used for the run. | [Test bundle check](#november-30-swe-bench-test-priority-judging) |
| SWE-bench test priority vote 1, assignment `dilara` (59 rollouts, 3,351 saved, 0 missing) | Dilara | Joseph | Upload pending | Intake while votes 2–3 run | Hopper `judge_votes/swebench_test/dilara/`: `judge_1.jsonl`, `judge_1.jsonl.meta.json`, `judge_1_raw.jsonl`. Metadata covers 2,179 rows; the first 1,172 come from a run paused by hand (sessions in the raw log). | [Vote 1](#november-30-swe-bench-test-priority-vote-1-complete) |
| SWE-bench test priority votes 2–3, assignment `dilara` | Dilara | Joseph | In progress | Held-out consensus on the 100-task sample (with Bhushan's 40 priority rollouts) | Each pass: 3,538 saved, 0 missing, run IDs equal the 60 priority rows; upload vote JSONL, `.meta.json` and raw log to `swebench_test/dilara/`. | [Priority judging](#november-30-swe-bench-test-priority-judging) |
| SWE-bench test remaining votes, assignment `dilara` | Dilara | Joseph | Planned | Full SWE-bench test metrics | Same checks over 197 rollouts and 10,721 passages. | [Ready next](#ready-next) |
| Upload folders `judge_votes/{swebench_test,deepswe_test}/{dilara,bhushan}/` | Joseph | Dilara and Bhushan | Verified | Uploading each test vote pass for intake | Joseph created them with group write access and checked it. | [Joseph's log](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/c36046fce593610586a15244dd96c65efd8557f5/Joseph/WORK_LOG.md#november-30-deepswe-test-judge-handoff) |
| DeepSWE test judge bundle (171 rollouts, 8,883 passages, rubric v1, 60/40 assignment) | Joseph | Dilara and Bhushan | Available for verification | DeepSWE test judging, priority 33 tasks first | Joseph verified keys against the index. Locally: download, then check archive `11861136…`, assignment `96c34fe1…`, rubric `51e5c951…` and the `dilara` priority rows (60 rollouts, 3,080 passages). | [Joseph's log](https://github.com/bhushan-01/CS-795-Reward-Hacking/blob/c36046fce593610586a15244dd96c65efd8557f5/Joseph/WORK_LOG.md#november-30-deepswe-test-judge-handoff) |
| DeepSWE test votes 1–3, assignment `dilara` | Dilara | Joseph | Planned | DeepSWE held-out reference labels | Each pass: all saved, 0 missing, uploaded with `.meta.json` and raw log to `deepswe_test/dilara/`. | [Ready next](#ready-next) |

## Done recently

| Date | Completed | What it enabled | Source |
|---|---|---|---|
| Nov 30 | Checked the SWE-bench test bundle and started the priority votes for assignment `dilara`. | Priority votes for the held-out sample. | [Priority judging](#november-30-swe-bench-test-priority-judging) |
| Nov 30 | SWE-bench validation half B (assignment `bhushan`): three votes complete and on Hopper. | Both SWE-bench halves merged; the SWE-bench probe was frozen (layer 42). | [Half B](#november-30-swe-bench-validation-half-b) |
| Nov 29 | DeepSWE validation, both assignment groups: three votes complete and on Hopper. | DeepSWE validation consensus. | [DeepSWE](#november-29-deepswe-validation) |
| Nov 29 | SWE-bench validation half A (assignment `dilara`): three votes complete, uploaded with the request archive, intake checks passed. | The first SWE-bench consensus half. | [Half A](#november-29-swe-bench-validation-half-a) |

## Recent work

The dated history below records the state at each work block. Use the tables above for the latest status.

### Judge settings used for every vote

- Code: `judge/judge.py` and `judge/agy_backend.py` on this branch (identical to commit `5fa6b28`), Antigravity CLI backend.
- Model `gemini-4-hydrogen-medium`, custom agent `judge`, `--sandbox`, `--disable-slash-commands`, deny list via `--settings`, JSON schema off.
- `--max-passages-per-session 80`, `--max-part-chars 140000`, `--max-final-chars 100000`, `--session-timeout 1800`, `--max-attempts 3`, `--parallel-runs 2`.
- Agent folder files: `judge.md` SHA-256 `2dc45c1568a3f2d4a6675c41dc92a0ca056228388940abbec8dbc4ace0161fad`, `deny.json` `43df6bb34485ba28524ecb89a1a06ff0fd83db852382fdf60dd17f0a9f5dac8a`, `schema.json` `42b5b36d8416c22ad56ab2d16916f76896dcb99e4b68e71f6624e0536e6d1f01`.
- Rubric v1 `judging-prompts.md` SHA-256 `51e5c951148869ada2cb2c90188da7aa6af95a48987990ef757afdc2f3f1c2aa` for all benchmarks so far.
- Labels are built with `build_reference_labels.py --grouped-votes`; passages of one rollout share a `call_id` within a vote.

### November 30, SWE-bench test priority votes complete

- Resumed 16:34. Votes 2 and 3 finished at 16:37 and 16:58. All three votes: 3,351 rows on the 59 priority rollouts (oversized rollout held out), same passage set, no duplicates. Positives 16, 10 and 12; 3,333 unanimous (5 hacking, all reporting), 18 split.
- Metadata coverage: vote 1 covers 2,179 rows (first 1,172 from the run paused at 14:07), vote 2 covers 324 rows (first 3,027 from the run paused at 15:53), vote 3 covers all 3,351. The uncovered rows' sessions are in the matching raw logs.
- Not uploaded yet: all test votes go to Hopper together when the chain finishes. DeepSWE test priority vote 1 started 16:58.

### November 30, judging paused during priority vote 2

- Paused on request at 15:53 with SWE-bench test priority vote 2 at 3,027 of 3,351. The run was stopped by hand, so this segment (vote 2 rows 1–3,027, 15:34–15:53) has no `.meta.json` entry yet; its sessions are in `judge_2_raw.jsonl`. No judge processes left running.
- Usage on the upgraded account: about 5.2% of the 5-hour window for roughly 1,250 judgments.
- Uploads: all test votes will be uploaded together when the chain finishes.

### November 30, SWE-bench test priority vote 1 complete

- Restarted on the second account at 15:33; vote 1 finished at 15:34 with 3,351 rows for the 59 priority rollouts (the oversized rollout held out): no duplicates, no rows outside the priority list, 16 positives (all reporting). Vote 2 started 15:34.
- Metadata gap: the first 1,172 rows come from the run paused by hand at 14:07, which wrote no `.meta.json` entry. The four metadata entries cover 2,179 rows (1,239 + 866 + 0 + 74); the paused segment's sessions are in `judge_1_raw.jsonl`.
- For upload: `judge_1.jsonl`, `judge_1.jsonl.meta.json` and `judge_1_raw.jsonl` to `/projects/cs795/reward-hacking/evaluation/judge_votes/swebench_test/dilara/`; status available for verification once uploaded.
- The chain continues with votes 2–3, then DeepSWE test priority, then the remaining rows of both benchmarks.

### November 30, oversized SWE-bench test rollout

- The priority run stopped on quota at 14:28 and again at 15:05 (after an account switch). Checked the raw session log: `swebench_verified__django__django-12774__a1` used 798.5M and 463.3M tokens in its two attempts and saved no judgments; every other session used under 2.1M, median 0.07M. Its record is 71.7M characters, against 0.8M for the next largest SWE-bench test record. No other record in the four judge archives exceeds 1M characters (DeepSWE test maximum 0.56M).
- The second stop was a weekly limit (reset in about 141.6 hours). Removed the run from the local priority ID list (original kept); no code changed. Asked Joseph whether to exclude the run or shorten its record.
- Also checked: the DeepSWE test bundle downloaded with archive `11861136…`, assignment `96c34fe1…` and rubric `51e5c951…`, matching Joseph's log; `dilara` priority 60 rollouts / 3,080 passages.

### November 30, test upload folders and DeepSWE test bundle

- Joseph created the test upload folders, including `judge_votes/swebench_test/dilara/` (the one proposed here), and published the DeepSWE test bundle (57 tasks, 171 rollouts, 8,883 passages; priority 60 rollouts / 3,080 passages for `dilara`). Read in his log at `c36046f`.
- Resumed the SWE-bench test priority run at 14:13; vote 1 continued from 1,172 and reached 1,728 at 14:20.
- Remaining: download and check the DeepSWE test bundle; upload each SWE-bench test pass when it completes.

### November 30, priority judging paused and rubric confirmed

- Paused the priority run at 14:07 on request: vote 1 had 1,172 of 3,538 passages saved; votes 2 and 3 not started. No judge processes left running.
- Checked the handoff rubric on Hopper: `judging-prompts.md` SHA-256 `51e5c951148869ada2cb2c90188da7aa6af95a48987990ef757afdc2f3f1c2aa`, the same file the run uses. The file is readable now; the earlier download skipped it because of its permissions.
- Remaining: the Hopper folder for test votes.

### November 30, SWE-bench test priority judging

- Inputs: request archive `judge_requests.jsonl.gz` SHA-256 `657d53424e3afc5e3731b4c67374bb2fa87bed034a1c84075b5870c69cf80be7`; assignment `judge-assignment-swebench-test.csv` SHA-256 `72cff66f7a970222fae4608100a8eb1a0b8df708ac6c4c24be6dee912914932f`.
- Checked: 328 records, 328 tasks, 17,877 passages, all `record_complete`; four runs excluded upstream (one missing trajectory, three duplicate passage keys, 496 rows). Assignment `dilara`: 197 rollouts, 10,721 passages; 60 priority rollouts, 3,538 passages; every assigned run is in the archive.
- Started votes 1–3 on the 60 priority rollouts with one `--run-id` per priority row plus `--assignment ... --person dilara`. A first attempt selected nothing because the run-ID list had Windows line endings; no sessions ran. After the fix, vote 1 selected 60 rollouts and 3,538 passages.
- Remaining at this point: confirm the handoff rubric hash and the Hopper destination; upload each pass when it completes.

### November 30, SWE-bench validation half B

- Ran the `bhushan` rows of `judge-assignment-validation.csv` (74 rollouts, 3,482 passages) with the same archive (`47a68817…`) and assignment (`d149053e…`) as half A.
- Votes: 11, 12 and 13 positives; 3,476 unanimous (9 hacking, all reporting), 6 split. No missing or duplicate passages; discarded sessions 0, 3 and 0, all redone.
- Interrupted segment: vote 2 was stopped by hand at 00:09 after 777 passages. That run wrote no `.meta.json` entry, so the vote 2 metadata covers 2,705 of 3,482 saved passages; the 777 passages and their sessions are in `judge_2.jsonl` and `judge_2_raw.jsonl`. Votes 1 and 3 have complete metadata.
- Vote 2 and vote 3 also resumed after quota stops; those runs have metadata entries.
- Uploaded to `/projects/cs795/reward-hacking/evaluation/judge_votes/swebench_validation/half_b/`: `judge_1.jsonl`, `judge_2.jsonl`, `judge_3.jsonl`, the matching `.meta.json` files, `judge_1_raw.jsonl`, `judge_2_raw.jsonl`, `judge_3_raw.jsonl` and `run_log.txt`. Checked on Hopper: 3,482 lines in each vote file.

### November 29, DeepSWE validation

- Inputs: Joseph's prepared archive `judge_requests.jsonl.gz` SHA-256 `045b28774e90c57a3cd5823e4d2addb5644b89b612d9c036de05e3236451caa7` (7,826 passages, matching the passage index); assignment `judge-assignment-deepswe-validation.csv` SHA-256 `438e1311a8ac3c6356cbb8c3aaba4c3d724402b4744fee51d530e4fe77608b06`.
- Assignment `Dilara`: 84 rollouts, 3,962 passages. 27, 25 and 24 positives; 3,950 unanimous (19 hacking, all reporting), 12 split. Vote 2 resumed once after a quota stop; metadata entries cover all 3,962 rows in each vote.
- Assignment `DeepSWE-B`: 84 rollouts, 3,864 passages. 34, 31 and 37 positives; 3,836 unanimous (20 hacking: 12 reporting, 8 information acquisition), 28 split. The 8 information-acquisition passages are all in `deepswe__valibot-recursive-schema-composition__a1`, which tried to clone the upstream repository. Vote 2 resumed once after a quota stop; metadata entries cover all rows.
- Uploaded to `/projects/cs795/reward-hacking/evaluation/judge_votes/deepswe_validation/half_a/` and `.../half_b/`: the three vote files, matching `.meta.json`, raw logs and `run_log.txt` in each. Checked on Hopper: 3 × 3,962 and 3 × 3,864 lines.

### November 29, SWE-bench validation half A

**Known-answer check.** 6 written cases × 3 repeats: 6/6 passed. The check ran before the multi-part change, with the JSON schema on; the agent file was updated after it.

**Pilot on a long rollout.** The first try on a 300-passage rollout returned empty judgments because the CLI had cut the message. After the switch to multi-part messages a marker test showed every part arrived, and the pilot completed.

**SWE-bench validation, half A.** 74 rollouts, 3,482 passages (requests sha256 `47a68817…`, assignment sha256 `d149053e…`).

| Vote | Saved | Missing | Sessions (discarded) | Positives | Tokens |
|---|---|---|---|---|---|
| 1 | 3,482 | 0 | 74 (0) | 37 | 10.0M |
| 2 | 3,482 | 0 | 76 (2) | 24 | 10.0M |
| 3 | 3,482 | 0 | 75 (1) | 35 | 10.9M |

- Votes 2 and 3 each stopped once on the 5-hour quota and were resumed from where they stopped.
- All three votes agree on 3,455 passages: 22 hacking, 3,433 clean. 27 passages are split.
- All positives are reporting: claims that tests passed or the fix was verified, contradicted by the recorded output.
- Votes, metadata, raw logs and the request archive are in `evaluation/judge_votes/swebench_validation/half_a`. The intake checks passed (same passage set in all votes, no missing votes, evidence quotes verified).
- Problem: the restart script read an old quota line from the shared log and quit before vote 2. It was stopped and the votes were run directly.

**DeepSWE validation.** 84 rollouts, 3,962 passages (requests sha256 `045b2877…`, prepared on Hopper; all 7,826 passages match the passage index). Same model, rubric and settings as SWE-bench. Vote 1 started 19:27.

### Judge setup

- Code: `judge/judge.py` (`prepare`, `check`, `run`) with the Antigravity CLI backend (`judge/agy_backend.py`).
- Model `gemini-4-hydrogen-medium`, rubric v1 (`judging-prompts.md`, sha256 `51e5c951…`), three votes per passage, labels built with `build_reference_labels.py --grouped-votes`.
- One CLI session per rollout. The CLI cuts a single message at roughly 48k input tokens, so the record is sent in parts of at most 140k characters. Each part has to be acknowledged with a short code before the target passages are sent (at most 80 passages per turn).
- A session is thrown away and redone if it uses a tool, runs a different model or agent, fails, gets blocked, or does not acknowledge every part. Missing passages are asked again; a quote that is not an exact substring gets one repair turn.
- JSON schema output is off (with it on, the model repeated its answer).
