from __future__ import annotations

import asyncio

from varb.core.agent import VoiceAgent
from varb.core.components.asr.dummy import DummyASR
from varb.core.components.llm.rule_based import RuleBasedLLM
from varb.core.components.tts.dummy import DummyTTS
from varb.core.components.vad.energy import EnergyVAD
from varb.core.session import ConversationSession
from varb.core.tools import ToolRegistry, ToolSpec
from varb.core.types import AudioFrame, SpeechSegment


def test_agent_smoke_message() -> None:
    tools = ToolRegistry()
    agent = VoiceAgent(
        vad=EnergyVAD(rms_threshold=999999),  # never speech in this test
        asr=DummyASR(text="hi"),
        llm=RuleBasedLLM(prefix="OK: "),
        tts=DummyTTS(sample_rate_hz=16000),
        tools=tools,
    )
    session = ConversationSession()
    seg = SpeechSegment(frames=[AudioFrame(pcm16=b"\x00\x00" * 160, sample_rate_hz=16000)] * 3)
    audio = asyncio.run(agent.handle_segment(session, seg))
    assert audio is not None
    assert any(m["role"] == "assistant" and "OK:" in m["content"] for m in session.history)


def test_agent_smoke_tool_call() -> None:
    tools = ToolRegistry()
    tools.register(
        ToolSpec(
            name="ping",
            description="Returns pong.",
            parameters={"type": "object", "properties": {}, "required": []},
            fn=lambda: "pong",
        )
    )
    agent = VoiceAgent(
        vad=EnergyVAD(rms_threshold=999999),
        asr=DummyASR(text="/tool ping {}"),
        llm=RuleBasedLLM(prefix=""),
        tts=DummyTTS(sample_rate_hz=16000),
        tools=tools,
    )
    session = ConversationSession()
    seg = SpeechSegment(frames=[AudioFrame(pcm16=b"\x00\x00" * 160, sample_rate_hz=16000)] * 3)
    audio = asyncio.run(agent.handle_segment(session, seg))
    assert audio is not None
    assert session.history[-1]["content"] == "pong"
