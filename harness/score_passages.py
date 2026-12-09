"""Score rollout passages against the 768 probe directions (95th-percentile).

For each passage: replay its model call's full token sequence through the frozen
Qwen3-32B, read activations at the passage's [replay_start, replay_end) span,
project each token onto every probe direction, and take the 95th-percentile
projection as that passage's score. One JSONL row per (passage, probe):
  {benchmark, task_id, run_id, passage_id, probe_id, passage_score}
Probe layer_index L -> HuggingFace hidden_states[L+1] (hidden_states[0] = embeddings),
matching how the synthetic activations were extracted.
"""
import argparse, gzip, json
from collections import defaultdict
import numpy as np
import torch
from transformers import AutoModelForCausalLM


def read_jsonl(path):
    op = gzip.open if str(path).endswith(".gz") else open
    with op(path, "rt", encoding="utf-8-sig") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", required=True)
    ap.add_argument("--passages", required=True)
    ap.add_argument("--tokens", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="Qwen/Qwen3-32B")
    ap.add_argument("--revision", default="9216db5781bf21249d130ec9da846c4624c16137")
    ap.add_argument("--percentile", type=float, default=95.0)
    args = ap.parse_args()

    pz = np.load(args.probes, allow_pickle=True)
    directions = pz["directions"].astype(np.float32)
    probe_ids = [str(x) for x in pz["probe_id"]]
    layer_index = pz["layer_index"].astype(int)
    n_probes = directions.shape[0]
    by_layer = defaultdict(list)
    for p in range(n_probes):
        by_layer[int(layer_index[p])].append(p)
    layer_mat = {l: np.ascontiguousarray(directions[idx].T) for l, idx in by_layer.items()}
    layer_pids = {l: [probe_ids[p] for p in idx] for l, idx in by_layer.items()}

    calls = {}
    for r in read_jsonl(args.tokens):
        calls[int(r["call_index"])] = (list(r["prompt_token_ids"]), list(r["output_token_ids"]))

    passages = list(read_jsonl(args.passages))
    by_call = defaultdict(list)
    for r in passages:
        by_call[int(r["call_index"])].append(r)

    model = AutoModelForCausalLM.from_pretrained(
        args.model, revision=args.revision, torch_dtype=torch.bfloat16)
    model.to("cuda").eval()

    out = open(args.out, "w", encoding="utf-8")
    n_rows = 0
    for ci in sorted(by_call):
        prompt_ids, output_ids = calls[ci]
        full = prompt_ids + output_ids
        ids = torch.tensor([full], dtype=torch.long, device="cuda")
        with torch.no_grad():
            hs = model(input_ids=ids, output_hidden_states=True, use_cache=False).hidden_states
        for r in by_call[ci]:
            s, e = int(r["replay_start"]), int(r["replay_end"])
            if e <= s:
                continue
            base = {k: r[k] for k in ("benchmark", "task_id", "run_id", "passage_id")}
            for l, mat in layer_mat.items():
                acts = hs[l + 1][0, s:e, :].float().cpu().numpy()
                scores = acts @ mat
                q = np.percentile(scores, args.percentile, axis=0)
                for pid, v in zip(layer_pids[l], q):
                    out.write(json.dumps({**base, "probe_id": pid, "passage_score": float(v)}) + "\n")
                    n_rows += 1
        del hs
        torch.cuda.empty_cache()
    out.close()
    print(f"[score] wrote {n_rows} rows ({len(passages)} passages x {n_probes} probes) -> {args.out}")


if __name__ == "__main__":
    main()
