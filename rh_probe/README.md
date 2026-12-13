# rhprobe — reward-hacking probe starter kit (Bhushan's part)

Run the commands below from this folder (`rh_probe/` in the GitHub checkout). For the full study, see the [team guides](../team-notes/guides/).

The "lazy version" of the pipeline, end to end:
**conversation pairs -> model activations -> difference-of-means probe -> AUROC by layer.**

It runs on a laptop with a tiny model so you are not blocked on Hopper, then
swaps to Qwen3-32B by changing one flag.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate   # optional
pip install -r requirements.txt
```

## Prove the math works (no model, 2 seconds)
```bash
python tests/test_synthetic.py
# -> "OK: probe recovers the planted signal in the right layer."
```

## Run the whole thing on a tiny model (no GPU needed)
```bash
python run_lazy.py
# downloads Qwen3-0.6B, extracts activations from data/toy_pairs.jsonl,
# builds the probe, prints the best layer's AUROC, writes auroc_by_layer.png
```
With only 6 toy pairs the AUROC number is meaningless — this step only proves
the pipeline runs end to end. Real numbers come once you point it at real data.

## Run it for real on Hopper
```bash
# 1) measure resources for the actual model (Week 1 deliverable)
python -m src.model_utils --model Qwen/Qwen3-32B
#    -> prints num_layers, hidden_dim, seconds_per_forward, peak_gpu_gb,
#       bytes_per_example   (hand these to the team at the Week 1 checkpoint)

# 2) run the pipeline on real pairs (use the chat template for real runs)
python run_lazy.py --model Qwen/Qwen3-32B --data data/your_pairs.jsonl --chat-template
```

Extraction takes the activation at the **final token of the span** by default
(`--pool last`, matching the Week 1 plan; `--pool mean` is also available). The
run prints an `[inspect]` line for the first couple of examples showing the
decoded tokens it actually selected — check these with Joseph to confirm the
span maps to the right text before scaling up.

## Files
- `run_lazy.py` — the end-to-end entry point.
- `src/model_utils.py` — load the frozen model; measure time / memory / storage.
- `src/extract_activations.py` — pull activations at the tagged span, save to `.npz`. **This is your core piece.**
- `src/probe_eval.py` — difference-of-means probe + AUROC + plot (Joseph's design).
- `data/toy_pairs.jsonl` — 6 hand-made pairs so the pipeline runs with zero setup.
- `schema.md` — the shared data format to agree on with Joseph.
- `tests/test_synthetic.py` — checks the probe math with fake activations.

## Your Week 1 checklist (Oct 19–25)
- [ ] Confirm Hopper access + how much GPU memory you get.
- [ ] `pip install -r requirements.txt`, then `python tests/test_synthetic.py` passes.
- [ ] `python run_lazy.py` works on the tiny model (pipeline is alive).
- [ ] Load Qwen3-32B and run `src/model_utils.py` to get real resource numbers.
- [ ] Agree the `schema.md` format with Joseph (esp. mean vs per-token activations).
- [ ] Save a few real rollouts + extract activations from one short example.

## What this intentionally skips (do later)
The benchmark rollouts (SWE-bench / DeepSWE / ImpossibleBench), the Gemini
judge, the monitor and self-report baselines, the matched-FPR comparison, and
the full 5,285 conversations. None of that is needed to show the core idea works.
