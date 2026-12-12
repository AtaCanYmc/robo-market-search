---
title: Robo Market Search API
sdk: docker
app_port: 8000
---

# Robo Market Search API

Public REST API for [robo-market-search](https://github.com/AtaCanYmc/robo-market-search).

- Docs: `/docs`
- Health: `/health`
- Providers: `/api/v1/providers`

<!-- explanatory-diagram:start -->

## Explanatory diagram

Provision persistence and secrets through the host. An API health response does not verify every marketplace.

![Spaces Docker API wrapper](../../docs/diagrams/hf-spaces.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Space configuration<br/>sdk: docker / app_port: 8000"]
    N1["Docker wrapper<br/>deploy/hf-spaces/Dockerfile"]
    N0 -->|"BUILD"| N1
    N2["robo-api<br/>HOST + PORT environment"]
    N1 -->|"START"| N2
    N3["HTTP endpoints<br/>/docs /health /api/v1/providers"]
    N2 -->|"EXPOSE"| N3
```

</details>

[Standalone HTML diagram](../../docs/diagrams/hf-spaces.html)
<!-- explanatory-diagram:end -->
