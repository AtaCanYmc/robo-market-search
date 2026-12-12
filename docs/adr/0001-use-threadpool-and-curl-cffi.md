# ADR 0001: Concurrent ThreadPool Execution and TLS Impersonation via `curl_cffi`

- **Status**: Accepted
- **Date**: 2026-07-31

---

## Context
Querying Turkish e-commerce stores sequentially over standard HTTP clients (e.g. `urllib` or basic `requests`) suffered from two major limitations:
1. High response latency when searching 4 stores sequentially.
2. HTTP `403 Forbidden` / Cloudflare WAF bot-detection blocks due to standard TLS fingerprinting.

---

## Decision
1. Implement `concurrent.futures.ThreadPoolExecutor` in `UnifiedSearchClient` to dispatch store searches concurrently across threads.
2. Use `curl_cffi` with `impersonate="chrome"` for HTTP sessions to approximate browser TLS fingerprints.

---

## Consequences
- **Positive**: Store calls overlap rather than waiting for each preceding store. No reproducible latency benchmark is recorded here.
- **Limitation**: TLS impersonation does not guarantee access through bot challenges or datacenter IP restrictions.
- **Negative**: Requires C extension compilation (`curl_cffi` wheel dependency).

## Current implementation

The original decision covered four stores; the unified client now includes six. The shared HTTP default is `safari15_5`; individual clients also use profiles such as `chrome120`. The literal `chrome` above records the original decision, not a current configuration instruction. See [providers](../providers.md).

<!-- explanatory-diagram:start -->

## Explanatory diagram

The original ADR covered four stores; six now ship. TLS impersonation does not guarantee bypass of bot protection.

![Parallel store requests](../diagrams/adr-0001.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Unified search query<br/>one query + per-store limit"]
    N1["ThreadPoolExecutor<br/>concurrent store calls"]
    N0 -->|"DISPATCH"| N1
    N2["curl_cffi clients<br/>store-specific TLS profiles"]
    N1 -->|"FETCH"| N2
    N3["Normalized results<br/>Product objects sorted by price"]
    N2 -->|"AGGREGATE"| N3
```

</details>

[Standalone HTML diagram](../diagrams/adr-0001.html)
<!-- explanatory-diagram:end -->
