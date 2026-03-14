from __future__ import annotations

from abc import ABC, abstractmethod


class TTS(ABC):
    @abstractmethod
    async def synthesize(self, text: str) -> bytes:
        """Return mono PCM16 audio bytes (implementation-defined sample rate)."""
        raise NotImplementedError
