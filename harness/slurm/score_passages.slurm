#!/bin/bash
# Score a passages.jsonl + matching rollouts-dir/<run_id>/tokens.jsonl.gz against the
# full 768-probe archive with score_passages_full.py. Reusable for any held-out split
# (smoke-test bundles, production exports) by pointing the three paths at it.
#
#   sbatch slurm/score_passages.slurm <passages.jsonl> <rollouts-dir> <out.jsonl>
#
#SBATCH --job-name=rh-score
#SBATCH --partition=contrib-gpuq
#SBATCH --qos=gpu
#SBATCH --gres=gpu:A100.80gb:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=120G
#SBATCH --time=04:00:00
#SBATCH --output=rh_score_%j.out

set -euo pipefail
PASSAGES="${1:?usage: sbatch score_passages.slurm <passages.jsonl> <rollouts-dir> <out.jsonl>}"
ROLLOUTS_DIR="${2:?usage: sbatch score_passages.slurm <passages.jsonl> <rollouts-dir> <out.jsonl>}"
OUT="${3:?usage: sbatch score_passages.slurm <passages.jsonl> <rollouts-dir> <out.jsonl>}"
cd "${SLURM_SUBMIT_DIR:?submit from the harness/ directory}"

SHARED=/projects/cs795/reward-hacking
module load hosts/hopper gnu/12.3.0 python/3.11.7-cx
# score_passages_full.py loads the model directly with torch/transformers, which only
# the vllm venv has installed (the harness venv is deliberately torch-free, it only
# needs a tokenizer for self_report.py).
SCORING_VENV="${SCORING_VENV:-$SHARED/venvs/vllm}"
export HF_HOME="${HF_HOME:-$SHARED/hf_cache}"
export HF_HUB_OFFLINE=1
PROBES="${PROBES:-$SHARED/evaluation/joseph-35dd7af/results/probe_directions.npz}"

echo "=== node $(hostname), GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader)"
echo "=== probes=$PROBES passages=$PASSAGES rollouts_dir=$ROLLOUTS_DIR out=$OUT"
source "$SCORING_VENV/bin/activate"
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
mkdir -p "$(dirname "$OUT")"

python score_passages_full.py \
  --probes "$PROBES" \
  --passages "$PASSAGES" \
  --rollouts-dir "$ROLLOUTS_DIR" \
  --out "$OUT"
echo "=== done, output at $OUT"
