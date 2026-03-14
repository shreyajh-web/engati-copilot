from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncIterator

from ...types import AudioFrame


class AudioInput(ABC):
    @abstractmethod
    async def frames(self) -> AsyncIterator[AudioFrame]:
        raise NotImplementedError


class AudioOutput(ABC):
    @abstractmethod
    async def play(self, pcm16: bytes, sample_rate_hz: int) -> None:
        raise NotImplementedError
