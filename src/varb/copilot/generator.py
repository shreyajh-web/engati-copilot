from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from .models import (
    CopilotModules,
    CopilotRequest,
    CopilotResponse,
    EngatiConfig,
    FallbackModule,
    FlowModule,
    IntentModule,
    PromptModule,
    TestCaseModule,
    UseCaseAnalysis,
)
from .prompts import config_generator_prompt, use_case_analyzer_prompt
from .utils import extract_json


@dataclass
class LLMConfig:
    api_key: str | None
    model: str | None
    base_url: str
    timeout_s: float = 60.0
    json_mode: bool = False


class CopilotGenerator:
    def __init__(self, cfg: LLMConfig) -> None:
        self.cfg = cfg

    async def generate(self, req: CopilotRequest) -> CopilotResponse:
        warnings: list[str] = []
        if not self.cfg.api_key or not self.cfg.model:
            warnings.append("OPENAI_API_KEY or OPENAI_MODEL not set; using rule-based fallback.")
            return self._fallback(req, warnings)

        analysis = await self._analyze(req)
        modules, engati_config = await self._generate_config(analysis)

        demo = None
        if req.include_demo:
            demo = {
                "input": req.description,
                "flow_preview": [step.get("step") for step in engati_config.conversation_flow],
                "deploy_endpoint": "/engati/api/create-agent",
            }

        return CopilotResponse(
            generated_at=CopilotResponse.now_iso(),
            warnings=warnings,
            modules=modules,
            engati_config=engati_config,
            demo=demo,
        )

    async def _analyze(self, req: CopilotRequest) -> UseCaseAnalysis:
        prompt = use_case_analyzer_prompt(req.description)
        data = await self._complete_json(system="You are a strict JSON generator.", user=prompt)
        # Override with explicit request fields if provided
        if req.language:
            data["language"] = req.language
        if req.tone:
            data["tone"] = req.tone
        if req.channel:
            data["channel"] = req.channel
        if req.voice_provider:
            data["voice_provider"] = req.voice_provider
        if req.integrations:
            data["integrations"] = list(dict.fromkeys((data.get("integrations") or []) + req.integrations))
        if req.constraints:
            open_q = data.get("open_questions") or []
            open_q.extend([f"Constraint: {c}" for c in req.constraints])
            data["open_questions"] = open_q

        return UseCaseAnalysis.model_validate(data)

    async def _generate_config(self, analysis: UseCaseAnalysis) -> tuple[CopilotModules, EngatiConfig]:
        prompt = config_generator_prompt(analysis.model_dump_json())
        data = await self._complete_json(system="You are a strict JSON generator.", user=prompt)

        prompt_module = PromptModule.model_validate(data["prompt_generator"])
        flow_module = FlowModule.model_validate(data["conversation_flow_generator"])
        intent_module = IntentModule.model_validate(data["intent_generator"])
        fallback_module = FallbackModule.model_validate(data["fallback_generator"])
        test_case_module = TestCaseModule.model_validate(data["test_case_generator"])

        engati_data = data["engati_config"]
        engati_data["system_prompt"] = prompt_module.system_prompt
        engati_data["conversation_flow"] = flow_module.flow
        engati_data["intents"] = intent_module.intents
        engati_data["fallback_rules"] = fallback_module.fallback_rules
        engati_data["test_cases"] = test_case_module.test_cases

        if "entities" not in engati_data:
            engati_data["entities"] = [
                {"name": item.get("name"), "type": item.get("type", "string"), "required": True}
                for item in prompt_module.attributes
            ]
        if "dispositions" not in engati_data or not engati_data["dispositions"]:
            engati_data["dispositions"] = [
                {"name": name, "category": "Answered", "description": "Auto-generated disposition."}
                for name in (analysis.dispositions or [])
            ]
        if "integrations" not in engati_data or not engati_data["integrations"]:
            engati_data["integrations"] = self._default_integrations(analysis)
        if "metadata" not in engati_data:
            engati_data["metadata"] = {}
        engati_data["metadata"].setdefault("lead_ratings", analysis.lead_ratings)
        engati_data["metadata"].setdefault("required_fields", analysis.required_fields)

        modules = CopilotModules(
            use_case_analyzer=analysis,
            prompt_generator=prompt_module,
            conversation_flow_generator=flow_module,
            intent_generator=intent_module,
            fallback_generator=fallback_module,
            test_case_generator=test_case_module,
        )
        engati_config = EngatiConfig.model_validate(engati_data)
        return modules, engati_config

    async def _complete_json(self, system: str, user: str) -> dict[str, Any]:
        data = await self._call_openai(system=system, user=user)
        return extract_json(data)

    async def _call_openai(self, system: str, user: str) -> str:
        try:
            import httpx
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(
                'Missing dependency. Install with: pip install "voice-agent-rapid-builder[openai]"'
            ) from e

        url = self.cfg.base_url.rstrip("/") + "/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.cfg.api_key}"}
        payload: dict[str, Any] = {
            "model": self.cfg.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
        }
        if self.cfg.json_mode:
            payload["response_format"] = {"type": "json_object"}

        async with httpx.AsyncClient(timeout=self.cfg.timeout_s) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        msg = ((data.get("choices") or [{}])[0].get("message")) or {}
        return msg.get("content") or ""

    def _fallback(self, req: CopilotRequest, warnings: list[str]) -> CopilotResponse:
        desc = req.description.lower()
        domain = "hospital" if "hospital" in desc else "restaurant" if "restaurant" in desc else "general"
        use_case = "appointment booking" if "appointment" in desc else "reservation" if "reservation" in desc else "lead qualification"
        language = req.language or ("Kanglish" if "kanglish" in desc else "English")
        tone = req.tone or "friendly"

        intents = ["book_appointment", "reschedule", "cancel", "check_availability", "speak_to_agent"]
        if domain == "restaurant":
            intents = ["book_table", "modify_reservation", "cancel_reservation", "check_availability"]

        required_fields = ["user_name", "user_phone", "service_type", "preferred_date", "preferred_time"]
        entities = [{"name": name, "type": "string", "required": True} for name in required_fields]

        system_prompt = (
            "CRITICAL RULES: STRICTLY ask only one question at a time. NEVER speak JSON or tool names. "
            "Do not re-ask known attributes. Keep responses under 50 words. NEVER say you are an AI.\n"
            f"You are Asha, a warm and professional {domain} representative. Your goal is to help with {use_case}. "
            f"Speak in {language}.\n"
            "Available Attributes: user_name, user_phone, service_type, preferred_date, preferred_time.\n"
            "Available Tools: terminate_call (disconnects after goodbye).\n"
            "Conversational Journey: Greeting -> Intent -> Data Capture -> Confirmation -> Closing.\n"
            "CRITICAL RULES: STRICTLY ask only one question at a time. NEVER speak JSON or tool names. "
            "Do not re-ask known attributes. Keep responses under 50 words. NEVER say you are an AI."
        )

        analysis = UseCaseAnalysis(
            domain=domain,
            use_case=use_case,
            business_goal="Automate lead capture and appointment booking.",
            metric_type="Capability Based",
            language=language,
            code_switching=None,
            tone=tone,
            channel=req.channel or "voice",
            direction="inbound",
            voice_provider=req.voice_provider,
            required_fields=required_fields,
            intents=intents,
            entities=required_fields,
            dispositions=["qualified_lead", "not_interested", "callback_requested", "wrong_number"],
            lead_ratings=["Hot", "Warm", "Cold"],
            integrations=req.integrations or [],
            open_questions=[
                "What CRM or API should receive qualified leads?",
                "What call window or peak hours should be used?",
            ],
        )

        modules = CopilotModules(
            use_case_analyzer=analysis,
            prompt_generator=PromptModule(
                system_prompt=system_prompt,
                attributes=[
                    {"name": name, "description": "Captured from user.", "type": "string"}
                    for name in required_fields
                ],
                tools=[
                    {
                        "name": "terminate_call",
                        "description": "Disconnects after closing acknowledgement.",
                        "parameters": {"type": "object", "properties": {}, "required": []},
                    }
                ],
                pronunciation_rules=[
                    {"from": "NU", "to": "N U"},
                ],
                knowledge_base="{\"service_types\":[\"General\"]}",
            ),
            conversation_flow_generator=FlowModule(
                flow=[
                    {"step": "greeting", "asks": "May I know your name?", "collects": ["user_name"]},
                    {
                        "step": "intent",
                        "asks": "Are you looking to book an appointment?",
                        "collects": ["service_type"],
                    },
                    {"step": "date", "asks": "Which date works for you?", "collects": ["preferred_date"]},
                    {"step": "time", "asks": "What time suits you?", "collects": ["preferred_time"]},
                    {"step": "confirm", "asks": "Shall I confirm this appointment?", "collects": []},
                    {"step": "close", "asks": "Thank you. We will call back shortly.", "collects": []},
                ],
                notes=["Use one question per step.", "Confirm details before closing."],
            ),
            intent_generator=IntentModule(
                intents=[
                    {"name": name, "examples": [f"{name.replace('_', ' ')}", "book an appointment"]}
                    for name in intents
                ]
            ),
            fallback_generator=FallbackModule(
                fallback_rules=[
                    {"level": 1, "prompt": "Sorry, I didn't catch that. Could you repeat?", "next_action": "repeat"},
                    {
                        "level": 2,
                        "prompt": "Are you trying to book an appointment?",
                        "next_action": "confirm_intent",
                    },
                ]
            ),
            test_case_generator=TestCaseModule(
                test_cases=[
                    {
                        "title": "Happy path booking",
                        "user_input": "I want to book an appointment",
                        "expected_step": "intent",
                        "expected_action": "ask_service_type",
                    }
                ]
            ),
        )

        engati_config = EngatiConfig(
            agent_name=f"{domain}_{use_case}".replace(" ", "_") + "_agent",
            language=language,
            tone=tone,
            channel=req.channel or "voice",
            system_prompt=modules.prompt_generator.system_prompt,
            conversation_flow=modules.conversation_flow_generator.flow,
            intents=modules.intent_generator.intents,
            entities=entities,
            fallback_rules=modules.fallback_generator.fallback_rules,
            test_cases=modules.test_case_generator.test_cases,
            dispositions=[
                {"name": "qualified_lead", "category": "Completed", "description": "All fields captured."},
                {"name": "not_interested", "category": "Answered", "description": "User declined."},
                {"name": "callback_requested", "category": "Answered", "description": "Call later."},
            ],
            integrations=[
                *self._default_integrations(analysis),
            ],
            metadata={"source": "fallback"},
        )

        demo = None
        if req.include_demo:
            demo = {
                "input": req.description,
                "flow_preview": [step.get("step") for step in engati_config.conversation_flow],
                "deploy_endpoint": "/engati/api/create-agent",
            }

        return CopilotResponse(
            generated_at=CopilotResponse.now_iso(),
            warnings=warnings,
            modules=modules,
            engati_config=engati_config,
            demo=demo,
        )

    def _default_integrations(self, analysis: UseCaseAnalysis) -> list[dict[str, Any]]:
        integrations = []
        lower = " ".join([analysis.domain, analysis.use_case]).lower()
        needs_crm = any("crm" in item.lower() or "salesforce" in item.lower() for item in analysis.integrations)
        if "hospital" in lower or needs_crm:
            integrations.append(
                {
                    "name": "salesforce_lead_update",
                    "purpose": "Update lead record, disposition, and lead rating.",
                    "required_fields": list(
                        dict.fromkeys(
                            [
                                "user_name",
                                "user_phone",
                                "service_type",
                                "doctor_preference",
                                "branch_preference",
                                "callback_time",
                                "lead_rating",
                                "disposition",
                            ]
                            + (analysis.required_fields or [])
                        )
                    ),
                }
            )
        integrations.append(
            {
                "name": "lead_push_api",
                "purpose": "Send qualified lead data to downstream system.",
                "required_fields": list(dict.fromkeys(analysis.required_fields or [])),
            }
        )
        return integrations


def build_generator() -> CopilotGenerator:
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com")
    json_mode = os.getenv("OPENAI_JSON_MODE", "").lower() in {"1", "true", "yes"}
    cfg = LLMConfig(api_key=api_key, model=model, base_url=base_url, json_mode=json_mode)
    return CopilotGenerator(cfg)
