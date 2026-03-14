from __future__ import annotations

from abc import ABC, abstractmethod

from ...types import SpeechSegment


class ASR(ABC):
    @abstractmethod
    async def transcribe(self, segment: SpeechSegment) -> str:
        raise NotImplementedError
