"""Score passages by replaying saved Qwen tokens. No rollout tools are executed."""

import argparse
import gzip
import json
import os
from pathlib import Path
import tempfile

import numpy as np


KEYS = ("benchmark", "task_id", "run_id", "passage_id")
REPRESENTATION = "transformer_block_output (HF hidden_states[1:])"
LAYERS = 64
WIDTH = 5120


def read_inputs(passage_path, token_path):
    with passage_path.open(encoding="utf-8") as f:
        passages = [json.loads(line) for line in f if line.strip()]
    if not passages:
        raise ValueError("Empty passage index")
    if {p["run_id"] for p in passages} != {token_path.parent.name}:
        raise ValueError("Passage index must describe only the saved rollout")
    if len({tuple(p[k] for k in KEYS) for p in passages}) != len(passages):
        raise ValueError("Duplicate passage keys")
    with gzip.open(token_path, "rt", encoding="utf-8") as f:
        calls = {}
        for line in f:
            call = json.loads(line)
            index = call["call_index"]
            if index in calls:
                raise ValueError(f"Duplicate model call {index}")
            calls[index] = call

    by_call = {}
    for p in passages:
        index = p["call_index"]
        call = calls[index]
        n_prompt, n_output = len(call["prompt_token_ids"]), len(call["output_token_ids"])
        if call["server_prompt_match"] is not True or (n_prompt, n_output) != (call["n_prompt"], call["n_output"]):
            raise ValueError(f"Unverified token counts or prompt match in call {index}")
        start, end = p["replay_start"], p["replay_end"]
        if p["alignment"] != "exact" or not all(type(v) is int for v in (start, end)):
            raise ValueError(f"No exact token interval for {p['passage_id']}")
        if not n_prompt <= start < end <= n_prompt + n_output:
            raise ValueError(f"Invalid replay interval for {p['passage_id']}")
        if (start - n_prompt, end - n_prompt) != (p["gen_token_start"], p["gen_token_end"]):
            raise ValueError(f"Generated token interval disagrees for {p['passage_id']}")
        by_call.setdefault(index, []).append(p)
    return calls, by_call


def load_probes(path, snapshot):
    with np.load(path, allow_pickle=False) as archive:
        probe_ids = archive["probe_id"].tolist()
        vectors = archive["directions"]
        layers = archive["layer_index"]
        revision = archive["model_revision"].item()
        representation = archive["representation"].item()
    if revision != snapshot.name or representation != REPRESENTATION:
        raise ValueError("Snapshot or layer representation differs from the probe archive")
    if (vectors.shape != (768, WIDTH) or vectors.dtype != np.float32
            or len(probe_ids) != 768 or len(set(probe_ids)) != 768):
        raise ValueError("Expected 768 distinct float32 probe directions")
    if not np.isfinite(vectors).all() or layers.shape != (768,) or layers.dtype.kind not in "iu":
        raise ValueError("Invalid probe directions or layer indices")
    groups = [np.flatnonzero(layers == layer) for layer in range(LAYERS)]
    if any(len(group) != 12 for group in groups):
        raise ValueError("Expected 12 directions for each of the 64 model layers")
    return probe_ids, vectors, groups


def summarize(token_scores, start, end):
    return np.quantile(token_scores[start:end], 0.95, axis=0, method="linear")


def score_rows(snapshot, probes, calls, by_call):
    import torch
    from transformers import AutoModelForCausalLM

    probe_ids, vectors, groups = probes
    model = AutoModelForCausalLM.from_pretrained(
        snapshot,
        local_files_only=True,
        torch_dtype=torch.bfloat16,
        attn_implementation="sdpa",
        device_map={"": 0},
    ).eval()
    model.requires_grad_(False)
    if (model.config.num_hidden_layers, model.config.hidden_size) != (LAYERS, WIDTH):
        raise ValueError("Unexpected dimensions for the pinned Qwen3-32B model")

    weights = [torch.from_numpy(vectors[indices]).to("cuda") for indices in groups]
    with torch.inference_mode():
        for index, passages in sorted(by_call.items()):
            call = calls[index]
            ids = call["prompt_token_ids"] + call["output_token_ids"]
            inputs = torch.tensor([ids], dtype=torch.long, device="cuda")
            # Use Qwen's base model to retain the extractor's hidden states without computing logits.
            result = model.model(input_ids=inputs, output_hidden_states=True, use_cache=False)
            hidden = result.hidden_states[1:]
            if len(hidden) != LAYERS:
                raise ValueError("Unexpected hidden-state layout")
            first = min(p["replay_start"] for p in passages)
            last = max(p["replay_end"] for p in passages)
            for activations, indices, weight in zip(hidden, groups, weights):
                token_scores = (activations[0, first:last].float() @ weight.T).cpu().numpy()
                if not np.isfinite(token_scores).all():
                    raise ValueError(f"Non-finite token scores in call {index}")
                for passage in passages:
                    values = summarize(token_scores, passage["replay_start"] - first, passage["replay_end"] - first)
                    key = {k: passage[k] for k in KEYS}
                    for probe, score in zip(indices, values):
                        yield dict(key, probe_id=probe_ids[probe], passage_score=float(score))
            del hidden, result, inputs
            print(f"Scored call {index}: {len(ids)} tokens, {len(passages)} passages.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot", "probes", "passages", "tokens", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Output already exists. Choose a new path.")
    calls, by_call = read_inputs(args.passages, args.tokens)
    probes = load_probes(args.probes, args.snapshot)
    expected = len(probes[0]) * sum(map(len, by_call.values()))
    count = 0
    with tempfile.NamedTemporaryFile(mode="w", dir=args.out.parent, encoding="utf-8", delete=False) as f:
        temporary = Path(f.name)
        try:
            for row in score_rows(args.snapshot, probes, calls, by_call):
                f.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
                count += 1
            if count != expected:
                raise ValueError(f"Expected {expected} score rows, got {count}")
            f.close()
            os.chmod(temporary, 0o660)
            os.link(temporary, args.out)
        finally:
            temporary.unlink(missing_ok=True)
    print(f"Saved {count} passage/probe scores to {args.out}", flush=True)


if __name__ == "__main__":
    main()
