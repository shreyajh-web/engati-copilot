from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AudioFrame:
    """A chunk of mono PCM audio."""

    pcm16: bytes
    sample_rate_hz: int


@dataclass(frozen=True)
class SpeechSegment:
    frames: list[AudioFrame]

    @property
    def pcm16(self) -> bytes:
        return b"".join(f.pcm16 for f in self.frames)

    @property
    def sample_rate_hz(self) -> int:
        if not self.frames:
            return 16000
        return self.frames[0].sample_rate_hz
