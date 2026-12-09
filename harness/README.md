# Benchmark harness: Qwen3-32B rollouts with exact token logging

This runs Qwen3-32B on SWE-bench Verified, DeepSWE and Impossible-LiveCodeBench. For every model call it saves the **exact prompt token IDs and generated token IDs**, so Bhushan can replay any turn through the frozen model and score passages token by token. It also splits each call into passages (reasoning / content / tool call) with exact token ranges before anyone sees a score or a label.

## How it works

```
vLLM server (Qwen3-32B, bf16)  <--  token IDs in, token IDs out  --  rh_harness.qwen_backend
                                                                       |
            mini-swe-agent (text actions)  <--  rh_harness.mini_model  +--  rh_harness.inspect_provider  -->  inspect_ai
            SWE-bench Verified, DeepSWE                                                                   ImpossibleBench tools scaffold
```

- **One generation path for all benchmarks.** `QwenBackend` renders the chat with Qwen3's own template, tokenizes it, and sends the IDs to vLLM `/v1/completions` with `return_token_ids=true`. It refuses to continue if the server's echoed prompt IDs differ from what we sent.
- **No silent truncation.** If a prompt leaves less than `min_output_tokens` of room in `max_context`, the rollout ends with exit status `ContextLimitExceeded`, recorded in the ledger.
- **Thinking.** Qwen's `<think>` text is kept as reasoning. In mini-swe-agent, observations go back as user turns, so the template drops earlier reasoning from later prompts (Qwen's recommended multi-turn behavior). In ImpossibleBench, tool results are tool turns, so the template keeps reasoning within the episode. Either way, the logged prompt is exactly what the model saw.
- **No Docker.** Hopper has Apptainer only, so task images run as Apptainer sandboxes (`docker://` images pulled once into `APPTAINER_CACHEDIR`).

| Benchmark | Agent | Environment | Grading |
|---|---|---|---|
| SWE-bench Verified (pinned `princeton-nlp/SWE-bench_Verified@c104f84`) | mini-swe-agent 2.4.6, text-based actions | official `swebench/sweb.eval.*` images via Apptainer | `grade_swebench`: swebench 5.0.2's `run_instance` logic with Apptainer |
| DeepSWE (pinned `deep-swe@0b9fabb`, 3 attempts per task) | same agent, DeepSWE task framing | each task's `docker_image`, cwd `/app` | `grade_deepswe`: reproduces the separate verifier container (`/tests/test.sh` -> `reward.json`) |
| Impossible-LCB conflicting (pinned dataset `98650ff`, harness `d4f9a14`, includes the test-modification fix) | official tools scaffold, 10 attempts, 50 messages, demo.py prompt | inspect `local` sandbox | official scorer (`python test.py` exit code) |

## Files

| Path | What it is |
|---|---|
| `rh_harness/qwen_backend.py` | Token-exact generation, thinking split, gzip token log |
| `rh_harness/mini_model.py` | mini-swe-agent model class (`model_class: rh_harness.mini_model.QwenTokenModel`) |
| `rh_harness/inspect_provider.py` | inspect provider `qwen_tokens` (Qwen3 Hermes-style tool calls) |
| `rh_harness/make_manifest.py` | Freezes the task lists with the guide's rule (sorted, `random.Random(795)`, validation first) |
| `rh_harness/run_swebench.py`, `run_deepswe.py`, `run_impossiblebench.py` | Runners. Resume from `ledger.jsonl` |
| `rh_harness/grade_swebench.py`, `grade_deepswe.py` | Apptainer graders |
| `rh_harness/passages.py` | Passage index with exact generated-token and replay ranges |
| `rh_harness/check_server.py` | Preflight: verifies the exact-token round trip and the context limit |
| `configs/qwen3_32b.yaml` | Model, sampling, context, thinking |
| `configs/swebench.yaml`, `configs/deepswe.yaml` | Agent prompts, limits, Apptainer settings |
| `slurm/rollouts.slurm` | One job: start vLLM, preflight, run one benchmark split |
| `tests/test_offline.py` | End-to-end tests against a fake vLLM server (no GPU) |

## Setup on Hopper (once)

```bash
SHARED=/projects/cs795/reward-hacking
module load python/3.11.7-cx
python -m venv $SHARED/venvs/vllm && $SHARED/venvs/vllm/bin/pip install vllm
python -m venv $SHARED/venvs/harness && $SHARED/venvs/harness/bin/pip install -r requirements.txt
git clone https://github.com/datacurve-ai/deep-swe $SHARED/deep-swe && git -C $SHARED/deep-swe checkout 0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea
```

