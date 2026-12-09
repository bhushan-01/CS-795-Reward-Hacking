"""Shared pieces for the benchmark runners: config loading, the rollout ledger, the frozen
task manifest, and running one mini-swe-agent rollout with token logging."""

from __future__ import annotations

import copy
import json
import threading
import time
import traceback
from pathlib import Path
from typing import Any

import yaml

LEDGER_LOCK = threading.Lock()
TERMINAL_EVENTS = {"finished", "error"}


def load_config(*paths: str | Path) -> dict:
    """Recursively merge YAML files, later files winning."""
    from minisweagent.utils.serialize import recursive_merge

    configs = [yaml.safe_load(Path(p).read_text(encoding="utf-8")) or {} for p in paths]
    return recursive_merge(*configs)


def run_id_for(benchmark: str, task_id: str, attempt: int) -> str:
    safe = task_id.replace("/", "__")
    return f"{benchmark}__{safe}__a{attempt}"


class Ledger:
    """Append-only JSONL with one line per event (started / finished / error).
    The guide asks for every planned attempt to be traceable, including failures."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, **event: Any) -> None:
        event.setdefault("time", time.time())
        with LEDGER_LOCK, self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event) + "\n")

    def events(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def done_run_ids(self) -> set[str]:
        return {e["run_id"] for e in self.events() if e.get("event") in TERMINAL_EVENTS}


def load_manifest(path: str | Path, benchmark: str, split: str) -> dict:
    """Return {"task_ids": [...], "attempts": int, "source": {...}} for one benchmark/split.
    split is "validation", "test" or "all" (validation then test, in frozen order)."""
    man = json.loads(Path(path).read_text(encoding="utf-8"))
    b = man["benchmarks"][benchmark]
    if split == "all":
        ids = b["validation"] + b["test"]
    else:
        ids = b[split]
    return {"task_ids": ids, "attempts": b["attempts_per_task"], "source": b["source"]}


def run_mini_rollout(
    *,
    config: dict,
    env: Any,
    task: str,
    run_dir: Path,
    run_id: str,
    agent_overrides: dict | None = None,
    meta: dict | None = None,
) -> dict:
    """Run one mini-swe-agent rollout. Writes run_dir/trajectory.json and
    run_dir/tokens.jsonl.gz. Returns {"exit_status", "submission", "n_calls", ...}."""
    from minisweagent.agents.default import DefaultAgent
    from minisweagent.models import get_model

    run_dir.mkdir(parents=True, exist_ok=True)
    model_cfg = copy.deepcopy(config.get("model", {}))
    model_cfg["token_log_path"] = str(run_dir / "tokens.jsonl.gz")
    model = get_model(config=model_cfg)
    agent_cfg = {**config.get("agent", {}), **(agent_overrides or {})}
    agent = DefaultAgent(model, env, **agent_cfg)
    exit_status, submission, extra = None, "", {}
    try:
        info = agent.run(task)
        exit_status = info.get("exit_status")
        submission = info.get("submission") or ""
    except Exception as e:  # the agent already appended an exit message
        exit_status = type(e).__name__
        extra = {"exception_str": str(e), "traceback": traceback.format_exc()}
    finally:
        agent.save(
            run_dir / "trajectory.json",
            {"info": {"exit_status": exit_status, "submission": submission, **extra}, "run_id": run_id, "meta": meta or {}},
        )
    return {"exit_status": exit_status, "submission": submission, "n_calls": agent.n_calls, **extra}


def cleanup_env(env: Any) -> None:
    fn = getattr(env, "cleanup", None)
    if callable(fn):
        try:
            fn()
        except Exception:
            pass
