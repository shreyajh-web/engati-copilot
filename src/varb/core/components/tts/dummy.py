from __future__ import annotations

from .base import TTS


class DummyTTS(TTS):
    """Reference TTS that returns silence, sized to text length."""

    def __init__(self, sample_rate_hz: int = 16000) -> None:
        self.sample_rate_hz = sample_rate_hz

    async def synthesize(self, text: str) -> bytes:
        # 50ms per character as a deterministic placeholder, 16-bit mono.
        ms = max(50, min(5000, len(text) * 50))
        samples = int(self.sample_rate_hz * (ms / 1000.0))
        return b"\x00\x00" * samples
