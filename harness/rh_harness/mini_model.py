"""mini-swe-agent model class that generates through QwenBackend and logs exact tokens.

Select it in a mini-swe-agent config with
    model:
      model_class: rh_harness.mini_model.QwenTokenModel

Action format is text-based (one ```mswea_bash_command``` block per turn, as in mini-swe-agent's
`swebench_backticks.yaml`). The action is parsed only from the visible content, never from the
reasoning. Observations go back as `user` messages, so Qwen3's chat template drops the reasoning of
earlier turns from later prompts, as Qwen recommends for multi-turn use. The exact prompt for every
turn is still logged, so replay never depends on re-rendering.
"""

from __future__ import annotations

import time
from typing import Any

from pydantic import BaseModel

from minisweagent.exceptions import FormatError, LimitsExceeded
from minisweagent.models import GLOBAL_MODEL_STATS
from minisweagent.models.utils.actions_text import format_observation_messages, parse_regex_actions
from minisweagent.models.utils.openai_multimodal import expand_multimodal_content

from .qwen_backend import BackendConfig, ContextBudgetExceeded, QwenBackend, TokenLog


class QwenTokenModelConfig(BaseModel):
    model_name: str = "qwen3-32b"
    backend: dict[str, Any] = {}
    """Fields of rh_harness.qwen_backend.BackendConfig (base_url, tokenizer, enable_thinking, ...)."""
    token_log_path: str | None = None
    """gzip JSONL file receiving one record per model call. The runners set this per rollout."""
    action_regex: str = r"```mswea_bash_command\s*\n(.*?)\n```"
    format_error_template: str = "Please always provide EXACTLY ONE action in triple backticks, found {{actions|length}} actions."
    observation_template: str = (
        "{% if output.exception_info %}<exception>{{output.exception_info}}</exception>\n{% endif %}"
        "<returncode>{{output.returncode}}</returncode>\n<output>\n{{output.output}}</output>"
    )
    multimodal_regex: str = ""
    cost_tracking: str = "ignore_errors"


def _to_chat(messages: list[dict]) -> list[dict]:
    """mini-swe-agent messages -> Qwen chat-template messages."""
    out = []
    for m in messages:
        role = m.get("role")
        if role not in ("system", "user", "assistant"):
            continue
        msg = {"role": role, "content": m.get("content") or ""}
        if role == "assistant" and m.get("reasoning_content"):
            msg["reasoning_content"] = m["reasoning_content"]
        out.append(msg)
    return out


class QwenTokenModel:
    def __init__(self, **kwargs):
        self.config = QwenTokenModelConfig(**kwargs)
        self.backend = QwenBackend(BackendConfig.from_dict(self.config.backend))
        self.token_log = TokenLog(self.config.token_log_path)
        self.n_calls = 0

    def query(self, messages: list[dict], **kwargs) -> dict:
        call_index = self.n_calls
        self.n_calls += 1
        try:
            res = self.backend.generate(_to_chat(messages))
        except ContextBudgetExceeded as e:
            raise LimitsExceeded(
                {
                    "role": "exit",
                    "content": "ContextLimitExceeded",
                    "extra": {
                        "exit_status": "ContextLimitExceeded",
                        "submission": "",
                        "n_prompt_tokens": e.n_prompt,
                    },
                }
            )
        GLOBAL_MODEL_STATS.add(0.0)
        self.token_log.append(res.log_record(call_index))
        turn = {
            "call_index": call_index,
            "n_prompt": len(res.prompt_ids),
            "n_output": len(res.output_ids),
            "finish_reason": res.finish_reason,
            "token_log": self.config.token_log_path,
        }
        try:
            actions = parse_regex_actions(
                res.content,
                action_regex=self.config.action_regex,
                format_error_template=self.config.format_error_template,
                template_kwargs={"finish_reason": res.finish_reason},
            )
        except FormatError as e:
            e.messages[0]["extra"].update(
                {"cost": 0.0, "qwen_turn": turn, "raw_text": res.raw_text, "reasoning": res.reasoning}
            )
            raise
        message: dict[str, Any] = {"role": "assistant", "content": res.content}
        if res.reasoning is not None:
            message["reasoning_content"] = res.reasoning
        message["extra"] = {
            "actions": actions,
            "cost": 0.0,
            "timestamp": time.time(),
            "qwen_turn": turn,
            "raw_text": res.raw_text,
        }
        return message

    def format_message(self, **kwargs) -> dict:
        return expand_multimodal_content(kwargs, pattern=self.config.multimodal_regex)

    def format_observation_messages(self, message: dict, outputs: list[dict], template_vars: dict | None = None) -> list[dict]:
        return format_observation_messages(
            outputs,
            observation_template=self.config.observation_template,
            template_vars=template_vars,
            multimodal_regex=self.config.multimodal_regex,
        )

    def get_template_vars(self, **kwargs) -> dict[str, Any]:
        return self.config.model_dump()

    def serialize(self) -> dict:
        return {
            "info": {
                "config": {
                    "model": self.config.model_dump(mode="json"),
                    "model_type": f"{self.__class__.__module__}.{self.__class__.__name__}",
                    "backend": self.backend.describe(),
                }
            }
        }
