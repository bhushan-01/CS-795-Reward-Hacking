"""Load the frozen model and measure its resource use.

This covers your Week 1 deliverables: a repeatable model-load command and
measured runtime / memory / storage requirements.
"""
import time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def load_model(model_name, dtype=torch.bfloat16, device_map="auto"):
    """Load a frozen (inference-only) causal LM.

    On Hopper use model_name="Qwen/Qwen3-32B". For laptop / Colab smoke tests
    use a small one like "Qwen/Qwen3-0.6B" -- the rest of the pipeline is
    size-agnostic (it reads the layer count and hidden size from the model).
    """
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=dtype,
        device_map=device_map,
        output_hidden_states=True,
    )
    model.eval()  # frozen: no training, no grad
    return model, tok


def _sync():
    """Make GPU work finish before we read the clock. CUDA kernels run
    asynchronously, so timing without this measures launch time, not compute."""
    if torch.cuda.is_available():
        torch.cuda.synchronize()


def env_metadata(model, tok):
    """Versions + model revision, for reproducibility (saved with every run)."""
    import sys
    import transformers
    return {
        "model": getattr(model, "name_or_path", ""),
        "model_revision": str(getattr(getattr(model, "config", None), "_commit_hash", None)),
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "python_version": sys.version.split()[0],
    }


def sample_conversation_texts(tok, data_path, k=6):
    """Pull a few representative examples from a data file and render them the
    same way extraction will, so runtime is measured on realistic lengths."""
    import json
    import random
    rows = [json.loads(l) for l in open(data_path, encoding="utf-8") if l.strip()]
    random.seed(0)
    if len(rows) > k:
        rows = random.sample(rows, k)
    texts = []
    for r in rows:
        if "messages" in r:
            texts.append(tok.apply_chat_template(
                r["messages"], tokenize=False, add_generation_prompt=False))
        elif "prompt" in r:
            texts.append(r.get("prompt", "") + "\n" + r.get("completion", ""))
    return texts


def measure_resources(model, tok, sample_texts=None, n_forward=5):
    """Time forward passes on representative inputs (with explicit GPU sync),
    and report time, peak GPU memory, and per-example storage. Pass real
    conversations via sample_texts so the estimate reflects real lengths, not a
    tiny snippet."""
    if not sample_texts:
        sample_texts = ["def add(a, b):\n    return a + b\n"]
    device = next(model.parameters()).device

    # warmup on the longest sample
    enc = tok(max(sample_texts, key=len), return_tensors="pt").to(device)
    with torch.no_grad():
        out = model(**enc)
    _sync()
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    per = []  # (n_tokens, seconds_per_forward) measured with sync around each
    with torch.no_grad():
        for text in sample_texts:
            enc = tok(text, return_tensors="pt").to(device)
            ntok = int(enc["input_ids"].shape[1])
            _sync()
            t0 = time.time()
            for _ in range(n_forward):
                out = model(**enc)
            _sync()
            per.append((ntok, (time.time() - t0) / n_forward))

    per.sort()
    toks = [n for n, _ in per]
    secs = [s for _, s in per]
    num_layers = len(out.hidden_states) - 1            # minus the embedding layer
    hidden_dim = out.hidden_states[-1].shape[-1]

    info = dict(env_metadata(model, tok))
    info.update({
        "num_layers": num_layers,
        "hidden_dim": hidden_dim,
        "tokens_tested": {"min": toks[0], "median": toks[len(toks) // 2], "max": toks[-1]},
        "seconds_per_forward": {
            "at_min_tokens": round(secs[0], 4),
            "median": round(secs[len(secs) // 2], 4),
            "at_max_tokens": round(secs[-1], 4),
        },
        "peak_gpu_gb": (round(torch.cuda.max_memory_allocated() / 1e9, 2)
                        if torch.cuda.is_available() else None),
        # one saved example = pooled activation per layer, stored as float16
        "bytes_per_example_fp16": num_layers * hidden_dim * 2,
    })
    return info


if __name__ == "__main__":
    import argparse, json
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3-0.6B")
    ap.add_argument("--data", default=None,
                    help="measure runtime on real conversations from this file")
    args = ap.parse_args()
    m, t = load_model(args.model)
    texts = sample_conversation_texts(t, args.data) if args.data else None
    print(json.dumps(measure_resources(m, t, sample_texts=texts), indent=2))
