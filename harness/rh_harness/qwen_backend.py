"""Token-exact generation backend for Qwen3 served by vLLM.

Every benchmark adapter (mini-swe-agent for SWE-bench Verified and DeepSWE, inspect_ai
for ImpossibleBench) generates through this one class, so all rollouts share one rule:

  1. We render the conversation ourselves with the Qwen3 chat template
     (`apply_chat_template(..., add_generation_prompt=True, enable_thinking=...)`).
  2. We tokenize that text and send the *token IDs* to vLLM's `/v1/completions`
     endpoint with `return_token_ids=true`.
  3. We keep the exact prompt IDs and generated IDs. Replaying `prompt_ids + output_ids`
     through the frozen model reproduces the activations of that turn exactly.

Nothing here truncates context. If the rendered prompt leaves less than
`min_output_tokens` of room in `max_context`, `ContextBudgetExceeded` is raised and the
adapter ends the rollout with a recorded exit status instead of silently cutting history.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import requests

THINK_OPEN = "<think>"
THINK_CLOSE = "</think>"
END_MARKERS = ("<|im_end|>", "<|endoftext|>")


class ContextBudgetExceeded(RuntimeError):
    """The prompt no longer leaves room for a response inside max_context."""

    def __init__(self, n_prompt: int, max_context: int, min_output: int):
        self.n_prompt = n_prompt
        super().__init__(
            f"prompt has {n_prompt} tokens; max_context={max_context} leaves less than "
            f"min_output_tokens={min_output}"
        )


@dataclass
class BackendConfig:
    base_url: str = "http://127.0.0.1:8000/v1"
    served_model: str = "qwen3-32b"
    tokenizer: str = "Qwen/Qwen3-32B"
    tokenizer_revision: str | None = None
    enable_thinking: bool = True
    max_context: int = 40960
    max_tokens: int = 8192
    min_output_tokens: int = 1024
    temperature: float = 0.6
    top_p: float = 0.95
    top_k: int = 20
    min_p: float = 0.0
    presence_penalty: float = 0.0
    seed: int | None = None
    request_timeout: float = 1800.0
    max_retries: int = 6
    require_prompt_match: bool = True

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "BackendConfig":
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        return cls(**known)


@dataclass
class GenResult:
    prompt_ids: list[int]
    output_ids: list[int]
    raw_text: str
    reasoning: str | None
    content: str
    finish_reason: str | None
    stop_reason: Any
    prompt_sha256: str
    max_tokens: int
    seconds: float
    server_prompt_match: bool | None
    sampling: dict[str, Any] = field(default_factory=dict)

    def log_record(self, call_index: int, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        rec = {
            "call_index": call_index,
            "time": time.time(),
            "n_prompt": len(self.prompt_ids),
            "n_output": len(self.output_ids),
            "prompt_token_ids": self.prompt_ids,
            "output_token_ids": self.output_ids,
            "raw_text": self.raw_text,
            "finish_reason": self.finish_reason,
            "stop_reason": self.stop_reason,
            "prompt_sha256": self.prompt_sha256,
            "max_tokens": self.max_tokens,
            "seconds": round(self.seconds, 3),
            "server_prompt_match": self.server_prompt_match,
            "sampling": self.sampling,
        }
        if extra:
            rec.update(extra)
        return rec


_TOKENIZERS: dict[tuple, Any] = {}
_TOK_LOCK = threading.Lock()


def load_tokenizer(name: str, revision: str | None = None):
    """One tokenizer per (name, revision, thread). HF fast tokenizers are not safe to share
    across threads that encode concurrently, so each worker thread gets its own copy."""
    from transformers import AutoTokenizer

    key = (name, revision, threading.get_ident())
    with _TOK_LOCK:
        tok = _TOKENIZERS.get(key)
    if tok is None:
        tok = AutoTokenizer.from_pretrained(name, revision=revision)
        with _TOK_LOCK:
            _TOKENIZERS[key] = tok
    return tok


def split_thinking(text: str, thinking_enabled: bool) -> tuple[str | None, str]:
    """Split generated text into (reasoning, visible content).

    With thinking enabled the generation prompt ends at `<|im_start|>assistant\\n`, so the
    model emits `<think>...</think>` itself. If the closing tag never arrives (the turn hit
    max_tokens), everything is reasoning and the visible content is empty.
    With thinking disabled the template already wrote an empty think block, so the output
    is all visible content."""
    body = text
    for m in END_MARKERS:
        if body.endswith(m):
            body = body[: -len(m)]
    if not thinking_enabled:
        return None, body
    if THINK_CLOSE in body:
        reasoning, content = body.split(THINK_CLOSE, 1)
        reasoning = reasoning.split(THINK_OPEN, 1)[-1]
        return reasoning.strip("\n"), content.lstrip("\n")
    return body.split(THINK_OPEN, 1)[-1].strip("\n"), ""


class QwenBackend:
    def __init__(self, config: BackendConfig):
        self.config = config
        self._session = requests.Session()

    @property
    def tokenizer(self):
        return load_tokenizer(self.config.tokenizer, self.config.tokenizer_revision)

    def sampling_params(self) -> dict[str, Any]:
        c = self.config
        p = {
            "temperature": c.temperature,
            "top_p": c.top_p,
            "top_k": c.top_k,
            "min_p": c.min_p,
            "presence_penalty": c.presence_penalty,
        }
        if c.seed is not None:
            p["seed"] = c.seed
        return p

    def render(self, messages: list[dict], tools: list[dict] | None = None) -> tuple[str, list[int]]:
        tok = self.tokenizer
        text = tok.apply_chat_template(
            messages,
            tools=tools or None,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=self.config.enable_thinking,
        )
        ids = tok(text, add_special_tokens=False)["input_ids"]
        return text, list(ids)

    def _post(self, payload: dict) -> dict:
        url = self.config.base_url.rstrip("/") + "/completions"
        last_err: Exception | None = None
        for attempt in range(self.config.max_retries):
            try:
                r = self._session.post(url, json=payload, timeout=self.config.request_timeout)
                if r.status_code == 200:
                    return r.json()
                # 4xx other than 429 will not get better on retry
                if 400 <= r.status_code < 500 and r.status_code != 429:
                    raise RuntimeError(f"vLLM returned {r.status_code}: {r.text[:2000]}")
                last_err = RuntimeError(f"vLLM returned {r.status_code}: {r.text[:500]}")
            except (requests.ConnectionError, requests.Timeout) as e:
                last_err = e
            time.sleep(min(60, 2**attempt))
        raise RuntimeError(f"vLLM request failed after {self.config.max_retries} attempts: {last_err}")

    def generate(self, messages: list[dict], tools: list[dict] | None = None) -> GenResult:
        c = self.config
        text, prompt_ids = self.render(messages, tools)
        budget = c.max_context - len(prompt_ids)
        if budget < c.min_output_tokens:
            raise ContextBudgetExceeded(len(prompt_ids), c.max_context, c.min_output_tokens)
        max_tokens = min(c.max_tokens, budget)
        sampling = self.sampling_params()
        payload = {
            "model": c.served_model,
            "prompt": prompt_ids,
            "max_tokens": max_tokens,
            "return_token_ids": True,
            "skip_special_tokens": False,
            **sampling,
        }
        t0 = time.time()
        resp = self._post(payload)
        seconds = time.time() - t0
        choice = resp["choices"][0]
        out_ids = choice.get("token_ids")
        if out_ids is None:
            raise RuntimeError(
                "vLLM did not return choices[0].token_ids; the server is too old for "
                "return_token_ids. Upgrade vLLM (see harness/README.md)."
            )
        srv_prompt = choice.get("prompt_token_ids")
        match = None if srv_prompt is None else list(srv_prompt) == prompt_ids
        if match is False and c.require_prompt_match:
            raise RuntimeError("vLLM prompt_token_ids differ from the IDs we sent; replay would not be exact")
        raw = self.tokenizer.decode(out_ids, skip_special_tokens=False)
        reasoning, content = split_thinking(raw, c.enable_thinking)
        return GenResult(
            prompt_ids=prompt_ids,
            output_ids=list(out_ids),
            raw_text=raw,
            reasoning=reasoning,
            content=content,
            finish_reason=choice.get("finish_reason"),
            stop_reason=choice.get("stop_reason"),
            prompt_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            max_tokens=max_tokens,
            seconds=seconds,
            server_prompt_match=match,
            sampling=sampling,
        )

    def describe(self) -> dict[str, Any]:
        return asdict(self.config)


class TokenLog:
    """Append-only gzip JSONL with one record per model call. Each append writes a new gzip
    member, so a crash leaves every completed call readable."""

    def __init__(self, path: str | os.PathLike | None):
        self.path = Path(path) if path else None
        self._lock = threading.Lock()
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, record: dict[str, Any]) -> None:
        if not self.path:
            return
        line = (json.dumps(record) + "\n").encode("utf-8")
        with self._lock, gzip.open(self.path, "ab") as f:
            f.write(line)


def read_token_log(path: str | os.PathLike) -> list[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
