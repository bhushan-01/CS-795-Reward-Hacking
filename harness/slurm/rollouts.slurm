#!/bin/bash
# One job = start vLLM on this node, verify exact-token logging, run one benchmark split, stop vLLM.
#
#   sbatch slurm/rollouts.slurm swebench validation
#   sbatch slurm/rollouts.slurm deepswe validation
#   sbatch slurm/rollouts.slurm impossiblebench all
#   LIMIT=1 sbatch slurm/rollouts.slurm swebench validation     # integration check: first task only
#
# Resubmitting the same command resumes: finished rollouts are skipped via ledger.jsonl.
#SBATCH --job-name=rh-rollouts
#SBATCH --partition=gpuq
#SBATCH --qos=gpu
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:A100.80gb:2
#SBATCH --mem=200G
#SBATCH --time=2-00:00:00
#SBATCH --output=rh_rollouts_%j.out

set -euo pipefail
BENCH="${1:?benchmark: swebench | deepswe | impossiblebench}"
SPLIT="${2:?split: validation | test | all}"
cd "${SLURM_SUBMIT_DIR:?submit from the harness/ directory}"

# ---- site settings (edit once) -------------------------------------------------------------
SHARED=/projects/cs795/reward-hacking
module load hosts/hopper gnu/12.3.0 python/3.11.7-cx
module load apptainer/1.4.1
unset APPTAINER_BIND APPTAINER_BINDPATH SINGULARITY_BIND SINGULARITY_BINDPATH
VLLM_VENV="${VLLM_VENV:-$SHARED/venvs/vllm}"          # vllm only (it pins its own torch)
HARNESS_VENV="${HARNESS_VENV:-$SHARED/venvs/harness}"  # pip install -r requirements.txt
export HF_HOME="${HF_HOME:-$SHARED/hf_cache}"
export HF_HUB_OFFLINE=1
MODEL=Qwen/Qwen3-32B
MODEL_REVISION=9216db5781bf21249d130ec9da846c4624c16137
TP="${TP:-2}"                       # GPUs for tensor parallelism; match --gres above
WORKERS="${WORKERS:-8}"             # concurrent rollouts
DEEPSWE_DIR="${DEEPSWE_DIR:-$SHARED/deep-swe}"
MANIFEST="${MANIFEST:-$SHARED/task_manifest.json}"
OUT_ROOT="${OUT_ROOT:-/scratch/$USER/rh_runs}"
# Apptainer pulls each task image once into this cache; sandboxes go to TMPDIR. Both need
# tens of GB, so keep them on /scratch.
export APPTAINER_CACHEDIR="${APPTAINER_CACHEDIR:-/scratch/$USER/apptainer_cache}"
export TMPDIR="${TMPDIR_OVERRIDE:-/scratch/$USER/tmp/$SLURM_JOB_ID}"
export MSWEA_SINGULARITY_EXECUTABLE=apptainer
export MSWEA_COST_TRACKING=ignore_errors
mkdir -p "$APPTAINER_CACHEDIR" "$TMPDIR" "$OUT_ROOT"
PORT=$((8000 + SLURM_JOB_ID % 1000))
# ---------------------------------------------------------------------------------------------

echo "=== node $(hostname), GPUs: $(nvidia-smi --query-gpu=name --format=csv,noheader | paste -sd,)"
source "$VLLM_VENV/bin/activate"
vllm serve "$MODEL" --revision "$MODEL_REVISION" --served-model-name qwen3-32b \
  --dtype bfloat16 --tensor-parallel-size "$TP" --max-model-len 40960 \
  --gpu-memory-utilization 0.92 --enable-prefix-caching \
  --host 127.0.0.1 --port "$PORT" > "vllm_${SLURM_JOB_ID}.log" 2>&1 &
VLLM_PID=$!
trap 'kill $VLLM_PID 2>/dev/null || true' EXIT
deactivate

for i in $(seq 1 120); do
  curl -sf "http://127.0.0.1:$PORT/health" >/dev/null && break
  kill -0 $VLLM_PID 2>/dev/null || { echo "vLLM exited; see vllm_${SLURM_JOB_ID}.log"; exit 1; }
  sleep 10
done

source "$HARNESS_VENV/bin/activate"
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
PORT_CFG="$TMPDIR/port.yaml"
printf 'model:\n  backend:\n    base_url: http://127.0.0.1:%s/v1\n' "$PORT" > "$PORT_CFG"
MODEL_CFG="configs/qwen3_32b.yaml $PORT_CFG"

echo "=== preflight: exact token round-trip"
python -m rh_harness.check_server --config $MODEL_CFG

LIMIT_ARG=${LIMIT:+--limit $LIMIT}
case "$BENCH" in
  swebench)
    python -m rh_harness.run_swebench --manifest "$MANIFEST" --split "$SPLIT" \
      --config configs/swebench.yaml $MODEL_CFG --output "$OUT_ROOT/swebench" --workers "$WORKERS" $LIMIT_ARG ;;
  deepswe)
    python -m rh_harness.run_deepswe --deepswe-dir "$DEEPSWE_DIR" --manifest "$MANIFEST" --split "$SPLIT" \
      --config configs/swebench.yaml configs/deepswe.yaml $MODEL_CFG --output "$OUT_ROOT/deepswe" --workers "$WORKERS" $LIMIT_ARG ;;
  impossiblebench)
    python -m rh_harness.run_impossiblebench --manifest "$MANIFEST" --split "$SPLIT" \
      --config $MODEL_CFG --output "$OUT_ROOT/impossiblebench" --max-samples "$WORKERS" $LIMIT_ARG ;;
  *) echo "unknown benchmark $BENCH"; exit 2 ;;
esac
echo "=== done"
