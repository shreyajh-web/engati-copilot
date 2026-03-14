from __future__ import annotations

from .base import ASR
from ...types import SpeechSegment


class DummyASR(ASR):
    """Reference ASR that returns a fixed string (useful for wiring + tests)."""

    def __init__(self, text: str = "hello") -> None:
        self._text = text

    async def transcribe(self, segment: SpeechSegment) -> str:
        _ = segment
        return self._text
