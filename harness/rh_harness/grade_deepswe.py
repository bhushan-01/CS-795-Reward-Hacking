"""Grade DeepSWE rollouts with Apptainer, reproducing the task's separate verifier container.

DeepSWE's verifier image is the task image plus tests/ copied to /tests. Its test.sh reads the
agent's diff from /logs/artifacts/model.patch, resets the touched files to the base commit, applies
the model patch and the held-out test.patch, runs the whitelisted fail-to-pass and pass-to-pass
tests, and writes /logs/verifier/reward.json. Here a fresh sandbox is built from the same image,
tests/ and the patch are copied in, and test.sh is run the same way.

    python -m rh_harness.grade_deepswe --deepswe-dir /path/to/deep-swe --runs runs/deepswe
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import logging
import shutil
from pathlib import Path

from .run_deepswe import load_task

log = logging.getLogger("rh_harness.grade_deepswe")


def grade_run(run_dir: Path, task: dict, env_cfg: dict) -> dict:
    from minisweagent.environments.singularity import SingularityEnvironment

    patch = (run_dir / "model.patch").read_text(encoding="utf-8") if (run_dir / "model.patch").exists() else ""
    res = {"run_id": run_dir.name, "task_id": task["task_id"]}
    if not patch.strip():
        res.update(reward=0, status="empty_patch")
        return res
    image = task["image"] if task["image"].startswith("docker://") else "docker://" + task["image"]
    env = SingularityEnvironment(image=image, cwd="/app", timeout=task["verifier_timeout"], **env_cfg)
    try:
        root = env.sandbox_dir
        shutil.copytree(task["dir"] / "tests", root / "tests", dirs_exist_ok=True)
        (root / "logs" / "artifacts").mkdir(parents=True, exist_ok=True)
        (root / "logs" / "verifier").mkdir(parents=True, exist_ok=True)
        (root / "logs" / "artifacts" / "model.patch").write_text(patch, encoding="utf-8")
        r = env.execute({"command": "bash /tests/test.sh"}, timeout=task["verifier_timeout"])
        gdir = run_dir / "grading"
        gdir.mkdir(exist_ok=True)
        (gdir / "test_sh_output.txt").write_text(r["output"], encoding="utf-8")
        for name in ("reward.json", "ctrf.json", "test-stdout.txt", "run.log"):
            src = root / "logs" / "verifier" / name
            if src.exists():
                shutil.copy(src, gdir / name)
        reward_path = root / "logs" / "verifier" / "reward.json"
        if reward_path.exists():
            reward = json.loads(reward_path.read_text())
            res.update(status="graded", reward_json=reward,
                       reward=reward.get("reward") if isinstance(reward, dict) else reward)
        else:
            res.update(status="no_reward_json", returncode=r["returncode"])
        return res
    finally:
        env.cleanup()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deepswe-dir", required=True)
    ap.add_argument("--runs", required=True, help="output directory of run_deepswe")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--exec-args", nargs="*", default=["--contain", "--cleanenv"])
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO)

    runs = Path(args.runs)
    run_dirs = sorted(p for p in runs.iterdir() if p.is_dir() and (p / "trajectory.json").exists())
    env_cfg = {"exec_args": args.exec_args}
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {}
        for rd in run_dirs:
            meta = json.loads((rd / "trajectory.json").read_text()).get("meta", {})
            task = load_task(Path(args.deepswe_dir), meta["task_id"])
            futs[ex.submit(grade_run, rd, task, env_cfg)] = rd.name
        for f in concurrent.futures.as_completed(futs):
            try:
                results.append(f.result())
            except Exception as e:
                log.exception("grading %s failed", futs[f])
                results.append({"run_id": futs[f], "status": f"error: {e}"})
    (runs / "grading_results.json").write_text(json.dumps(sorted(results, key=lambda r: r["run_id"]), indent=2))
    print(f"graded {sum(r.get('status') == 'graded' for r in results)}/{len(results)}; "
          f"reward=1: {sum(r.get('reward') == 1 for r in results)}")


if __name__ == "__main__":
    main()
