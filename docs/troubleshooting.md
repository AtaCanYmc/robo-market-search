# Troubleshooting Guide

Common issues, error messages, and step-by-step diagnostic solutions for **Robo Market Search**.

---

## Common Issues & Solutions

### 1. `Agent analysis failed: [Errno 2] No such file or directory: '.../prompts/system.txt'`

- **Cause**: Non-python `.txt` prompt template files were omitted during package build or Docker pip installation.
- **Solution**: Reinstall a built distribution that includes `robo_market_agent/prompts/*.txt`. The repository declares these files as package data in `pyproject.toml` and fallback loading in `prompts/__init__.py`. Inspect the installed wheel and rebuild the container if its layer contains an older package.

---

### 2. `ImportError: groq package is required to use GroqProvider. Install with pip install groq.`

- **Cause**: The specific LLM SDK package (`groq`, `openai`, `anthropic`, `google-genai`, `ollama`) is missing from the environment.
- **Solution**: Install full dependencies or specific LLM SDK:
  ```bash
  pip install "robo-market-search[all]"
  # or individually:
  pip install groq openai anthropic google-genai ollama
  ```

---

### 3. HTTP `403 Forbidden` / Cloudflare Blocking

- **Cause**: E-commerce stores (e.g. Robotistan, Robolink) detecting standard Python `urllib` or `requests` User-Agent.
- **Solution**: Robo Market Search uses `curl_cffi` with store-specific TLS profiles, including `safari15_5` and `chrome120`. Install the dependency version required by `pyproject.toml`. A WAF can still reject requests; inspect store errors and retry later rather than assuming the fingerprint guarantees access.

---

### 4. Images Not Rendering in Web Demo / Mixed Content Error

- **Cause**: Store CDN URLs returning `http://` instead of `https://` or blocking hotlinking via HTTP `Referer` headers.
- **Solution**: The Vite React Web UI normalizes store image URLs to HTTPS and attaches `referrerPolicy="no-referrer"` to image tags.

---

### 5. Robolink Product Names Containing `||` Metadata

- **Cause**: Robolink search API embeds raw keyword tags inside product names (e.g. `ESP32 Board||esp32 kartı, esp32`).
- **Solution**: Cleaned in SDK and Frontend by splitting strings on `||` (`title.split('||')[0]`).

---

### 6. MCP Server Not Detected in Claude Desktop

- **Cause**: Incorrect command path or missing `robo-mcp` binary in `PATH`.
- **Solution**: Verify `robo-mcp` is callable in your terminal:
  ```bash
  which robo-mcp
  ```
  If using virtualenv, specify full absolute path in `claude_desktop_config.json`:
  ```json
  {
    "mcpServers": {
      "robo-market-search": {
        "command": "/Users/name/.venv/bin/robo-mcp",
        "args": []
      }
    }
  }
  ```

<!-- explanatory-diagram:start -->

## Explanatory diagram

A 403 can reflect marketplace policy despite TLS impersonation. Empty search results alone do not identify the cause.

![Diagnose a failed search](diagrams/troubleshooting.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Reproduce with one interface<br/>record query + error + environment"]
    N1["Verify dependencies and config<br/>matching extra + executable path"]
    N0 -->|"CHECK"| N1
    N2["Inspect store outcomes<br/>on_error + provider health"]
    N1 -->|"INSPECT"| N2
    N3["Apply the relevant correction<br/>dependency / packaging / store access"]
    N2 -->|"RETRY"| N3
```

</details>

[Standalone HTML diagram](diagrams/troubleshooting.html)
<!-- explanatory-diagram:end -->
