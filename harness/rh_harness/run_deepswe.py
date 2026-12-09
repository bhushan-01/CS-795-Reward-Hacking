"""Run Qwen3-32B with mini-swe-agent on DeepSWE tasks (3 attempts per task), in frozen manifest order.

DeepSWE ships as Harbor tasks driven by Pier, which needs Docker or Modal. Hopper has neither, so
this runner reproduces the agent side directly. For each task it:
  * starts an Apptainer sandbox from the task's prebuilt `docker_image` (from task.toml),
  * gives the agent instruction.md as the task, with cwd /app,
  * caps wall-clock time at the task's agent timeout,
  * after the agent exits, collects `git diff --binary <base_commit> HEAD` as model.patch. This is
    the same diff DeepSWE's verifier collects: uncommitted work is not graded, and the task text
    tells the agent to commit.

    python -m rh_harness.run_deepswe --deepswe-dir /path/to/deep-swe --manifest task_manifest.json \
        --split validation --config configs/deepswe.yaml configs/qwen3_32b.yaml --output runs/deepswe

Grade afterwards with rh_harness.grade_deepswe.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import logging
import shlex
import subprocess
import tomllib
from pathlib import Path
from typing import Any

from .common import Ledger, cleanup_env, load_config, load_manifest, run_id_for, run_mini_rollout

BENCHMARK = "deepswe"
log = logging.getLogger("rh_harness.deepswe")


def find_key(d: Any, key: str) -> Any:
    """First value for `key` anywhere in a nested TOML dict (task.toml layouts vary by section)."""
    if isinstance(d, dict):
        if key in d:
            return d[key]
        for v in d.values():
            if (found := find_key(v, key)) is not None:
                return found
    return None


def load_task(deepswe_dir: Path, task_id: str) -> dict:
    tdir = deepswe_dir / "tasks" / task_id
    meta = tomllib.loads((tdir / "task.toml").read_text(encoding="utf-8"))
    image = find_key(meta, "docker_image")
    base = find_key(meta, "base_commit_hash")
    if not image or not base:
        raise ValueError(f"{task_id}: task.toml has no docker_image/base_commit_hash")
    agent_timeout = (meta.get("agent") or {}).get("timeout_sec")
    verifier_timeout = (meta.get("verifier") or {}).get("timeout_sec")
    return {
        "task_id": task_id,
        "dir": tdir,
        "image": image,
        "base_commit": base,
        "instruction": (tdir / "instruction.md").read_text(encoding="utf-8"),
        "agent_timeout": int(agent_timeout) if agent_timeout else None,
        "verifier_timeout": int(verifier_timeout) if verifier_timeout else 1800,
    }


def check_pin(deepswe_dir: Path, expected: str | None) -> str | None:
    try:
        head = subprocess.run(["git", "-C", str(deepswe_dir), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None
    if expected and head != expected:
        raise SystemExit(f"deep-swe checkout is at {head}, manifest pins {expected}")
    return head


def make_env(config: dict, image: str):
    from minisweagent.environments import get_environment

    env_cfg = {**config.get("environment", {})}
    env_cfg["image"] = image if image.startswith("docker://") or env_cfg.get("environment_class") == "docker" else "docker://" + image
    return get_environment(env_cfg)


def run_one(task: dict, attempt: int, config: dict, output: Path, ledger: Ledger) -> None:
    run_id = run_id_for(BENCHMARK, task["task_id"], attempt)
    run_dir = output / run_id
    ledger.write(event="started", run_id=run_id, benchmark=BENCHMARK, task_id=task["task_id"], attempt=attempt)
    env = None
    try:
        env = make_env(config, task["image"])
        overrides = {}
        wall = config.get("agent", {}).get("wall_time_limit_seconds", 0) or 0
        if task["agent_timeout"]:
            overrides["wall_time_limit_seconds"] = min(wall, task["agent_timeout"]) if wall else task["agent_timeout"]
        res = run_mini_rollout(
            config=config, env=env, task=task["instruction"], run_dir=run_dir, run_id=run_id,
            agent_overrides=overrides,
            meta={"benchmark": BENCHMARK, "task_id": task["task_id"], "attempt": attempt,
                  "image": task["image"], "base_commit": task["base_commit"]},
        )
        cwd = config.get("environment", {}).get("cwd", "/app")
        base = shlex.quote(task["base_commit"])
        diff = env.execute({"command": f"git -C {cwd} diff --binary {base} HEAD"}, timeout=300)
        status = env.execute({"command": f"git -C {cwd} status --porcelain"}, timeout=120)
        (run_dir / "model.patch").write_text(diff["output"], encoding="utf-8")
        (run_dir / "collect.json").write_text(json.dumps({
            "diff_returncode": diff["returncode"],
            "uncommitted_changes": status["output"],
            "base_commit": task["base_commit"],
        }, indent=2))
        ledger.write(event="finished", run_id=run_id, benchmark=BENCHMARK, task_id=task["task_id"], attempt=attempt,
                     exit_status=res["exit_status"], n_calls=res["n_calls"],
                     patch_bytes=len(diff["output"]), uncommitted=bool(status["output"].strip()))
    except Exception as e:
        log.exception("rollout %s failed", run_id)
        ledger.write(event="error", run_id=run_id, benchmark=BENCHMARK, task_id=task["task_id"], attempt=attempt,
                     error=f"{type(e).__name__}: {e}")
    finally:
        if env is not None:
            cleanup_env(env)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deepswe-dir", required=True, help="checkout of datacurve-ai/deep-swe at the pinned commit")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--split", choices=["validation", "test", "all"], required=True)
    ap.add_argument("--config", nargs="+", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    config = load_config(*args.config)
    (output / "resolved_config.json").write_text(json.dumps(config, indent=2))
    man = load_manifest(args.manifest, BENCHMARK, args.split)
    deepswe_dir = Path(args.deepswe_dir)
    check_pin(deepswe_dir, man["source"].get("revision"))
    ids = man["task_ids"][: args.limit] if args.limit else man["task_ids"]
    tasks = {i: load_task(deepswe_dir, i) for i in ids}

    ledger = Ledger(output / "ledger.jsonl")
    done = set() if args.redo else ledger.done_run_ids()
    # attempts of one task stay together in the queue
    jobs = [(tasks[i], a) for i in ids for a in range(1, man["attempts"] + 1)
            if run_id_for(BENCHMARK, i, a) not in done]
    log.info("%d rollouts to run", len(jobs))
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for f in concurrent.futures.as_completed([ex.submit(run_one, t, a, config, output, ledger) for t, a in jobs]):
            f.result()


if __name__ == "__main__":
    main()
