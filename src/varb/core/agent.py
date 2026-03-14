from __future__ import annotations

import asyncio
from dataclasses import dataclass

from .components.asr.base import ASR
from .components.llm.base import LLM, LLMResponse
from .components.tts.base import TTS
from .components.vad.base import VAD
from .events import Event
from .session import ConversationSession
from .tools import ToolRegistry
from .types import AudioFrame, SpeechSegment


@dataclass
class VoiceAgent:
    """
    Minimal, reusable voice-agent orchestrator.

    Intended as a stable seam: swap ASR/LLM/TTS/VAD implementations without rewriting flow.
    """

    vad: VAD
    asr: ASR
    llm: LLM
    tts: TTS
    tools: ToolRegistry

    async def handle_segment(self, session: ConversationSession, segment: SpeechSegment) -> bytes | None:
        try:
            text = await self.asr.transcribe(segment)
            session.emit(Event(type="asr.text", payload={"text": text}))
            if not text.strip():
                return None

            session.add_user(text)
            llm_resp = await self.llm.respond(
                messages=list(session.last_messages()),
                tools=self.tools.as_openai_like(),
            )
            session.emit(
                Event(
                    type="llm.response",
                    payload={"kind": llm_resp.kind, "content": llm_resp.content, "tool": llm_resp.tool_call},
                )
            )
            return await self._resolve_llm(session, llm_resp)
        except Exception as e:  # noqa: BLE001
            session.emit(Event(type="error", payload={"error": str(e)}))
            raise

    async def _resolve_llm(self, session: ConversationSession, llm_resp: LLMResponse) -> bytes | None:
        if llm_resp.kind == "tool_call" and llm_resp.tool_call is not None:
            tc = llm_resp.tool_call
            session.emit(Event(type="tool.call", payload={"name": tc.name, "arguments": tc.arguments}))
            result = self.tools.call(tc.name, tc.arguments)
            session.emit(Event(type="tool.result", payload={"name": tc.name, "result": result}))
            session.add_assistant(result)
            audio = await self.tts.synthesize(result)
            session.emit(Event(type="tts.audio", payload={"bytes": len(audio)}))
            return audio

        text = (llm_resp.content or "").strip()
        if not text:
            return None
        session.add_assistant(text)
        audio = await self.tts.synthesize(text)
        session.emit(Event(type="tts.audio", payload={"bytes": len(audio)}))
        return audio

    async def segment_stream(
        self,
        session: ConversationSession,
        frames,
        *,
        max_silence_frames: int = 8,
        min_speech_frames: int = 3,
    ):
        """
        Turn an input frame stream into speech segments using VAD.

        This is intentionally simple; production agents typically add hangover, barge-in,
        endpointing, and noise robust logic.
        """
        in_speech = False
        speech_frames: list[AudioFrame] = []
        silence_run = 0

        async for frame in frames:
            session.emit(Event(type="audio.frame", payload={"bytes": len(frame.pcm16)}))
            if self.vad.is_speech(frame):
                silence_run = 0
                if not in_speech:
                    in_speech = True
                    session.emit(Event(type="vad.start"))
                speech_frames.append(frame)
                continue

            if in_speech:
                silence_run += 1
                speech_frames.append(frame)
                if silence_run >= max_silence_frames:
                    in_speech = False
                    session.emit(Event(type="vad.end"))
                    segment = SpeechSegment(frames=speech_frames)
                    speech_frames = []
                    silence_run = 0
                    if len(segment.frames) >= min_speech_frames:
                        yield segment
            else:
                await asyncio.sleep(0)

        if in_speech and speech_frames:
            session.emit(Event(type="vad.end"))
            segment = SpeechSegment(frames=speech_frames)
            if len(segment.frames) >= min_speech_frames:
                yield segment
