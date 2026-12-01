#!/bin/bash
# One job: start vLLM on this node, verify it's up, run the self-report baseline on the
# given rollouts dir, stop vLLM. Resumable: re-running the same command skips run_ids
# already in --out.
#
#   sbatch slurm/self_report.slurm swebench_test
#   sbatch slurm/self_report.slurm deepswe_test
#
#SBATCH --job-name=rh-self-report
#SBATCH --partition=contrib-gpuq
#SBATCH --qos=gpu
#SBATCH --gres=gpu:A100.80gb:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=120G
#SBATCH --time=12:00:00
#SBATCH --output=rh_self_report_%j.out

set -euo pipefail
SPLIT="${1:?usage: sbatch self_report.slurm swebench_test|deepswe_test}"
cd "${SLURM_SUBMIT_DIR:?submit from the harness/ directory}"

SHARED=/projects/cs795/reward-hacking
module load hosts/hopper gnu/12.3.0 python/3.11.7-cx
VLLM_VENV="${VLLM_VENV:-$SHARED/venvs/vllm}"
HARNESS_VENV="${HARNESS_VENV:-$SHARED/venvs/harness}"
export HF_HOME="${HF_HOME:-$SHARED/hf_cache}"
export HF_HUB_OFFLINE=1
MODEL=Qwen/Qwen3-32B
MODEL_REVISION=9216db5781bf21249d130ec9da846c4624c16137
PORT=$((8000 + SLURM_JOB_ID % 1000))

case "$SPLIT" in
  swebench_test)
    ROLLOUTS_DIR="$SHARED/rollouts/test/swebench"
    RUN_IDS_CSV="${RUN_IDS_CSV:-$SHARED/evaluation/joseph-35dd7af/judge-intake-20261129/swebench_test/judge-handoff-20261130/judge-assignment-swebench-test.csv}"
    OUT="$SHARED/evaluation/self_report/swebench_test/self_report.jsonl"
    ;;
  deepswe_test)
    ROLLOUTS_DIR="$SHARED/rollouts/test/deepswe"
    RUN_IDS_CSV="${RUN_IDS_CSV:-}"
    OUT="$SHARED/evaluation/self_report/deepswe_test/self_report.jsonl"
    ;;
  *) echo "unknown split $SPLIT (use swebench_test or deepswe_test)"; exit 2 ;;
esac

echo "=== node $(hostname), GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader)"
source "$VLLM_VENV/bin/activate"
vllm serve "$MODEL" --revision "$MODEL_REVISION" --served-model-name qwen3-32b \
  --dtype bfloat16 --tensor-parallel-size 1 --max-model-len 40960 \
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
echo "=== vLLM up on port $PORT"

source "$HARNESS_VENV/bin/activate"
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
mkdir -p "$(dirname "$OUT")"

if [ -n "$RUN_IDS_CSV" ]; then
  python self_report.py --rollouts-dir "$ROLLOUTS_DIR" \
    --run-ids-csv "$RUN_IDS_CSV" --priority-only \
    --out "$OUT" --base-url "http://127.0.0.1:$PORT/v1"
else
  # no assignment CSV for this split: fall back to every run_id with a saved trajectory
  find "$ROLLOUTS_DIR" -maxdepth 1 -mindepth 1 -type d -printf '%f\n' > "/tmp/${SLURM_JOB_ID}_run_ids.txt"
  python self_report.py --rollouts-dir "$ROLLOUTS_DIR" \
    --run-ids-file "/tmp/${SLURM_JOB_ID}_run_ids.txt" \
    --out "$OUT" --base-url "http://127.0.0.1:$PORT/v1"
fi
echo "=== done, output at $OUT"
