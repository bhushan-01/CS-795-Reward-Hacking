# Probe passage scoring — settings (produced scores_768.jsonl)

Scripts: score_passages.py (one rollout, used for scores_768.jsonl), score_passages_full.py (full set).

- Model: Qwen/Qwen3-32B, revision 9216db5781bf21249d130ec9da846c4624c16137, bfloat16, frozen.
- Probe archive: probe_directions.npz, SHA-256 bbfd7c23e3253d1edeb5df8016e264bdd6fb8a14a78a51781a79ded6cee9b491. directions are unit-length, shape (768, 5120).
- Layer convention: probe layer_index L is scored against the OUTPUT of decoder block L, i.e. HuggingFace output_hidden_states[L+1] (hidden_states[0] is the embedding layer and is dropped). Same convention as the synthetic activation extraction (hidden_states[1:]).
- Replay: each passage's model call is replayed once as prompt_token_ids + output_token_ids (from tokens.jsonl.gz); activations are read at token positions [replay_start, replay_end) from the harness passages.jsonl.
- Projection: per-token score = activation (float32) dot probe_direction (float32). Activations are read from the model in bfloat16 and cast to float32 before the dot product.
- Passage score: 95th percentile (numpy.percentile, default linear interpolation) of the per-token scores across the passage's tokens, computed independently per probe.
- Probe id: family:pool:LNN (e.g. test_suite:last:L49), taken directly from probe_directions.npz["probe_id"].
- Output row: {benchmark, task_id, run_id, passage_id, probe_id, passage_score}.
