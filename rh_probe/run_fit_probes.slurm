#!/bin/bash
#SBATCH --job-name=cs795-fit-probes
#SBATCH --partition=normal
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:45:00
#SBATCH --output=cs795-fit-probes-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submit this job from the repository root}"
if [[ $# -ne 2 ]]; then
    echo "Usage: sbatch rh_probe/run_fit_probes.slurm ACTIVATIONS_NPZ OUTPUT_DIR" >&2
    exit 2
fi

module load hosts/hopper gnu/12.3.0 python/3.11.7-cx
if [[ -n "${RHPROBE_VENV:-}" ]]; then
    source "$RHPROBE_VENV/bin/activate"
fi
export OPENBLAS_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export MKL_NUM_THREADS="$SLURM_CPUS_PER_TASK"

python rh_probe/fit_full_probes.py --activations "$1" --out-dir "$2"
