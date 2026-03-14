from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from .deploy import deploy_to_engati, simulate_deploy
from .generator import build_generator
from .models import CopilotRequest, CopilotResponse, EngatiConfig

app = FastAPI(title="Voice Agent Copilot", version="0.1.0")


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Voice Agent Copilot</title>
    <style>
      :root {
        --bg: #0c0f12;
        --panel: #13171c;
        --accent: #ff7a1a;
        --accent-2: #18a0fb;
        --text: #e6edf3;
        --muted: #9aa4ad;
        --border: #222a33;
      }
      body {
        font-family: "Space Grotesk", ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif;
        background: radial-gradient(circle at top, #16202a 0%, #0c0f12 55%, #0b0b0b 100%);
        color: var(--text);
        margin: 0;
        padding: 32px;
      }
      .container { max-width: 1100px; margin: 0 auto; }
      .hero { display: flex; align-items: center; justify-content: space-between; gap: 24px; }
      .hero h1 { font-size: 40px; margin: 0 0 8px 0; }
      .hero p { color: var(--muted); margin: 0; }
      .card { background: var(--panel); border: 1px solid var(--border); border-radius: 14px; padding: 18px; }
      .grid { display: grid; grid-template-columns: 1.2fr 1fr; gap: 18px; margin-top: 18px; }
      textarea, input, select {
        width: 100%; font-size: 16px; padding: 10px; border-radius: 10px;
        border: 1px solid var(--border); background: #0f1318; color: var(--text);
      }
      textarea { min-height: 150px; }
      button {
        margin-top: 12px; padding: 10px 16px; font-size: 16px; border-radius: 10px;
        border: 1px solid transparent; background: var(--accent); color: #111; cursor: pointer;
      }
      button.secondary { background: transparent; color: var(--text); border-color: var(--border); }
      .pill { display: inline-block; padding: 4px 10px; border-radius: 999px; background: #1a2230; color: var(--muted); font-size: 12px; }
      pre { background: #0b0b0b; color: #d4d4d4; padding: 16px; overflow: auto; border-radius: 10px; }
      .steps { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin-top: 10px; }
      .step { border: 1px solid var(--border); border-radius: 10px; padding: 10px; text-align: center; color: var(--muted); }
      .step.active { border-color: var(--accent-2); color: var(--text); }
      .flow-list { margin-top: 10px; display: grid; gap: 8px; }
      .flow-item { padding: 10px; border: 1px dashed var(--border); border-radius: 10px; color: var(--muted); }
      .row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
      .deploy { display: flex; gap: 10px; align-items: center; margin-top: 12px; }
      .deploy .status { color: var(--muted); }
      @media (max-width: 900px) {
        .grid { grid-template-columns: 1fr; }
        .steps { grid-template-columns: repeat(2, 1fr); }
        .row { grid-template-columns: 1fr; }
      }
    </style>
  </head>
  <body>
    <div class="container">
      <div class="hero">
        <div>
          <span class="pill">Hackathon Demo Flow</span>
          <h1>Voice Agent Copilot</h1>
          <p>Describe a use case, generate a full Engati config, preview the flow, then deploy.</p>
        </div>
        <div class="card">
          <div class="steps">
            <div class="step" id="step-1">1. Describe</div>
            <div class="step" id="step-2">2. Generate</div>
            <div class="step" id="step-3">3. Review Flow</div>
            <div class="step" id="step-4">4. Deploy</div>
            <div class="step" id="step-5">5. Live</div>
          </div>
        </div>
      </div>

      <div class="grid">
        <div class="card">
          <div class="row">
            <input id="language" placeholder="Language (e.g., Kanglish)" />
            <input id="tone" placeholder="Tone (e.g., friendly)" />
            <input id="channel" placeholder="Channel (e.g., outbound voice)" />
          </div>
          <textarea id="desc" placeholder="Create a hospital appointment booking voice agent in Kanglish"></textarea>
          <div class="deploy">
            <button onclick="generate()">Generate</button>
            <button class="secondary" onclick="deploy()">Deploy</button>
            <span class="status" id="deploy-status">Not deployed</span>
          </div>
        </div>

        <div class="card">
          <h3>Flow Preview</h3>
          <div id="flow" class="flow-list">No flow generated yet.</div>
        </div>
      </div>

      <div class="card" style="margin-top: 18px;">
        <h3>Generated JSON</h3>
        <pre id="output">Waiting for input...</pre>
      </div>
    </div>
    <script>
      let latestConfig = null;
      const step = (n) => document.getElementById(`step-${n}`).classList.add('active');
      step(1);

      async function generate() {
        step(2);
        const description = document.getElementById('desc').value;
        const language = document.getElementById('language').value || null;
        const tone = document.getElementById('tone').value || null;
        const channel = document.getElementById('channel').value || null;
        const res = await fetch('/generate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ description, language, tone, channel, include_demo: true }),
        });
        const data = await res.json();
        latestConfig = data.engati_config || null;
        document.getElementById('output').textContent = JSON.stringify(data, null, 2);
        renderFlow(latestConfig);
        step(3);
      }

      async function deploy() {
        if (!latestConfig) {
          document.getElementById('deploy-status').textContent = 'Generate first.';
          return;
        }
        step(4);
        const res = await fetch('/deploy', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(latestConfig),
        });
        const data = await res.json();
        document.getElementById('deploy-status').textContent = `Deployed: ${data.agent_id}`;
        step(5);
      }

      function renderFlow(config) {
        const root = document.getElementById('flow');
        if (!config || !config.conversation_flow) {
          root.textContent = 'No flow generated yet.';
          return;
        }
        root.innerHTML = '';
        config.conversation_flow.forEach((stepObj) => {
          const item = document.createElement('div');
          item.className = 'flow-item';
          item.textContent = stepObj.step || JSON.stringify(stepObj);
          root.appendChild(item);
        });
      }
    </script>
  </body>
</html>
"""


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/generate", response_model=CopilotResponse)
async def generate(req: CopilotRequest) -> CopilotResponse:
    generator = build_generator()
    try:
        return await generator.generate(req)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/deploy")
def deploy(config: EngatiConfig) -> dict[str, str]:
    try:
        return deploy_to_engati(config)
    except Exception:
        # Fallback to simulated deploy if real integration fails
        return simulate_deploy(config)
