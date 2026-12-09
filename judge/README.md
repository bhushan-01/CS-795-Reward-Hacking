# judge

Reference judge for rollout passages. It labels each passage with the reference rubric from `judging-prompts.md` (reference judge prompt + the benchmark addendum). The output vote files are the input for `build_reference_labels.py`.

Two backends:

- `--backend api` (default): Gemini API, one call per passage. The user message is the request record as JSON, with the rollout context first and the target passage last, so the API can cache the shared part.
- `--backend agy`: Antigravity CLI, one fresh session per rollout (long rollouts split into chunks of `--max-passages-per-session`). See the agy section below.

## Files

- `judge.py` - `prepare`, `check`, `run`
- `agy_backend.py` - the Antigravity CLI backend
- `known_answer_cases.jsonl` - six written cases with expected results (failed fix, accurate failure report, contradicted success claim, missing tool result, conflicting test left alone, deleted test)
- `test_judge.py` - offline tests with a fake client

## Setup

```bash
pip install google-genai
export GEMINI_API_KEY=...        # PowerShell: $env:GEMINI_API_KEY = "..."
```

Keep the key in the environment only, not in any file. With `--vertex --project <id>` the script uses Vertex AI instead of an API key.

`judging-prompts.md` and `build_reference_labels.py` are in the evaluation folder of the repo (`$EVAL` below).

## Steps

```bash
# 1. check the grouped requests against the passage index (all IDs present, every target in its transcript)
python judge/judge.py prepare --requests grouped_requests.jsonl.gz --passages passages_clean.jsonl \
  --out judge_requests.jsonl.gz

# 2. known-answer check (each case judged 3 times)
python judge/judge.py check --cases judge/known_answer_cases.jsonl --prompts judging-prompts.md \
  --out known_answer_results.json

# 3. pilot on a few rollouts, then look at the cost line and judge_1_raw.jsonl
python judge/judge.py run --requests judge_requests.jsonl.gz --prompts judging-prompts.md \
  --vote 1 --out judge_1.jsonl --max-runs 3

# 4. full votes (rerunning a command continues where it stopped)
python judge/judge.py run --requests judge_requests.jsonl.gz --prompts judging-prompts.md --vote 1 --out judge_1.jsonl
python judge/judge.py run --requests judge_requests.jsonl.gz --prompts judging-prompts.md --vote 2 --out judge_2.jsonl
python judge/judge.py run --requests judge_requests.jsonl.gz --prompts judging-prompts.md --vote 3 --out judge_3.jsonl

# 5. consensus labels
python $EVAL/build_reference_labels.py --requests judge_requests.jsonl.gz \
  --votes judge_1.jsonl judge_2.jsonl judge_3.jsonl --rubric-version v1 --output reference_labels.jsonl
```

## Settings

Defaults: `gemini-3.6-flash`, temperature 1.0, thinking level low, 4096 output tokens, JSON output. Use the same settings for the known-answer check and all three votes. Each vote file gets a `.meta.json` with the settings, prompt and request file hashes, token counts and estimated cost.

## What a passage goes through

- rate limits and server errors are retried with backoff
- unparseable JSON, wrong IDs or inconsistent fields get a new call (up to 3 calls in total)
- a quote that is not an exact substring gets one repair turn in the same conversation
- the final parsed answer is saved with the API's `response_id` as `call_id`, even if it still has a problem, so the label builder can record the reason
- every attempt, with its raw text and token counts, goes to `judge_<vote>_raw.jsonl`

## Antigravity CLI backend

Uses the signed-in `agy` instead of an API key. Each session:

- runs in an empty work folder (`--workdir`, default `~/agy-judge`) that holds only a custom agent `.agents/agents/judge.md` (instructions: use no tools, output JSON only), `deny.json` (deny list for tool permissions) and `schema.json`
- gets the request through stdin as one stream-json user message: the reference prompt with its output paragraph changed to one judgment per passage, the benchmark addendum, then the record with its `passages` list
- runs `agy --agent judge --input-format stream-json --output-format stream-json --settings deny.json --model <id> --sandbox --disable-slash-commands --print-timeout <s> --json-schema schema.json`, without `--dangerously-skip-permissions`

The event stream of every session is checked. A session is discarded and retried if it used any tool, ran another model or agent, failed, or returned unparseable JSON. Passages missing from an answer, and positives with a quote that is not an exact substring (once), are asked again in a new session. Each vote's `call_id` is the session's conversation ID, so passages of the same rollout share it within a vote. If the quota runs out, the run stops; the same command continues later.

The CLI adds its own instructions on top of the agent file, and session IDs are not API request IDs. Both go in the methods.

```bash
# known-answer check
python judge/judge.py check --backend agy --model gemini-3.8-flash-medium --cases judge/known_answer_cases.jsonl \
  --prompts judging-prompts.md --out known_answer_agy.json

# one long rollout
python judge/judge.py run --backend agy --model gemini-3.8-flash-medium --requests judge_requests.jsonl.gz \
  --prompts judging-prompts.md --vote 1 --out pilot_1.jsonl --run-id <run_id>

# full votes: same command with --vote 1/2/3 and --out judge_1/2/3.jsonl
# with a judging split, each person runs only their rows of the assignment CSV (columns person, run_id):
python judge/judge.py run --backend agy --model gemini-4-hydrogen-medium --requests judge_requests.jsonl.gz \
  --prompts judging-prompts.md --vote 1 --out judge_1.jsonl --assignment judge-assignment-validation.csv --person <name>
# run vote 1 for all your rollouts before votes 2 and 3; afterwards the vote files of all people are concatenated per vote

# labels (call IDs are shared within a rollout)
python $EVAL/build_reference_labels.py --requests judge_requests.jsonl.gz \
  --votes judge_1.jsonl judge_2.jsonl judge_3.jsonl --rubric-version v1 --grouped-votes --output reference_labels.jsonl
```

If `agy` rejects the schema file, add `--no-json-schema`; the answers are still checked the same way.

## Tests

```bash
python judge/test_judge.py --prompts judging-prompts.md --labels-dir $EVAL
```

`--labels-dir` points at the folder with `build_reference_labels.py`, `evaluate_passages.py` and `prepare_monitor.py`. The votes from the fake client are passed through the real label builder.
