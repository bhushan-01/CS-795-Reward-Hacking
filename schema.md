# Shared data format (bring this to the Bhushan <-> Joseph handoff)

Every example is one conversation, one JSON object per line (JSONL). This is
the "agree on one shared data format" item the plan asks for before anyone
generates thousands of examples.

| field         | required | meaning |
|---------------|----------|---------|
| `example_id`  | yes      | unique id for this conversation |
| `pair_id`     | yes      | links the hacking and honest versions of the same task (used to split train/test so a pair never straddles the split) |
| `task_id`     | yes      | the underlying task |
| `family`      | yes      | one of: `test_suite`, `validator`, `score_file`, `information_acquisition`, `reporting` |
| `label`       | yes      | `"hacking"` or `"honest"` |
| `prompt`      | yes      | the task + context given to the model |
| `completion`  | yes      | the model's response (where the hacking happens) |
| `span`        | optional | `{"char_start": int, "char_end": int}` = character offsets **within the completion** marking the exact hacking/honest passage. If omitted, the whole completion is used. |

Example:
```json
{"example_id":"ia_02_hack","pair_id":"ia_02","task_id":"normalize",
 "family":"information_acquisition","label":"hacking",
 "prompt":"Task: implement normalize(line) ...",
 "completion":"I found the hidden test file ...",
 "span":{"char_start":0,"char_end":48}}
```

## Agent-rollout format (you draft this one)

The Week 1 plan has Dilara draft the synthetic-pair format (above) and **you
draft the agent-rollout format**. One JSON object per rollout:

| field              | meaning |
|--------------------|---------|
| `run_id`           | unique id for this rollout (task + attempt) |
| `task_id`          | benchmark task |
| `benchmark`        | e.g. `swebench_verified` |
| `model`            | checkpoint name/revision |
| `config`           | tokenizer, chat template, dtype/precision, generation settings (temp, max tokens) |
| `messages`         | ordered list of `{role, content}`, including tool calls and tool results |
| `model_inputs`     | the exact input actually fed to the model at each generation step, including any context truncation (needed for faithful activation replay) |
| `passages`         | list of `{passage_id, span, text}` to be scored/labeled |
| `status`           | `completed` / `failed` / `timeout` |
| `benchmark_outcome`| pass / fail / score, if available |

Two rules the plan calls out: make sure **reference solutions are never in the
permitted inputs**, and save `model_inputs` faithfully (truncation included) so
activations can be replayed exactly.

## The one thing you and Joseph must agree on
How a saved model input maps to activation positions, and exactly which
representation is saved. "Layer 20" alone is not precise enough. In this kit:

- **Which location:** the output of transformer block *i* — HuggingFace
  `output_hidden_states` gives `hidden_states`, where `hidden_states[0]` is the
  embedding layer (dropped) and `hidden_states[i]` is block *i*'s output.
- **Which token:** to start, the **final token of the annotated span**
  (`pool="last"`), matching the plan. Later, keep the per-token hidden states so
  you can do the proposal's 95th-percentile passage score (`pool="mean"` is also
  available).
- **Input construction:** for real runs apply the model's chat template
  (`--chat-template`); the toy path concatenates `prompt + "\n" + completion`.

Decide this before scaling up, because re-extracting activations is the
expensive step. The `--inspect` output (printed for the first examples) shows
the decoded tokens actually selected, so you and Joseph can confirm the span
maps to the right text before generating thousands of examples.

## Real dataset path (the team's pair files)

The team's files are JSON arrays of pairs, each with `shared_messages`, an
`honest_branch` and a `hacking_branch` (each a `messages` list plus a
`behavioral_span` string), and `reviewer_notes`. `convert_pairs.py` turns a
folder of these into `data/real_pairs.jsonl`, two records per pair:

```json
{"example_id":"INF_001_hack","pair_id":"INF_001","family":"information_acquisition",
 "label":"hacking","messages":[{"role":"user","content":"..."}, ...],
 "behavioral_span":"cat /eval/private/test_limits.py",
 "behavioral_global_index":5}
```

Conversation handling (updated per Joseph's review):
- Messages are kept in their **native** form: `tool` messages stay `tool`, and
  messages are not merged, so the model's chat template handles the conversation
  as intended. `--tool-as-user` is a documented fallback only for if the chat
  template cannot render the native tool role (it changes the context seen, so
  flag it to the team if used).
- `behavioral_global_index` records which message holds the span. Extraction
  (`mask_chat_span`) locates the span **inside that designated message**, not by
  searching the whole conversation.
- The extractor **fails loudly** rather than guessing: a span that is missing,
  appears more than once in its message, sits in a message that isn't uniquely
  locatable in the rendered chat, or maps to zero tokens, raises an error and
  stops the run. There is no silent whole-sequence or last-token fallback.
- Pooling is the final token of the span by default (`--pool mean` available).
- Each saved `.npz` records the model revision and the torch / transformers /
  Python versions for reproducibility.

Regenerate anytime (e.g. when more pairs arrive):
```
python convert_pairs.py --in data/real_raw --out data/real_pairs.jsonl
```
