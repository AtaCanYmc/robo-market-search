---
name: robo-market-agent
description: Run the 7-step AI hardware design agent (robo-agent / RoboMarketAgent) to turn a hardware project description into requirements, a Bill of Materials (BOM), voltage/pin compatibility checks, and store sourcing plans with BYOK LLM providers and checkpoint/resume support.
---

# Robo Market Agent — Hardware BOM & Compatibility Analysis

Use this skill when the user describes a hardware/robotics project in natural language and wants to generate requirements, a BOM, compatibility checks, and a Turkish marketplace sourcing plan using `robo-agent` or `RoboMarketAgent`.

## Prerequisites & Installation

```bash
pip install "robo-market-search[agent]"
```

Supported LLM providers: `openai`, `anthropic`, `gemini`, `deepseek`, `groq`, `ollama`, and `mock`.

## 1. CLI (`robo-agent`)

```bash
# Offline/no-LLM-key dry run with mock provider (still searches stores unless mocked)
robo-agent run "ESP32 ile sıcaklık ve nem takip cihazı" --provider mock

# Run with a real BYOK provider
OPENAI_API_KEY="sk-..." robo-agent run "2WD çizgi izleyen robot, LiPo pil ile" --provider openai

# Save progress to a checkpoint and resume if interrupted
robo-agent run "Güneş enerjili sulama sistemi" --provider gemini --checkpoint proje.checkpoint.json
robo-agent run "Güneş enerjili sulama sistemi" --provider gemini --checkpoint proje.checkpoint.json --resume
```

Credential resolution for `robo-agent` CLI:
- Per-provider environment variables: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `DEEPSEEK_API_KEY`, plus `OPENAI_BASE_URL` / `OPENAI_MODEL`.
- Saved local config: `~/.config/robo-market-agent/config.json` (plain text — do not commit or echo keys).

## 2. Python SDK (`RoboMarketAgent`)

```python
from robo_market_agent import RoboMarketAgent
from robo_market_agent.providers import MockLLMProvider

# RoboMarketAgent defaults to MockLLMProvider when no provider is passed
agent = RoboMarketAgent(llm_provider=MockLLMProvider())
result = agent.run("ESP32 ile akıllı bitki sulama sistemi")
```

To use a real provider, pass `OpenAIProvider`, `AnthropicProvider`, `GeminiProvider`, `DeepSeekProvider`, `GroqProvider`, or `OllamaProvider`.

## 3. REST API BYOK Headers (`/api/v1/agent/*`)

When calling the agent via `robo-api`:
- Environment defaults: `ROBO_AGENT_PROVIDER`, `ROBO_AGENT_KEY`, `ROBO_AGENT_BASE_URL`, `ROBO_AGENT_MODEL`.
- Per-request BYOK headers: `X-Provider`, `X-API-Key`, `X-OpenAI-API-Key`, `X-OpenAI-Base-URL`, `X-Base-URL`, `X-OpenAI-Model`, `X-Gemini-API-Key`, `X-Anthropic-API-Key`, `Authorization: Bearer ...`.
- Precedence: request payload > `X-OpenAI-API-Key` > `Authorization: Bearer` > `X-API-Key` > provider-specific header.

## 4. Deterministic Engineering Checks (No LLM Required)

For explicit circuit connections, datasheet PDF/OCR extraction, and orthogonal schematic review, `robo_market_search` / `robo_market_api` also provide deterministic (AI-free) DC rule checks. Prefer deterministic checks over LLM guesses when verifying voltage levels, polarity, or pin limits.

## Guardrails

- Never print, log, or commit API keys from environment variables or `~/.config/robo-market-agent/config.json`.
- Use `--provider mock` for smoke tests and CI checks to avoid external LLM spend.
- Treat LLM-generated BOMs and compatibility reports as engineering drafts; verify pinouts, voltage ratings, and current draw against official datasheets.
