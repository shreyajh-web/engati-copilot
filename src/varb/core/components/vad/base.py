from __future__ import annotations

from abc import ABC, abstractmethod

from ...types import AudioFrame


class VAD(ABC):
    @abstractmethod
    def is_speech(self, frame: AudioFrame) -> bool:
        raise NotImplementedError
