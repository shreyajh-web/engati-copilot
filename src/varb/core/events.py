from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal


@dataclass(frozen=True)
class Event:
    type: str
    ts: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    payload: dict[str, Any] = field(default_factory=dict)


EventType = Literal[
    "audio.frame",
    "vad.start",
    "vad.end",
    "asr.text",
    "llm.response",
    "tool.call",
    "tool.result",
    "tts.audio",
    "error",
]
