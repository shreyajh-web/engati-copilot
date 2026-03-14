from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import AsyncIterator, Callable, Iterable

from .events import Event


EventHandler = Callable[[Event], None]


@dataclass
class ConversationSession:
    """Holds conversation state + an event stream for observability."""

    session_id: str = "default"
    history: list[dict[str, str]] = field(default_factory=list)
    _handlers: list[EventHandler] = field(default_factory=list, init=False)

    def on_event(self, handler: EventHandler) -> None:
        self._handlers.append(handler)

    def emit(self, event: Event) -> None:
        for h in list(self._handlers):
            h(event)

    def add_user(self, text: str) -> None:
        self.history.append({"role": "user", "content": text})

    def add_assistant(self, text: str) -> None:
        self.history.append({"role": "assistant", "content": text})

    async def iter_history(self) -> AsyncIterator[dict[str, str]]:
        for item in self.history:
            await asyncio.sleep(0)
            yield item

    def last_messages(self, n: int = 20) -> Iterable[dict[str, str]]:
        return self.history[-n:]
