from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .base import LLM, LLMResponse, ToolCall


@dataclass
class RuleBasedLLM(LLM):
    """
    A deterministic LLM for scaffolding:
    - If the latest user message starts with "/tool <name> {json?}", emits a tool call.
    - Otherwise, echoes the user with a short assistant response.
    """

    prefix: str = "You said: "

    async def respond(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        _ = tools
        last = next((m for m in reversed(messages) if m.get("role") == "user"), None)
        text = (last or {}).get("content", "")
        if text.startswith("/tool "):
            rest = text[len("/tool ") :].strip()
            name, _, args = rest.partition(" ")
            parsed_args: dict[str, Any] = {}
            if args.strip().startswith("{") and args.strip().endswith("}"):
                import json

                parsed_args = json.loads(args)
            return LLMResponse(kind="tool_call", tool_call=ToolCall(name=name, arguments=parsed_args))
        return LLMResponse(kind="message", content=f"{self.prefix}{text}".strip())
