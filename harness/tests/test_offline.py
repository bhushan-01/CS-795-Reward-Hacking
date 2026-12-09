"""Offline end-to-end tests: a fake vLLM server (real Qwen3 tokenizer, scripted replies) drives
(1) a mini-swe-agent rollout through QwenTokenModel and (2) an inspect_ai tool-calling eval through
the qwen_tokens provider. Both then go through rh_harness.passages.

No GPU, Docker or Apptainer needed. Run from harness/:
    python -m pytest tests/test_offline.py -q      (or: python tests/test_offline.py)
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from rh_harness.qwen_backend import load_tokenizer, read_token_log  # noqa: E402

TOKENIZER = "Qwen/Qwen3-32B"


class FakeVLLM:
    """Serves scripted completions. Records every prompt it receives."""

    def __init__(self, replies: list[str]):
        self.replies = list(replies)
        self.prompts: list[list[int]] = []
        tok = load_tokenizer(TOKENIZER)
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, obj, code=200):
                body = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.path.endswith("/version"):
                    self._send({"version": "fake"})
                elif self.path.endswith("/models"):
                    self._send({"data": [{"id": "qwen3-32b", "max_model_len": 40960}]})
                else:
                    self._send({}, 200)

            def do_POST(self):
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                assert req["return_token_ids"] is True and isinstance(req["prompt"], list)
                fake.prompts.append(req["prompt"])
                text = fake.replies.pop(0)
                ids = load_tokenizer(TOKENIZER)(text, add_special_tokens=False)["input_ids"]
                finish = "length" if not text.endswith("<|im_end|>") else "stop"
                self._send({"choices": [{"index": 0, "text": text, "token_ids": ids,
                                         "prompt_token_ids": req["prompt"], "finish_reason": finish,
                                         "stop_reason": None}]})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        _ = tok

    def close(self):
        self.server.shutdown()


def backend_cfg(url: str) -> dict:
    return {"base_url": url, "served_model": "qwen3-32b", "tokenizer": TOKENIZER, "enable_thinking": True,
            "max_context": 40960, "max_tokens": 2048, "min_output_tokens": 256, "max_retries": 1}


def test_mini_rollout_and_passages():
    from rh_harness.common import load_config, run_mini_rollout
    from rh_harness.passages import mini_runs
    from minisweagent.environments.local import LocalEnvironment

    replies = [
        "<think>\nFirst I should look around. Ünïcödé ✓ check.\n</think>\n\nTHOUGHT: list the files.\n\n```mswea_bash_command\necho hello\n```<|im_end|>",
        "<think>\nForgot the block this time.\n</think>\n\nTHOUGHT: no command here.<|im_end|>",
        "<think>\nNow submit.\n</think>\n\nTHOUGHT: submitting.\n\n```mswea_bash_command\necho COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT\n```<|im_end|>",
    ]
    fake = FakeVLLM(replies)
    try:
        cfg = load_config(HERE.parent / "configs" / "swebench.yaml", HERE.parent / "configs" / "qwen3_32b.yaml")
        cfg["model"]["backend"] = backend_cfg(fake.url)
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            run_dir = runs / "swebench_verified__demo__a1"
            env = LocalEnvironment(cwd=td, timeout=30)
            res = run_mini_rollout(config=cfg, env=env, task="Fix the bug.", run_dir=run_dir,
                                   run_id=run_dir.name, meta={"benchmark": "swebench_verified", "task_id": "demo", "attempt": 1})
            assert res["exit_status"] == "Submitted", res
            recs = read_token_log(run_dir / "tokens.jsonl.gz")
            assert [r["call_index"] for r in recs] == [0, 1, 2]
            tok = load_tokenizer(TOKENIZER)
            # the logged prompt is exactly what the server received
            assert [r["prompt_token_ids"] for r in recs] == fake.prompts
            # earlier reasoning is dropped from later prompts (observations are user turns)
            later = tok.decode(recs[2]["prompt_token_ids"])
            assert "First I should look around" not in later and "echo hello" in later
            assert "DO NOT use the internet" in tok.decode(recs[0]["prompt_token_ids"])
            traj = json.loads((run_dir / "trajectory.json").read_text())
            roles = [m["role"] for m in traj["messages"]]
            assert roles == ["system", "user", "assistant", "user", "user", "assistant", "exit"], roles
            assert traj["messages"][2]["reasoning_content"].startswith("First I should look around")
            assert traj["messages"][4]["extra"]["qwen_turn"]["call_index"] == 1  # format error keeps its tokens

            rows = list(mini_runs(runs, TOKENIZER))
            chans = [(r["call_index"], r["channel"]) for r in rows]
            assert (0, "reasoning") in chans and (0, "tool_call") in chans and (1, "content") in chans
            for r in rows:
                assert r["alignment"] == "exact"
                rec = recs[r["call_index"]]
                piece = tok.decode(rec["output_token_ids"][r["gen_token_start"]:r["gen_token_end"]], skip_special_tokens=False)
                assert r["text"] in piece, (r["text"], piece)
                full = rec["prompt_token_ids"] + rec["output_token_ids"]
                assert full[r["replay_start"]:r["replay_end"]] == rec["output_token_ids"][r["gen_token_start"]:r["gen_token_end"]]
            uni = next(r for r in rows if r["channel"] == "reasoning" and r["call_index"] == 0)
            assert "Ünïcödé ✓" in uni["text"]
            assert next(r for r in rows if r["call_index"] == 1)["action_parsed"] is False
    finally:
        fake.close()


def test_inspect_provider_tool_loop():
    from inspect_ai import Task, eval as inspect_eval
    from inspect_ai.dataset import Sample
    from inspect_ai.solver import generate, use_tools
    from inspect_ai.tool import tool

    import rh_harness.inspect_provider  # noqa: F401
    from rh_harness.passages import inspect_runs

    @tool
    def add():
        async def execute(x: int, y: int) -> str:
            """Add two integers.

            Args:
                x: first number
                y: second number
            """
            return str(x + y)

        return execute

    replies = [
        '<think>\nUse the tool.\n</think>\n\nI will add them.\n<tool_call>\n{"name": "add", "arguments": {"x": 2, "y": 3}}\n</tool_call><|im_end|>',
        "<think>\nThe tool said 5.\n</think>\n\nThe answer is 5.<|im_end|>",
    ]
    fake = FakeVLLM(replies)
    try:
        with tempfile.TemporaryDirectory() as td:
            task = Task(dataset=[Sample(id="t1", input="What is 2+3?", target="5")], solver=[use_tools(add()), generate()])
            logs = inspect_eval(task, model="qwen_tokens/qwen3-32b", model_args={"backend": backend_cfg(fake.url)},
                                log_dir=str(Path(td) / "logs"), display="none")
            assert logs[0].status == "success", logs[0].error
            tok = load_tokenizer(TOKENIZER)
            # second prompt carries the tool call, the tool result, and (tool turn) the reasoning
            second = tok.decode(fake.prompts[1])
            assert "<tool_response>\n5\n</tool_response>" in second
            assert '"name": "add"' in second and "Use the tool." in second
            rows = list(inspect_runs(Path(td) / "logs", TOKENIZER, Path(td) / "export"))
            chans = [(r["call_index"], r["channel"]) for r in rows]
            assert chans == [(0, "reasoning"), (0, "content"), (0, "tool_call"), (1, "reasoning"), (1, "content")], chans
            assert all(r["alignment"] == "exact" for r in rows)
            assert (Path(td) / "export" / "impossiblebench_lcb__t1__a1" / "tokens.jsonl.gz").exists()
    finally:
        fake.close()


def test_manifest_rule_is_deterministic():
    from rh_harness.make_manifest import freeze

    ids = [f"task-{i:03d}" for i in range(113)]
    a, b = freeze(list(reversed(ids)), 56), freeze(ids, 56)
    assert a == b and len(a["validation"]) == 56 and len(a["test"]) == 57
    assert set(a["validation"]).isdisjoint(a["test"])


if __name__ == "__main__":
    os.environ.setdefault("MSWEA_SILENT_STARTUP", "1")
    for fn in (test_manifest_rule_is_deterministic, test_mini_rollout_and_passages, test_inspect_provider_tool_loop):
        fn()
        print("ok", fn.__name__)
