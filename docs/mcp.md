# MCP server

`robo-mcp` exposes one stdio tool, `search_electronic_components`, for searching all six stores. It uses `UnifiedSearchClient` and returns formatted text with product prices, stock and links. It does not expose a cart optimization tool.

## Install and connect

```bash
pip install "robo-market-search[mcp]"
```

Add a stdio server to the MCP client's configuration:

```json
{
  "mcpServers": {
    "robo-market-search": {
      "command": "robo-mcp",
      "args": []
    }
  }
}
```

The client must be able to resolve `robo-mcp` in its environment. Use the executable's absolute path if its PATH differs from your shell. Configuration file locations depend on the MCP client; use that client's stdio server settings.

## Tool contract

| Input | Type | Default | Meaning |
| :--- | :--- | :--- | :--- |
| `query` | string | Required | Product search term |
| `limit_per_store` | integer | `5` | Maximum requested results per store |

Example prompt: “Search for ESP32 development boards in the supported Turkish stores and show product links and stock.” Store calls require network access; an empty result is not proof that a part is unavailable everywhere.

## Local verification

The repository includes `examples/mcp_client_example.py`. Run it from a checkout with the MCP extra installed:

```bash
python examples/mcp_client_example.py
```

This makes live marketplace requests. Cart optimization is available through [CLI](cli.md), [SDK](sdk.md) or [REST](api.md), independently of the MCP tool.

![MCP integration example](../.github/screenshots/mcp_example.png)

<!-- explanatory-diagram:start -->

## Explanatory diagram

One search tool is implemented. Cart planning uses the separate SDK, CLI or REST interfaces.

![MCP stdio search](diagrams/mcp.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["MCP client<br/>stdio server configuration"]
    N1["robo-mcp<br/>search_electronic_components"]
    N0 -->|"CALL TOOL"| N1
    N2["UnifiedSearchClient<br/>limit_per_store = 5 by default"]
    N1 -->|"SEARCH"| N2
    N3["Text tool response<br/>store / price / stock / URL"]
    N2 -->|"RETURN"| N3
```

</details>

[Standalone HTML diagram](diagrams/mcp.html)
<!-- explanatory-diagram:end -->
