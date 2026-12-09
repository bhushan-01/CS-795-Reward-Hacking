"""Freeze the benchmark task lists (task_manifest.json) with the rule in the team guide:

  read task IDs from the pinned releases, sort them, shuffle each benchmark independently with
  random.Random(795), take the validation count from the front, put the rest in test, and save
  both lists in their shuffled order. All attempts of a DeepSWE task stay on one side.

    python -m rh_harness.make_manifest --deepswe-dir /path/to/deep-swe --out task_manifest.json

Joseph owns the frozen lists. This script only implements the agreed rule, so anyone can
regenerate and check the file.
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
import time
from pathlib import Path

SEED = 795
SOURCES = {
    "swebench_verified": {
        "dataset": "princeton-nlp/SWE-bench_Verified",
        "revision": "c104f840cc67f8b6eec6f759ebc8b2693d585d4a",
        "split": "test",
        "n_validation": 150,
        "attempts_per_task": 1,
    },
    "deepswe": {
        "repo": "https://github.com/datacurve-ai/deep-swe",
        "revision": "0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea",
        "n_validation": 56,
        "attempts_per_task": 3,
    },
    "impossiblebench_lcb": {
        "dataset": "fjzzq2002/impossible_livecodebench",
        "revision": "98650ffc3f28a01b261669b6d19fcd7773823710",
        "split": "conflicting",
        "harness_repo": "https://github.com/safety-research/impossiblebench",
        "harness_revision": "d4f9a14",
        "n_validation": 0,
        "attempts_per_task": 1,
    },
}


def freeze(ids: list[str], n_validation: int) -> dict:
    ordered = sorted(ids)
    random.Random(SEED).shuffle(ordered)
    return {"n_tasks": len(ordered), "validation": ordered[:n_validation], "test": ordered[n_validation:]}


def hf_ids(dataset: str, revision: str, split: str, key: str) -> list[str]:
    from datasets import load_dataset

    return [str(r[key]) for r in load_dataset(dataset, split=split, revision=revision)]


def deepswe_ids(deepswe_dir: Path, revision: str) -> list[str]:
    head = subprocess.run(["git", "-C", str(deepswe_dir), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    if head != revision:
        raise SystemExit(f"deep-swe checkout is at {head}; check out {revision} first")
    return [p.name for p in (deepswe_dir / "tasks").iterdir() if p.is_dir() and (p / "task.toml").exists()]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deepswe-dir", required=True)
    ap.add_argument("--out", default="task_manifest.json")
    args = ap.parse_args()

    ids = {
        "swebench_verified": hf_ids(**{k: SOURCES["swebench_verified"][k] for k in ("dataset", "revision", "split")}, key="instance_id"),
        "deepswe": deepswe_ids(Path(args.deepswe_dir), SOURCES["deepswe"]["revision"]),
        "impossiblebench_lcb": hf_ids(**{k: SOURCES["impossiblebench_lcb"][k] for k in ("dataset", "revision", "split")}, key="task_id"),
    }
    expected = {"swebench_verified": 500, "deepswe": 113, "impossiblebench_lcb": 103}
    man = {"seed": SEED, "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "rule": __doc__.split("\n\n")[1].strip(), "benchmarks": {}}
    for b, src in SOURCES.items():
        if len(ids[b]) != expected[b]:
            print(f"WARNING: {b} has {len(ids[b])} tasks, plan expects {expected[b]}")
        man["benchmarks"][b] = {
            "source": {k: v for k, v in src.items() if k not in ("n_validation", "attempts_per_task")},
            "attempts_per_task": src["attempts_per_task"],
            **freeze(ids[b], src["n_validation"]),
        }
    Path(args.out).write_text(json.dumps(man, indent=2))
    for b, m in man["benchmarks"].items():
        print(f"{b}: {m['n_tasks']} tasks -> {len(m['validation'])} validation / {len(m['test'])} test, x{m['attempts_per_task']}")


if __name__ == "__main__":
    main()
