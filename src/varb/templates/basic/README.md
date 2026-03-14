# {{PROJECT_NAME}}

Generated with VARB.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python3 -m agent_app
```

## Try tool calls (rule-based LLM)

Type a message like:

```
/tool time {}
```
