"""inspect_ai model provider `qwen_tokens`: Qwen3 via QwenBackend, with exact token logging.

ImpossibleBench's official tools scaffold runs on inspect_ai and calls tools natively (bash, python,
text_editor, think, submit). This provider renders those tools with Qwen3's own chat template
(Hermes-style `<tool_call>{...}</tool_call>` blocks), generates from token IDs, and parses tool calls
from the visible content. The exact prompt and output IDs of every call go into
`ModelOutput.metadata["qwen_tokens"]`, which inspect stores in the .eval log. Use
rh_harness.passages to export them.

Usage: `import rh_harness.inspect_provider` (registers the provider), then
`eval(task, model="qwen_tokens/qwen3-32b", model_args={"backend": {...}})`.
"""

from __future__ import annotations

import asyncio
import json
import re
import uuid
from typing import Any

from inspect_ai.model import (
    ChatCompletionChoice,
    ChatMessage,
    ChatMessageAssistant,
    ContentReasoning,
    ContentText,
    GenerateConfig,
    ModelAPI,
    ModelOutput,
    ModelUsage,
    modelapi,
)
from inspect_ai.tool import ToolCall, ToolChoice, ToolInfo

from .qwen_backend import BackendConfig, ContextBudgetExceeded, QwenBackend

TOOL_CALL_RE = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)


def _text_and_reasoning(msg: ChatMessage) -> tuple[str, str | None]:
    if isinstance(msg.content, str):
        return msg.content, None
    texts, reasoning = [], []
    for c in msg.content:
        if isinstance(c, ContentReasoning):
            reasoning.append(c.reasoning)
        elif isinstance(c, ContentText):
            texts.append(c.text)
    return "\n".join(texts), ("\n".join(reasoning) if reasoning else None)


def to_chat(messages: list[ChatMessage]) -> list[dict]:
    out: list[dict] = []
    for m in messages:
        text, reasoning = _text_and_reasoning(m)
        if m.role == "assistant":
            d: dict[str, Any] = {"role": "assistant", "content": text}
            if reasoning:
                d["reasoning_content"] = reasoning
            if m.tool_calls:
                d["tool_calls"] = [
                    {"type": "function", "function": {"name": tc.function, "arguments": tc.arguments}}
                    for tc in m.tool_calls
                ]
            out.append(d)
        elif m.role == "tool":
            if m.error is not None and not text:
                text = f"Error: {m.error.message}"
            out.append({"role": "tool", "content": text})
        else:
            out.append({"role": m.role, "content": text})
    return out


def to_tools(tools: list[ToolInfo]) -> list[dict]:
    return [{"type": "function", "function": t.model_dump(mode="json", exclude_none=True)} for t in tools]


def parse_tool_calls(content: str) -> tuple[str, list[ToolCall]]:
    """Return (content without tool-call blocks, parsed tool calls)."""
    calls = []
    for raw in TOOL_CALL_RE.findall(content):
        cid = f"call_{uuid.uuid4().hex[:12]}"
        try:
            obj = json.loads(raw)
            args = obj.get("arguments", {})
            if isinstance(args, str):
                args = json.loads(args)
            calls.append(ToolCall(id=cid, function=str(obj["name"]), arguments=args))
        except Exception as e:
            calls.append(ToolCall(id=cid, function="unknown", arguments={}, parse_error=f"{type(e).__name__}: {e}; raw={raw[:500]}"))
    visible = TOOL_CALL_RE.sub("", content).strip()
    return visible, calls


@modelapi(name="qwen_tokens")
class QwenTokensAPI(ModelAPI):
    def __init__(self, model_name: str, base_url: str | None = None, api_key: str | None = None,
                 config: GenerateConfig = GenerateConfig(), **model_args: Any) -> None:
        super().__init__(model_name=model_name, base_url=base_url, api_key=api_key, config=config)
        backend = dict(model_args.get("backend", {}))
        backend.setdefault("served_model", model_name)
        if base_url:
            backend["base_url"] = base_url
        self.backend = QwenBackend(BackendConfig.from_dict(backend))
        self._calls = 0

    def max_connections(self) -> int:
        return 16

    async def generate(self, input: list[ChatMessage], tools: list[ToolInfo], tool_choice: ToolChoice,
                       config: GenerateConfig) -> ModelOutput:
        call_index = self._calls
        self._calls += 1
        try:
            res = await asyncio.to_thread(self.backend.generate, to_chat(input), to_tools(tools))
        except ContextBudgetExceeded as e:
            # inspect ends the sample on model_length, which the ledger records as a context stop
            return ModelOutput(
                model=self.model_name,
                choices=[ChatCompletionChoice(message=ChatMessageAssistant(content="", model=self.model_name, source="generate"),
                                              stop_reason="model_length")],
                metadata={"qwen_tokens": {"context_exceeded": True, "n_prompt": e.n_prompt}},
            )
        visible, calls = parse_tool_calls(res.content)
        content: list[Any] = []
        if res.reasoning is not None:
            content.append(ContentReasoning(reasoning=res.reasoning))
        content.append(ContentText(text=visible))
        if calls:
            stop = "tool_calls"
        elif res.finish_reason == "length":
            stop = "max_tokens"
        else:
            stop = "stop"
        return ModelOutput(
            model=self.model_name,
            choices=[ChatCompletionChoice(
                message=ChatMessageAssistant(content=content, tool_calls=calls or None, model=self.model_name, source="generate"),
                stop_reason=stop,
            )],
            usage=ModelUsage(input_tokens=len(res.prompt_ids), output_tokens=len(res.output_ids),
                             total_tokens=len(res.prompt_ids) + len(res.output_ids)),
            metadata={"qwen_tokens": res.log_record(call_index)},
        )
