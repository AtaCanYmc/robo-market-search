# Documentation

New here? Start with [Getting started](getting-started.md), then open the guide for the interface you use. Guides marked TR are written in Turkish.

## Use it

| Guide | What it answers |
| :--- | :--- |
| [Getting started](getting-started.md) | Which interface fits, and the first search |
| [Installation](installation.md) | Docker, pip extras, Homebrew and desktop packages |
| [CLI](cli.md) (TR) | `robo-search` and `robo-agent` options |
| [BOM to purchase list](bom-workflow.md) (TR) | Importing a BOM, using inventory, planning orders and tracking deliveries |
| [Telegram bot](telegram.md) | Running `robo-bot` and its commands |
| [Troubleshooting](troubleshooting.md) | Blocked stores, missing extras and MCP path problems |
| [FAQ](faq.md) | Keys, optimality, caches and stored data |

## Build with it

| Guide | What it answers |
| :--- | :--- |
| [Python SDK](sdk.md) | Client, filters, cart solver and circuit checks |
| [TypeScript SDK](../sdks/typescript/README.md) | Typed client for the REST API |
| [REST API](api.md) | Endpoints, BYOK headers and response contracts |
| [MCP server](mcp.md) | Connecting an MCP client and the tool contract |
| [Agent skills](skills.md) (TR) | Installing the packaged skills for coding agents |
| [Store plugins](plugin-development.md) (TR) | Adding a store from a separate Python package |
| [Integrations](integrations.md) | `bom-sourcing` and `bomTR` |

## Operate it

| Guide | What it answers |
| :--- | :--- |
| [Configuration](configuration.md) | Environment variables, caches, credentials and notifications |
| [Hosting](hosting.md) | Container images, Compose profiles and persistent state |
| [Store providers](providers.md) | Built-in store identities and scraper behavior |
| [Store health](provider-health.md) | Circuit state, error kinds and telemetry |

## Understand and change it

| Guide | What it answers |
| :--- | :--- |
| [Architecture](architecture.md) | Package boundaries, search lifecycle and data authority |
| [ADR 0001](adr/0001-use-threadpool-and-curl-cffi.md), [ADR 0002](adr/0002-four-layered-architecture.md) | Why it uses thread pools, `curl_cffi` and four layers |
| [Contributing](../CONTRIBUTING.md) | Pull request and commit rules |
| [Development](development.md) | Local setup, make targets and tests |
| [CI and releases](ci.md) | Workflows and release automation |
| [Terminal and screenshot recordings](demos/README.md) (TR) | Reproducing the demo assets |
| [Desktop dependency security](desktop-security.md) | Tracked Tauri advisories |
| [Roadmap](roadmap.md) | Shipped and planned work |

## Verification records

Dated reports from past changes, kept for traceability. They describe the state at the time of writing and are not usage guides (TR).

- [Desktop and web app review](reports/app-review.md)
- [Website review](reports/website-review.md)
- [Website SEO](reports/website-seo.md)
- [Plugin section delivery](reports/plugin-web-delivery.md)
- [Download section delivery](reports/website-download-delivery.md)
- [Native plugin verification](reports/native-plugin-verification.md)
