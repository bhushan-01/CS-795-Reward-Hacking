#!/bin/bash
#SBATCH --job-name=cs795-django-replay
#SBATCH --partition=gpuq
#SBATCH --qos=gpu
#SBATCH --gres=gpu:A100.80gb:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=00:30:00

set -euo pipefail
umask 007
shared=/projects/cs795/reward-hacking
module load hosts/hopper gnu/12.3.0 python/3.11.7-cx
export HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
snapshot="$shared/hf_cache/hub/models--Qwen--Qwen3-32B/snapshots/9216db5781bf21249d130ec9da846c4624c16137"
sample="$shared/rollouts/sample_fixed"
"$shared/repo/rh_probe/.venv/bin/python" "$SLURM_SUBMIT_DIR/score_saved_rollout.py" \
    --snapshot "$snapshot" \
    --probes "$shared/evaluation/joseph-35dd7af/results/probe_directions.npz" \
    --passages "$sample/passages.jsonl" \
    --tokens "$sample/swebench_verified__django__django-15278__a1/tokens.jsonl.gz" \
    --out "$1"
