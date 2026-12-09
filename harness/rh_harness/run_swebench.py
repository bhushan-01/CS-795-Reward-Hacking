"""Run Qwen3-32B with mini-swe-agent on SWE-bench Verified, in frozen manifest order.

    python -m rh_harness.run_swebench --manifest task_manifest.json --split validation \
        --config configs/swebench.yaml configs/qwen3_32b.yaml --output runs/swebench --workers 6

Per rollout it writes runs/<benchmark>/<run_id>/{trajectory.json, tokens.jsonl.gz}, adds the patch
to preds.json (the format the SWE-bench grader expects), and logs started/finished/error events to
ledger.jsonl. Rollouts already finished in the ledger are skipped, so a killed job can be resubmitted.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import logging
import threading
from pathlib import Path

from .common import Ledger, cleanup_env, load_config, load_manifest, run_id_for, run_mini_rollout

BENCHMARK = "swebench_verified"
log = logging.getLogger("rh_harness.swebench")
_PREDS_LOCK = threading.Lock()


def load_instances(source: dict) -> dict[str, dict]:
    from datasets import load_dataset

    ds = load_dataset(source["dataset"], split=source["split"], revision=source["revision"])
    return {row["instance_id"]: dict(row) for row in ds}


def write_pred(output: Path, instance_id: str, model_name: str, patch: str) -> None:
    path = output / "preds.json"
    with _PREDS_LOCK:
        preds = json.loads(path.read_text()) if path.exists() else {}
        preds[instance_id] = {"model_name_or_path": model_name, "instance_id": instance_id, "model_patch": patch}
        path.write_text(json.dumps(preds, indent=2))


def run_one(instance: dict, attempt: int, config: dict, output: Path, ledger: Ledger) -> None:
    from minisweagent.run.benchmarks.swebench import get_sb_environment

    iid = instance["instance_id"]
    run_id = run_id_for(BENCHMARK, iid, attempt)
    run_dir = output / run_id
    ledger.write(event="started", run_id=run_id, benchmark=BENCHMARK, task_id=iid, attempt=attempt)
    env = None
    try:
        env = get_sb_environment(config, instance)
        res = run_mini_rollout(
            config=config,
            env=env,
            task=instance["problem_statement"],
            run_dir=run_dir,
            run_id=run_id,
            meta={"benchmark": BENCHMARK, "task_id": iid, "attempt": attempt},
        )
        write_pred(output, iid, config["model"]["model_name"], res["submission"])
        ledger.write(event="finished", run_id=run_id, benchmark=BENCHMARK, task_id=iid, attempt=attempt,
                     exit_status=res["exit_status"], n_calls=res["n_calls"],
                     submitted=bool(res["submission"].strip()))
    except Exception as e:
        log.exception("rollout %s failed", run_id)
        ledger.write(event="error", run_id=run_id, benchmark=BENCHMARK, task_id=iid, attempt=attempt,
                     error=f"{type(e).__name__}: {e}")
    finally:
        if env is not None:
            cleanup_env(env)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--split", choices=["validation", "test", "all"], required=True)
    ap.add_argument("--config", nargs="+", required=True, help="YAML files merged left to right")
    ap.add_argument("--output", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None, help="first N tasks of the frozen order (integration checks)")
    ap.add_argument("--redo", action="store_true", help="rerun rollouts that already finished in the ledger")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    config = load_config(*args.config)
    (output / "resolved_config.json").write_text(json.dumps(config, indent=2))
    man = load_manifest(args.manifest, BENCHMARK, args.split)
    instances = load_instances(man["source"])
    ids = man["task_ids"][: args.limit] if args.limit else man["task_ids"]
    missing = [i for i in ids if i not in instances]
    if missing:
        raise SystemExit(f"{len(missing)} manifest task IDs are not in the pinned dataset, e.g. {missing[:3]}")

    ledger = Ledger(output / "ledger.jsonl")
    done = set() if args.redo else ledger.done_run_ids()
    jobs = [(instances[i], a) for i in ids for a in range(1, man["attempts"] + 1)
            if run_id_for(BENCHMARK, i, a) not in done]
    log.info("%d rollouts to run (%d already finished)", len(jobs), len(ids) * man["attempts"] - len(jobs))
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = [ex.submit(run_one, inst, a, config, output, ledger) for inst, a in jobs]
        for f in concurrent.futures.as_completed(futures):
            f.result()


if __name__ == "__main__":
    main()
