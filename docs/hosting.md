# Hosting the REST API

The repository supplies a root API Dockerfile, a two-service web stack and a Hugging Face Spaces wrapper. Choose an environment that can run the container, reach the stores and retain watchlist data across restarts. Provider pricing, quotas and idle policies are external to this repository; verify them with the host before deployment.

## API container

Run the public [GHCR image](https://github.com/AtaCanYmc/robo-market-search/pkgs/container/robo-market-search) directly without cloning the repository or installing Python on the host. Docker selects the matching `linux/amd64` or `linux/arm64` image:

```bash
docker run -d --name robo-market-api -p 8000:8000 -v robo-data:/data ghcr.io/atacanymc/robo-market-search:latest
```

Or from the repository root with Compose:

```bash
docker compose pull api
docker compose up -d --no-build api
docker compose logs -f api
```

`--no-build` uses the pulled image. To build changes from your checkout, use `docker compose up --build -d api` instead. The GHCR image starts the REST API; it does not contain the React frontend or desktop installer. [API documentation](http://localhost:8000/docs) is available once it starts.

The root Compose configuration maps port 8000 and probes `/health`. `HOST`, `PORT`, `DEBUG`, `LOG_LEVEL` and `CORS_ORIGINS` control the API process. Put a TLS-capable proxy in front of a remote deployment and set allowed origins to the browser clients you intend to serve.

`/health` confirms the process responds; it does not establish that stores are reachable. After deployment, inspect a real search and [provider telemetry](provider-health.md). Marketplace WAFs can block a cloud IP even when the health check passes.

## Updating the GHCR image

`latest` is a moving tag. The package page lists the tags and digests that actually exist. Release publishing is configured to add version and major/minor tags; a GitHub release alone does not guarantee its image build has completed. Pin an available version tag or manifest digest for repeatable deployments. Anonymous pulls are supported for this public package; no `docker login` is needed.

For the `docker run` quick start, pull the replacement first, then recreate the container using the same volume:

```bash
docker pull ghcr.io/atacanymc/robo-market-search:latest
docker stop robo-market-api
docker rm robo-market-api
docker run -d --name robo-market-api -p 8000:8000 -v robo-data:/data ghcr.io/atacanymc/robo-market-search:latest
```

Reapply any custom environment variables and port mappings when recreating your container. Keep `robo-data` to retain state. For the root Compose stack, use `docker compose pull api` followed by `docker compose up -d --no-build api`; this retains its existing named volume. Pulling an image alone does not replace a running container.

## Unified Compose profiles (`api`, `web`, `worker`, `redis`, `postgres`)

The root [docker-compose.yml](../docker-compose.yml) unifies all services with composable profiles and configurable `${API_PORT:-8000}` / `${WEB_PORT:-3000}` ports (no port conflicts):

- `docker compose up -d` — API only
- `docker compose --profile web up -d` — API + React web interface
- `docker compose --profile redis up -d` — API + Redis cache/admission
- `docker compose --profile worker up -d` — API + Redis + standalone watchlist worker (`python -m robo_market_api.app.worker`)
- `docker compose --profile postgres up -d` — API + PostgreSQL (`ROBO_DATABASE_URL`)
- `docker compose --profile full up -d` — Complete stack ([Application instructions](../app/README.md))

## Persistent state and credentials

Both Compose files (and the GHCR image) mount a named volume at `/data` and persist `ROBO_WATCH_DB_PATH=/data/watchlist.db`, `ROBO_HEALTH_DB_PATH=/data/provider_health.db`, and `ROBO_WORKSPACE_DB_PATH=/data/workspaces.db` under the non-root `appuser`. Preserve that volume to retain offers, price observations, provider health, workspaces, and queued notifications. For multi-worker deployments, pass `ROBO_REDIS_URL` and optionally `ROBO_REQUIRE_WORKSPACE_AUTH=true`. Browser BOM projects and inventory are stored on the client rather than in this volume.

Pass operator LLM and notification credentials through the host's secret settings. Compose explicitly forwards only the listed variables; add any additional application settings through your deployment configuration. [Environment reference](configuration.md)

## Hugging Face Spaces

The tracked [Space README](../deploy/hf-spaces/README.md) declares Docker and `app_port: 8000`. Its [Dockerfile](../deploy/hf-spaces/Dockerfile) wraps the API. The [deployment workflow](../.github/workflows/hf-spaces.yml) contains the repository's synchronization procedure. Configure persistent storage and secrets on the host where available; a restarted or sleeping API cannot perform watchlist checks while stopped.

<!-- explanatory-diagram:start -->

## Explanatory diagram

Health checks only verify the API responds. Watchlist checks require a running process; cloud WAF behavior can differ.

![Hosted API operation](diagrams/hosting.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Build the API container<br/>root Dockerfile or Space wrapper"]
    N1["Provide settings and storage<br/>environment + watchlist volume"]
    N0 -->|"CONFIGURE"| N1
    N2["Run the API process<br/>port 8000 + /health"]
    N1 -->|"START"| N2
    N3["Verify actual store access<br/>search + provider telemetry"]
    N2 -->|"OBSERVE"| N3
```

</details>

[Standalone HTML diagram](diagrams/hosting.html)
<!-- explanatory-diagram:end -->
