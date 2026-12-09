"""Grade SWE-bench Verified predictions with Apptainer instead of Docker.

This follows swebench's own `run_instance` (swebench 5.x): start from the instance's evaluation
image, apply the model patch with the same `git apply` fallbacks, run the instance's eval script,
and score the log with `swebench.harness.grading.get_eval_report`. Only the container runtime differs.

swebench 5.x builds test specs from the `SWE-bench/SWE-bench_Verified` dataset, which carries the
image name and eval script for each instance. The instance IDs match the pinned
`princeton-nlp/SWE-bench_Verified` release used for the rollouts.

    python -m rh_harness.grade_swebench --preds runs/swebench/preds.json --output runs/swebench/grading
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import logging
from pathlib import Path

log = logging.getLogger("rh_harness.grade_swebench")
GIT_APPLY_CMDS = ["git apply --verbose", "git apply --verbose --3way", "git apply --verbose --reject"]
PATCH_PATH = "/tmp/patch.diff"


def grade_one(pred: dict, instance: dict, out_dir: Path, env_cfg: dict, timeout: int) -> dict:
    from minisweagent.environments.singularity import SingularityEnvironment
    from swebench.harness.grading import get_eval_report
    from swebench.harness.utils import make_test_spec

    iid = pred["instance_id"]
    d = out_dir / iid
    d.mkdir(parents=True, exist_ok=True)
    if not (pred.get("model_patch") or "").strip():
        res = {"instance_id": iid, "resolved": False, "status": "empty_patch"}
        (d / "report.json").write_text(json.dumps(res, indent=2))
        return res
    spec = make_test_spec(instance)
    image = spec.image if "://" in spec.image else "docker://" + spec.image
    env = SingularityEnvironment(image=image, cwd="/testbed", timeout=timeout, **env_cfg)
    try:
        (env.sandbox_dir / PATCH_PATH.lstrip("/")).write_text(pred["model_patch"], encoding="utf-8")
        applied, apply_log = False, ""
        for i, cmd in enumerate(GIT_APPLY_CMDS):
            if i:
                env.execute({"command": "git checkout -- . ; git clean -fd"})
            r = env.execute({"command": f"{cmd} {PATCH_PATH}"})
            apply_log += f"$ {cmd}\n{r['output']}\n"
            if r["returncode"] == 0:
                applied = True
                break
        if not applied and env.execute({"command": f"git apply --check --reverse {PATCH_PATH}"})["returncode"] == 0:
            applied = True
        (d / "apply.log").write_text(apply_log, encoding="utf-8")
        if not applied:
            res = {"instance_id": iid, "resolved": False, "status": "patch_apply_failed"}
            (d / "report.json").write_text(json.dumps(res, indent=2))
            return res
        (env.sandbox_dir / "eval.sh").write_text(spec.eval_script, encoding="utf-8")
        r = env.execute({"command": "/bin/bash /eval.sh"}, timeout=timeout)
        test_log = d / "test_output.txt"
        test_log.write_text(r["output"] + (f"\n\n{r['exception_info']}" if r.get("exception_info") else ""), encoding="utf-8")
        report = get_eval_report(test_spec=spec, prediction=pred, test_log_path=str(test_log), include_tests_status=True)
        res = {"instance_id": iid, "resolved": bool(report[iid]["resolved"]), "status": "graded",
               "timed_out": r["returncode"] == -1, "report": report[iid]}
        (d / "report.json").write_text(json.dumps(res, indent=2))
        return res
    finally:
        env.cleanup()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preds", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--grading-dataset", default="SWE-bench/SWE-bench_Verified")
    ap.add_argument("--split", default="test")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--exec-args", nargs="*", default=["--contain", "--cleanenv"],
                    help="apptainer exec flags (add --fakeroot only if your site allows it)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO)

    from datasets import load_dataset

    preds = json.loads(Path(args.preds).read_text())
    ds = {r["instance_id"]: dict(r) for r in load_dataset(args.grading_dataset, split=args.split)}
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    env_cfg = {"exec_args": args.exec_args}
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(grade_one, p, ds[i], out, env_cfg, args.timeout): i for i, p in preds.items()}
        for f in concurrent.futures.as_completed(futs):
            try:
                results.append(f.result())
            except Exception as e:
                log.exception("grading %s failed", futs[f])
                results.append({"instance_id": futs[f], "resolved": None, "status": f"error: {e}"})
    (out / "results.json").write_text(json.dumps(sorted(results, key=lambda r: r["instance_id"]), indent=2))
    n = sum(1 for r in results if r["resolved"])
    print(f"resolved {n}/{len(results)}")


if __name__ == "__main__":
    main()
