from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class CopilotRequest(BaseModel):
    description: str = Field(..., description="Natural language description of the voice agent use case.")
    language: str | None = Field(None, description="Requested language or code-switching.")
    tone: str | None = Field(None, description="Desired tone/persona, e.g., friendly, professional.")
    channel: str | None = Field(None, description="Channel such as outbound, inbound, WhatsApp voice.")
    voice_provider: str | None = Field(None, description="Telephony/voice provider if known.")
    integrations: list[str] | None = Field(None, description="Known integrations such as CRM or APIs.")
    constraints: list[str] | None = Field(None, description="Hard constraints or policies to follow.")
    include_demo: bool = Field(False, description="Include a compact demo summary in response.")


class UseCaseAnalysis(BaseModel):
    domain: str
    use_case: str
    business_goal: str | None = None
    metric_type: str | None = None
    language: str
    code_switching: str | None = None
    tone: str | None = None
    channel: str | None = None
    direction: str | None = None
    voice_provider: str | None = None
    required_fields: list[str] = Field(default_factory=list)
    intents: list[str] = Field(default_factory=list)
    entities: list[str] = Field(default_factory=list)
    dispositions: list[str] = Field(default_factory=list)
    lead_ratings: list[str] = Field(default_factory=list)
    integrations: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)


class PromptModule(BaseModel):
    system_prompt: str
    attributes: list[dict[str, Any]]
    tools: list[dict[str, Any]]
    pronunciation_rules: list[dict[str, str]]
    knowledge_base: str


class FlowModule(BaseModel):
    flow: list[dict[str, Any]]
    notes: list[str] = Field(default_factory=list)


class IntentModule(BaseModel):
    intents: list[dict[str, Any]]


class FallbackModule(BaseModel):
    fallback_rules: list[dict[str, Any]]


class TestCaseModule(BaseModel):
    test_cases: list[dict[str, Any]]


class CopilotModules(BaseModel):
    use_case_analyzer: UseCaseAnalysis
    prompt_generator: PromptModule
    conversation_flow_generator: FlowModule
    intent_generator: IntentModule
    fallback_generator: FallbackModule
    test_case_generator: TestCaseModule


class EngatiConfig(BaseModel):
    agent_name: str
    language: str
    tone: str | None = None
    channel: str | None = None
    system_prompt: str
    conversation_flow: list[dict[str, Any]]
    intents: list[dict[str, Any]]
    entities: list[dict[str, Any]]
    fallback_rules: list[dict[str, Any]]
    test_cases: list[dict[str, Any]]
    dispositions: list[dict[str, Any]] = Field(default_factory=list)
    integrations: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CopilotResponse(BaseModel):
    generated_at: str
    warnings: list[str] = Field(default_factory=list)
    modules: CopilotModules
    engati_config: EngatiConfig
    demo: dict[str, Any] | None = None

    @staticmethod
    def now_iso() -> str:
        return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
