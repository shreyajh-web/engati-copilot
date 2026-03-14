from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .base import LLM, LLMResponse, ToolCall


@dataclass
class OpenAICompatibleChatLLM(LLM):
    """
    Calls an OpenAI-compatible Chat Completions API.

    This is a pragmatic adapter for providers exposing `/v1/chat/completions`
    with `messages` and optional `tools`.
    """

    model: str
    api_key: str
    base_url: str = "https://api.openai.com"
    timeout_s: float = 60.0

    async def respond(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        try:
            import httpx
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(
                "Missing optional dependency for OpenAI-compatible LLM. "
                'Install with: pip install "voice-agent-rapid-builder[openai]"'
            ) from e

        url = self.base_url.rstrip("/") + "/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload: dict[str, Any] = {"model": self.model, "messages": messages}
        if tools:
            payload["tools"] = tools

        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        msg = ((data.get("choices") or [{}])[0].get("message")) or {}
        tool_calls = msg.get("tool_calls") or []
        if tool_calls:
            tc0 = tool_calls[0] or {}
            fn = tc0.get("function") or {}
            name = fn.get("name") or ""
            args = fn.get("arguments") or "{}"
            if isinstance(args, str):
                import json

                try:
                    parsed = json.loads(args)
                except json.JSONDecodeError:
                    parsed = {"_raw": args}
            elif isinstance(args, dict):
                parsed = args
            else:
                parsed = {"_raw": args}
            return LLMResponse(kind="tool_call", tool_call=ToolCall(name=name, arguments=parsed))

        return LLMResponse(kind="message", content=(msg.get("content") or ""))
