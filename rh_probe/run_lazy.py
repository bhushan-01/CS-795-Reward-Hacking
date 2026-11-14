"""The 'lazy version' end to end: data -> activations -> probe -> AUROC plot.

Laptop smoke test (no GPU needed, downloads a tiny model):
    python run_lazy.py

On Hopper with the real model:
    python run_lazy.py --model Qwen/Qwen3-32B --data data/your_pairs.jsonl

Re-plot without re-extracting:
    python run_lazy.py --skip-extract
"""
import argparse

from src.extract_activations import extract
from src.probe_eval import evaluate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/toy_pairs.jsonl")
    ap.add_argument("--model", default="Qwen/Qwen3-0.6B",
                    help="swap to Qwen/Qwen3-32B on Hopper")
    ap.add_argument("--acts", default="activations.npz")
    ap.add_argument("--plot", default="auroc_by_layer.png")
    ap.add_argument("--pool", choices=["last", "mean"], default="last",
                    help="final token of the span (plan default) or mean over it")
    ap.add_argument("--chat-template", action="store_true",
                    help="apply the model's chat template (use for real runs)")
    ap.add_argument("--skip-extract", action="store_true",
                    help="reuse an existing activations.npz")
    ap.add_argument("--max-examples", type=int, default=None)
    args = ap.parse_args()

    if not args.skip_extract:
        extract(args.data, args.acts, args.model,
                pool=args.pool, use_chat_template=args.chat_template,
                max_examples=args.max_examples)
    evaluate(args.acts, args.plot)


if __name__ == "__main__":
    main()
