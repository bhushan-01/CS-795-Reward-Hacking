# Running rhprobe on GMU Hopper

Your ORC account is active. Put EVERYTHING in `/scratch/$USER` — your home
folder is capped at 60GB and the model alone is ~65GB.

Easy alternative to the terminal: the browser portal at
https://ondemand.orc.gmu.edu (log in with your NetID). It lets you upload
files, open a shell (Clusters -> Hopper Shell Access), and even run VSCode in
the browser (Interactive Apps -> Code Server).

## 1. Log in  (on the GMU VPN, GENERAL group)
```
ssh <netID>@hopper.orc.gmu.edu
```
You land on a login node, e.g. `[<netID>@hopper1 ~]$`.

## 2. Put the code in scratch
From your Mac:
```
scp ~/Downloads/rhprobe_starter.zip <netID>@hopper.orc.gmu.edu:/scratch/<netID>/
```
Then on Hopper:
```
cd /scratch/$USER
unzip rhprobe_starter.zip
cd rhprobe
```

## 3. Python env + download the model  (on the login node)
```
module avail python            # pick a 3.11.x from the list
module load python/3.11.x      # <-- use the real version it shows
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export HF_HOME=/scratch/$USER/hf_cache
pip install -U "huggingface_hub[cli]"
hf download Qwen/Qwen3-32B      # ~65GB, one time
```

## 4. Run on the A100  (batch job — a full A100 is batch-only here)
Open `run_hopper.slurm`, change the `module load python/...` line to match
step 3, then submit from the directory containing the script (`rh_probe/`
in the GitHub checkout). The script uses `.venv` in that directory by default.
Set `RHPROBE_VENV` to an absolute path to reuse an existing environment, and set
`HF_HOME` to reuse a different cache, such as `/projects/cs795/reward-hacking/hf_cache`.
```
sbatch run_hopper.slurm
squeue -u $USER                # R = running, PD = waiting in queue
cat rhprobe_*.out              # your results when it finishes
```

## Success looks like
`rhprobe_<jobid>.out` contains:
```
GPU visible: True
... resource numbers: num_layers=64, hidden_dim=5120, seconds_per_forward, peak_gpu_gb ...
[extract] saved activations (12, 64, 5120) (N, layers, hidden) -> activations.npz
[eval] best layer = ..  AUROC = ..
```
`(12, 64, 5120)` is the real Qwen3-32B shape = your Week 1 resource deliverable.
(The toy AUROC is meaningless — 6 hand-made pairs — it only proves the pipeline
runs on the real model. Real numbers come from Dilara's pairs.)

## When something breaks
Clusters always throw an error the first time. Copy the text from
`rhprobe_<jobid>.out` (or the terminal) and send it over — that's the whole
debugging loop.
