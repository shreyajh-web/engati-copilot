# Voice Agent Rapid Builder (VARB)

Build a voice agent in hours, not days, by composing pre-built components (VAD/ASR/LLM/tools/TTS), using project templates, and relying on sane automation defaults.

## What you get

- **Reusable interfaces**: swap providers without rewriting orchestration.
- **Pre-built components**: dummy/reference implementations to get working fast.
- **Templates**: generate a runnable agent project with config + structure.
- **Automation workflows**: formatting/lint/test + GitHub Actions CI.

## Install (local dev)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Create a new agent project

```bash
varb init my_agent
cd my_agent
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python3 -m agent_app
```

## Compose your own agent (code)

```python
from varb.core.agent import VoiceAgent
from varb.core.components.asr.dummy import DummyASR
from varb.core.components.llm.rule_based import RuleBasedLLM
from varb.core.components.tts.dummy import DummyTTS
from varb.core.components.vad.energy import EnergyVAD
from varb.core.tools import ToolRegistry, ToolSpec

tools = ToolRegistry()
tools.register(ToolSpec(
  name="ping",
  description="Returns pong.",
  parameters={"type": "object", "properties": {}, "required": []},
  fn=lambda: "pong",
))

agent = VoiceAgent(
  vad=EnergyVAD(),
  asr=DummyASR(text="/tool ping {}"),
  llm=RuleBasedLLM(),
  tts=DummyTTS(),
  tools=tools,
)
```

## Architecture (high level)

VARB is an event-driven orchestrator around pluggable components:

1. **AudioInput** yields PCM frames
2. **VAD** segments speech
3. **ASR** produces text
4. **LLM** decides: respond or call tools
5. **Tools** execute side effects / retrieval
6. **TTS** returns audio for playback or saving

See: `src/varb/core/agent.py` for the orchestration flow and `src/varb/core/components/*` for the interfaces.

## Provider adapters (optional)

- `OpenAICompatibleChatLLM` supports an OpenAI-compatible `/v1/chat/completions` endpoint (install extra: `.[openai]`).

## Voice Agent Copilot (Builder Assistant)

Generate a complete Engati-ready voice agent configuration from a short description.

```bash
pip install -e ".[copilot]"
export OPENAI_API_KEY="..."
export OPENAI_MODEL="..."
export ENGATI_DEPLOY_URL="https://api.engati.com/bot-api/v2.0/customer/123083/bot/55475be83d194956/flow/C0325DA1AC554D53A555FB74E961B645"
export ENGATI_AUTH_HEADER="Authorization"
export ENGATI_AUTH_VALUE="Basic <your-token>"
uvicorn varb.copilot.app:app --reload
```

Then open `http://127.0.0.1:8000` and submit a prompt like:

```
Create a hospital appointment booking voice agent in Kanglish
```

Demo flow steps:
1. Describe the use case.
2. Generate the agent configuration.
3. Review the flow preview.
4. Deploy (simulated) to `/engati/api/create-agent`.
