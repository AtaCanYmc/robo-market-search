# Installation

Python installations require Python 3.10 or newer. CI covers Python 3.10, 3.11 and 3.12. The prebuilt Docker image includes Python; only Docker is required on the host.

## Docker quick start

Run the public [GitHub Container Registry (GHCR) image](https://github.com/AtaCanYmc/robo-market-search/pkgs/container/robo-market-search) without cloning or building. It supports `linux/amd64` and `linux/arm64`:

```bash
docker run -d --name robo-market-api -p 8000:8000 -v robo-data:/data ghcr.io/atacanymc/robo-market-search:latest
```

Open [API documentation](http://localhost:8000/docs) or check [health](http://localhost:8000/health). This image serves the REST API, not the React web interface or the desktop app. The named volume preserves application data under `/data` across container replacements.

`latest` follows the image last published to that tag. Select an available version tag or digest from the package page when you need a fixed deployment; do not assume every GitHub release already has an image. See [updating the image](hosting.md#updating-the-ghcr-image).

Or use the same published image through Compose from a fresh checkout:

```bash
git clone https://github.com/AtaCanYmc/robo-market-search.git
cd robo-market-search
docker compose pull api
docker compose up -d --no-build api
```

Use `docker compose up --build -d api` to build your local checkout instead.

The default service is the API on port 8000. Add the web interface on port 3000 with `docker compose --profile web up --build -d`. [Compose profiles](hosting.md#unified-compose-profiles-api-web-worker-redis-postgres) cover Redis, the watchlist worker and PostgreSQL.

## Python extras

Use a virtual environment when installing into a Python project:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "robo-market-search[cli]"
robo-search --help
```

On Windows activate with `.venv\Scripts\activate`.

| Installation | Scope | Entry point |
| :--- | :--- | :--- |
| `pip install robo-market-search` | Core SDK with `curl_cffi` and `beautifulsoup4` | Python imports |
| `pip install "robo-market-search[cli]"` | Typer and Rich | `robo-search` |
| `pip install "robo-market-search[mcp]"` | MCP server | `robo-mcp` |
| `pip install "robo-market-search[bot]"` | Aiogram bot | `robo-bot` |
| `pip install "robo-market-search[agent]"` | Agent and LLM SDKs | `robo-agent` |
| `pip install "robo-market-search[api]"` | FastAPI, Uvicorn and settings | `robo-api` |
| `pip install "robo-market-search[all]"` | All interfaces above | All five commands |
| `pip install "robo-market-search[redis]"` | Optional unified Redis cache | `ROBO_REDIS_URL` |

`[all]` excludes `[redis]`. Console scripts are always registered; missing extras can cause import errors when their commands start. To install both API and agent dependencies, use `pip install "robo-market-search[api,agent]"`.

For isolated command-line tools, `pipx install "robo-market-search[all]"` is another option. It does not make the SDK importable inside a separate project environment.

## Other distribution paths

The repository includes [Homebrew formulas](../Formula/) and [install.sh](../install.sh). For CLI installation through the personal tap:

```bash
brew install atacanymc/tap/robo-market-search
```

See [GitHub Releases](https://github.com/AtaCanYmc/robo-market-search/releases) for artifacts attached to a specific release. Available operating-system artifacts depend on that release's successful build jobs.

## Developer checkout

From the repository root, with Python 3.11 available for pre-commit:

```bash
python3 -m venv .venv
source .venv/bin/activate
make setup
make check
make test
```

`make setup` installs `.[all,dev]` and both pre-commit and commit-message hooks. Frontend dependencies are separate: `cd app/frontend` then `npm ci`. [Development commands](development.md)

<!-- explanatory-diagram:start -->

## Explanatory diagram

[all] installs the interfaces; Redis remains a separate extra. Root Docker runs only the API.

![Installation and entry points](diagrams/installation.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Select usage<br/>Python import / terminal / service"]
    N1["Install dependencies<br/>core / cli / api / agent / mcp / bot"]
    N0 -->|"SELECT EXTRA"| N1
    N2["Use the installed entry point<br/>Client / robo-search / robo-api"]
    N1 -->|"START"| N2
    N3["Check the selected interface<br/>CLI help or GET /health"]
    N2 -->|"VERIFY"| N3
```

</details>

[Standalone HTML diagram](diagrams/installation.html)
<!-- explanatory-diagram:end -->