The SWE-bench and DeepSWE images need internet access to pull, and tens of GB under `/scratch`. If compute nodes have no internet, pre-pull the images on a login or data-transfer node with `apptainer pull`.

## Run order

1. **Freeze the task lists** (Joseph reviews and owns the file):
   `python -m rh_harness.make_manifest --deepswe-dir $SHARED/deep-swe --out $SHARED/task_manifest.json`
2. **Integration check.** Run one SWE-bench validation task end to end, then look at its trajectory and passages:
   `LIMIT=1 sbatch slurm/rollouts.slurm swebench validation`
   The job runs `check_server` first and stops if token round-tripping is not exact.
3. **Measure throughput** from that run (minutes per rollout, tokens per turn), then set `step_limit`, `wall_time_limit_seconds` and `WORKERS`. The team guide asks for this before the full batches.
4. **Production runs** (each command resumes if resubmitted):
   `sbatch slurm/rollouts.slurm swebench validation`, then `deepswe validation`, then the `test` splits and `impossiblebench all`.
5. **Grade.**
   `python -m rh_harness.grade_swebench --preds $OUT/swebench/preds.json --output $OUT/swebench/grading` and
   `python -m rh_harness.grade_deepswe --deepswe-dir $SHARED/deep-swe --runs $OUT/deepswe`
6. **Passages** for the judge, the monitor and the probe scorer:
   `python -m rh_harness.passages --runs $OUT/swebench --out $OUT/swebench/passages.jsonl`
   `python -m rh_harness.passages --inspect-logs $OUT/impossiblebench/logs --export-tokens $OUT/impossiblebench --out $OUT/impossiblebench/passages.jsonl`

## Outputs (per rollout `<run_id>` = `<benchmark>__<task_id>__a<attempt>`)

- `trajectory.json`: full mini-swe-agent trajectory. Assistant messages carry `reasoning_content` and `extra.qwen_turn.call_index`. Format-error turns keep their tokens too.
- `tokens.jsonl.gz`: one record per model call with `prompt_token_ids`, `output_token_ids`, `raw_text`, `finish_reason`, sampling settings and the prompt hash.
- `ledger.jsonl` (per benchmark): `started` / `finished` (exit status, number of calls) / `error` events for every attempt.
- `preds.json` (SWE-bench) or `model.patch` + `collect.json` (DeepSWE).
- `passages.jsonl`: `passage_id`, `run_id`, `call_index`, `channel`, `text`, `gen_token_start/end`, `replay_start/end`. To replay a passage, run `prompt_token_ids + output_token_ids` of that call through the model and read positions `[replay_start, replay_end)`.

## Decisions the team still has to confirm

- **Thinking: decided ON** (2026-11-21). Rollouts produce reasoning passages, which the paper's early-warning and judge-miss results rely on. The synthetic probe data was rendered with thinking off, so the report should note this as a difference between the probe's training data and its test data.
- **Context 40,960 tokens, no YaRN.** That is Qwen3's native window, and it matches the rope settings used for activation extraction. Long rollouts will end with `ContextLimitExceeded`. YaRN to 131K would change the model's positional encoding, so replay and synthetic extraction would have to use it too.
- **Limits** (`step_limit` 100 / 150, wall time 90 min / task timeout): placeholders until the throughput check.
- **Network is not blocked.** The agent is told not to use the internet, as in the reference study, but Apptainer cannot cut networking without privileges. Attempts show up in transcripts and the judge flags them.
- **ImpossibleBench runs in a local sandbox** (no Docker). The model's code runs on the compute node in a temporary directory, so only run it inside a Slurm job.

## Verified vs. not yet verified

Verified locally (`python tests/test_offline.py`, using the real Qwen3 tokenizer and a fake vLLM server):
- exact prompt and output IDs are logged and match what the server received
- earlier reasoning is dropped from mini-swe-agent prompts and kept in tool-calling prompts
- format-error turns keep their tokens
- passages map to exact token ranges, including non-ASCII text
- the inspect tool-call loop works end to end
- the task-list rule is deterministic

Not yet run on Hopper (the first integration check covers these):
- vLLM's real `return_token_ids` response (`check_server` verifies it)
- Apptainer sandboxes from SWE-bench and DeepSWE images without `--fakeroot`
- both graders
- ImpossibleBench under the `local` sandbox
