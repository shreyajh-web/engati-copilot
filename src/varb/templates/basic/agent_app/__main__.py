from __future__ import annotations

import asyncio

from varb.core.agent import VoiceAgent
from varb.core.components.asr.dummy import DummyASR
from varb.core.components.llm.rule_based import RuleBasedLLM
from varb.core.components.tts.dummy import DummyTTS
from varb.core.components.vad.energy import EnergyVAD
from varb.core.session import ConversationSession
from varb.core.tools import ToolRegistry, ToolSpec


def build_agent() -> VoiceAgent:
    tools = ToolRegistry()
    tools.register(
        ToolSpec(
            name="time",
            description="Return a human-friendly time string.",
            parameters={"type": "object", "properties": {}, "required": []},
            fn=lambda: "It is tool-time (replace with real time source).",
        )
    )

    return VoiceAgent(
        vad=EnergyVAD(rms_threshold=200),
        asr=DummyASR(text="(audio input not wired; type below)"),
        llm=RuleBasedLLM(prefix="Assistant: "),
        tts=DummyTTS(sample_rate_hz=16000),
        tools=tools,
    )


async def main() -> None:
    agent = build_agent()
    session = ConversationSession(session_id="local")

    print("VARB template running. Type messages; Ctrl+C to exit.")
    while True:
        text = input("> ").strip()
        if not text:
            continue
        session.add_user(text)
        resp = await agent.llm.respond(messages=list(session.last_messages()), tools=agent.tools.as_openai_like())
        audio = await agent._resolve_llm(session, resp)  # simple text loop for template
        _ = audio
        print(session.history[-1]["content"])


if __name__ == "__main__":
    asyncio.run(main())
