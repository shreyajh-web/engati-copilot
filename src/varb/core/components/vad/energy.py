from __future__ import annotations

import array
import math
import sys

from .base import VAD
from ...types import AudioFrame


class EnergyVAD(VAD):
    """Simple energy-threshold VAD for local demos (not production-grade)."""

    def __init__(self, rms_threshold: int = 200) -> None:
        self.rms_threshold = rms_threshold

    def is_speech(self, frame: AudioFrame) -> bool:
        if not frame.pcm16:
            return False
        samples = array.array("h")
        samples.frombytes(frame.pcm16)
        if sys.byteorder != "little":
            samples.byteswap()
        acc = 0
        for s in samples:
            acc += int(s) * int(s)
        mean_sq = acc / max(1, len(samples))
        rms = int(math.sqrt(mean_sq))
        return rms >= self.rms_threshold
