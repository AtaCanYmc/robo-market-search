# ADR 0002: 4-Layered Decoupled Architecture

- **Status**: Accepted
- **Date**: 2026-07-31

---

## Context
As the project expanded from a core search SDK to include AI Hardware Agents, CLI tools, REST API servers, MCP servers, and Vite Web UI applications, keeping all logic in a single module caused tight coupling and heavy dependency bloat.

---

## Decision
Separate the codebase into four independent logical layers:
1. `robo_market_search`: Core search SDK with `curl_cffi` and `beautifulsoup4`, without AI or framework dependencies.
2. `robo_market_service`: Caching, synonyms & ranking service.
3. `robo_market_agent`: AI Hardware Agent & BYOK provider pipeline.
4. `robo_market_api` & Applications: FastAPI REST API, CLI, MCP Server, Web UI.

---

## Consequences
- **Positive**: Clean separation of concerns; developers importing SDK do not pull FastAPI or LLM packages.
- **Positive**: Easy testing and independent module maintenance.
- **Positive**: Plug-and-play architecture for new interfaces.

## Current boundaries

All four packages ship in one Python distribution with optional extras. CLI, MCP and bot call the core SDK directly. The React frontend is built and served separately from FastAPI. `ServiceCache` is SQLite-only; see the [current architecture](../architecture.md).

<!-- explanatory-diagram:start -->

## Explanatory diagram

These are logical package boundaries in one distribution. CLI, MCP and bot can use the core directly.

![Agent dependency direction](../diagrams/adr-0002.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["REST interface<br/>robo_market_api"]
    N1["LLM orchestration<br/>robo_market_agent"]
    N0 -->|"DELEGATES"| N1
    N2["AI-free service<br/>robo_market_service"]
    N1 -->|"USES"| N2
    N3["Minimal core<br/>robo_market_search"]
    N2 -->|"USES"| N3
```

</details>

[Standalone HTML diagram](../diagrams/adr-0002.html)
<!-- explanatory-diagram:end -->
