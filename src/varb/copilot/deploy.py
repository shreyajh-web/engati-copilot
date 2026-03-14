from __future__ import annotations

import os
from datetime import datetime
from uuid import uuid4

from .models import EngatiConfig


class DeployResult(dict):
    pass


def simulate_deploy(config: EngatiConfig) -> DeployResult:
    return DeployResult(
        {
            "status": "deployed",
            "agent_id": f"agt_{uuid4().hex[:12]}",
            "agent_name": config.agent_name,
            "deployed_at": datetime.utcnow().replace(microsecond=0).isoformat() + "Z",
            "endpoint": "/engati/api/create-agent",
        }
    )


def deploy_to_engati(config: EngatiConfig) -> DeployResult:
    try:
        import httpx
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(
            'Missing dependency. Install with: pip install "voice-agent-rapid-builder[copilot]"'
        ) from exc

    url = os.getenv("ENGATI_DEPLOY_URL")
    auth_header = os.getenv("ENGATI_AUTH_HEADER", "Authorization")
    auth_value = os.getenv("ENGATI_AUTH_VALUE")
    timeout_s = float(os.getenv("ENGATI_DEPLOY_TIMEOUT", "30"))

    if not url:
        raise ValueError("ENGATI_DEPLOY_URL is not set.")
    if not auth_value:
        raise ValueError("ENGATI_AUTH_VALUE is not set.")

    headers = {auth_header: auth_value, "Content-Type": "application/json"}

    with httpx.Client(timeout=timeout_s) as client:
        resp = client.post(url, headers=headers, json=config.model_dump())
        resp.raise_for_status()
        data = resp.json() if resp.content else {}

    return DeployResult(
        {
            "status": "deployed",
            "agent_name": config.agent_name,
            "deployed_at": datetime.utcnow().replace(microsecond=0).isoformat() + "Z",
            "endpoint": url,
            "upstream_response": data,
        }
    )
