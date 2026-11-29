"""Score ALL validation passages against the 768 probes (95th-percentile), memory-safe.

Reads the combined passages.jsonl and each rollout's tokens.jsonl.gz, replays every
model call once, and for each passage takes the 95th-percentile projection of its
span tokens onto all 768 probe directions. Forward hooks keep only one layer's
activation on the GPU at a time, so it fits a single 80GB card. Resumable per run_id.
Output rows: {benchmark, task_id, run_id, passage_id, probe_id, passage_score}
Probe layer_index L -> hidden_states[L+1], including final RMSNorm for the last layer.
"""
import argparse, gzip, json, os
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
    ap.add_argument("--rollouts-dir", required=True)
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

    passages = list(read_jsonl(args.passages))
    by_run = defaultdict(lambda: defaultdict(list))
    for r in passages:
        by_run[r["run_id"]][int(r["call_index"])].append(r)

    done_path = args.out + ".done"
    done = set(open(done_path).read().split()) if os.path.exists(done_path) else set()
    out = open(args.out, "a", encoding="utf-8")
    donef = open(done_path, "a", encoding="utf-8")

    model = AutoModelForCausalLM.from_pretrained(
        args.model, revision=args.revision, torch_dtype=torch.bfloat16)
    model.to("cuda").eval()
    layers = model.model.layers

    n_rows = 0
    for run_id in sorted(by_run):
        if run_id in done:
            continue
        tok_path = os.path.join(args.rollouts_dir, run_id, "tokens.jsonl.gz")
        if not os.path.exists(tok_path):
            print(f"[warn] no tokens for {run_id}, skipping"); continue
        calls = {int(r["call_index"]): (list(r["prompt_token_ids"]), list(r["output_token_ids"]))
                 for r in read_jsonl(tok_path)}
        for ci, prows in sorted(by_run[run_id].items()):
            if ci not in calls:
                print(f"[warn] {run_id}: no call {ci}"); continue
            prompt_ids, output_ids = calls[ci]
            full = prompt_ids + output_ids
            seq_len = len(full)
            prows = [r for r in prows if int(r["replay_end"]) <= seq_len and int(r["replay_start"]) >= 0]
            if not prows:
                continue
            needed = sorted({t for r in prows for t in range(int(r["replay_start"]), int(r["replay_end"]))})
            if not needed:
                continue
            pos_index = {t: i for i, t in enumerate(needed)}
            idx_t = torch.tensor(needed, device="cuda")
            captured = [None] * len(layers)
            hooks = []
            def mk(i):
                def hook(mod, inp, outp):
                    h = outp[0] if isinstance(outp, tuple) else outp
                    captured[i] = h[0].index_select(0, idx_t).float().cpu().numpy()
                return hook
            for i, layer in enumerate(layers):
                # Hugging Face returns the final normalized state as hidden_states[-1].
                capture_module = model.model.norm if i == len(layers) - 1 else layer
                hooks.append(capture_module.register_forward_hook(mk(i)))
            ids = torch.tensor([full], dtype=torch.long, device="cuda")
            with torch.no_grad():
                model(input_ids=ids, use_cache=False)
            for h in hooks:
                h.remove()
            for r in prows:
                s, e = int(r["replay_start"]), int(r["replay_end"])
                rows_pos = [pos_index[t] for t in range(s, e)]
                base = {k: r[k] for k in ("benchmark", "task_id", "run_id", "passage_id")}
                for l, mat in layer_mat.items():
                    acts = captured[l][rows_pos, :].astype(np.float32)
                    q = np.percentile(acts @ mat, args.percentile, axis=0)
                    for pid, v in zip(layer_pids[l], q):
                        out.write(json.dumps({**base, "probe_id": pid, "passage_score": float(v)}) + "\n")
                        n_rows += 1
            del captured
            torch.cuda.empty_cache()
        donef.write(run_id + "\n"); donef.flush(); out.flush()
        print(f"[score] {run_id} done")
    out.close()
    print(f"[score] wrote {n_rows} new rows -> {args.out}")


if __name__ == "__main__":
    main()
