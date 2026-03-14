from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ToolResult:
    name: str
    content: str


@dataclass(frozen=True)
class LLMResponse:
    kind: Literal["message", "tool_call"]
    content: str | None = None
    tool_call: ToolCall | None = None


class LLM(ABC):
    @abstractmethod
    async def respond(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        raise NotImplementedError
