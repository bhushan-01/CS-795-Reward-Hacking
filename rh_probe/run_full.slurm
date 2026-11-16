#!/bin/bash
#SBATCH --job-name=rhprobe
#SBATCH --partition=gpuq
#SBATCH --qos=gpu
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:A100.80gb:1
#SBATCH --mem=96G
#SBATCH --time=0-03:00:00
#SBATCH --output=rhprobe_%j.out

set -e
cd "${SLURM_SUBMIT_DIR:?Submit this job from the probe directory}"
module load python/3.11.7-cx
source "${RHPROBE_VENV:-.venv}/bin/activate"
export HF_HOME="${HF_HOME:-/scratch/$USER/hf_cache}"
export HF_HUB_OFFLINE=1          # use the model already downloaded

echo "=== GPU check ==="
python -c "import torch; print('GPU visible:', torch.cuda.is_available())"

echo "=== runtime on REAL conversation lengths + versions (Joseph #3/#4) ==="
python -m src.model_utils --model Qwen/Qwen3-32B --data data/dataset_pairs.jsonl

echo "=== real pairs: extract (native tool role, span fail-loud) + probe ==="
python run_lazy.py --model Qwen/Qwen3-32B --data data/dataset_pairs.jsonl --chat-template --acts data/dataset_activations.npz
