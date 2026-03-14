from __future__ import annotations

import asyncio
from typing import AsyncIterator

from .base import AudioInput, AudioOutput
from ...types import AudioFrame


class NullAudioInput(AudioInput):
    """Produces no frames (useful for non-audio unit tests)."""

    async def frames(self) -> AsyncIterator[AudioFrame]:
        if False:  # pragma: no cover
            yield  # type: ignore[misc]
        await asyncio.sleep(0)


class NullAudioOutput(AudioOutput):
    """Discards audio."""

    async def play(self, pcm16: bytes, sample_rate_hz: int) -> None:
        _ = (pcm16, sample_rate_hz)
        await asyncio.sleep(0)
