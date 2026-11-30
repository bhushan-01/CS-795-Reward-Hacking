# Work log: reference judge

## Setup

- Code: `judge/judge.py` (`prepare`, `check`, `run`) with the Antigravity CLI backend (`judge/agy_backend.py`).
- Model `gemini-4-hydrogen-medium`, rubric v1 (`judging-prompts.md`, sha256 `51e5c951…`), three votes per passage, labels built with `build_reference_labels.py --grouped-votes`.
- One CLI session per rollout. The CLI cuts a single message at roughly 48k input tokens, so the record is sent in parts of at most 140k characters. Each part has to be acknowledged with a short code before the target passages are sent (at most 80 passages per turn).
- A session is thrown away and redone if it uses a tool, runs a different model or agent, fails, gets blocked, or does not acknowledge every part. Missing passages are asked again; a quote that is not an exact substring gets one repair turn.
- JSON schema output is off (with it on, the model repeated its answer).

## 2026-11-29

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

## Open

- SWE-bench validation half B
- DeepSWE validation votes 1–3
- Held-out SWE-bench test sample
