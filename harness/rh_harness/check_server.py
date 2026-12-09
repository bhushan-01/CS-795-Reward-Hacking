"""Preflight check: does the running vLLM server give us exact, replayable tokens?

Run it after the server is up and before any rollout. Exits non-zero if anything is off.

    python -m rh_harness.check_server --config configs/qwen3_32b.yaml
"""

from __future__ import annotations

import argparse
import json
import sys

import requests

from .common import load_config
from .qwen_backend import BackendConfig, QwenBackend


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", nargs="+", required=True)
    args = ap.parse_args()
    cfg = BackendConfig.from_dict(load_config(*args.config)["model"]["backend"])
    root = cfg.base_url.rstrip("/").removesuffix("/v1")
    report: dict = {}
    try:
        report["vllm_version"] = requests.get(root + "/version", timeout=30).json()
        models = requests.get(cfg.base_url.rstrip("/") + "/models", timeout=30).json()
        report["served"] = [(m["id"], m.get("max_model_len")) for m in models.get("data", [])]
    except Exception as e:
        sys.exit(f"server not reachable at {cfg.base_url}: {e}")

    be = QwenBackend(cfg)
    msgs = [{"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Reply with one short sentence, then a bash block:\n```mswea_bash_command\necho ok\n```"}]
    res = be.generate(msgs)
    problems = []
    if res.server_prompt_match is not True:
        problems.append(f"server_prompt_match={res.server_prompt_match} (server did not echo identical prompt_token_ids)")
    if not res.output_ids:
        problems.append("no output token ids")
    if be.tokenizer.decode(res.output_ids, skip_special_tokens=False) != res.raw_text:
        problems.append("decode(output_ids) != raw_text")
    served = dict(report.get("served", []))
    if cfg.served_model not in served:
        problems.append(f"served model name {cfg.served_model!r} not in {list(served)}")
    elif served[cfg.served_model] and served[cfg.served_model] < cfg.max_context:
        problems.append(f"server max_model_len {served[cfg.served_model]} < harness max_context {cfg.max_context}")
    report.update(n_prompt=len(res.prompt_ids), n_output=len(res.output_ids), finish_reason=res.finish_reason,
                  thinking=cfg.enable_thinking, reasoning_chars=len(res.reasoning or ""), content=res.content[:300],
                  problems=problems)
    print(json.dumps(report, indent=2))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
