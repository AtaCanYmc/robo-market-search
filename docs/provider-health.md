# Store health dashboard

Open **Mağaza Sağlığı** in the web or desktop sidebar. While the panel is open, it refreshes from `GET /api/v1/providers/health` every five seconds. The API returns registered stores even before any searches have run. Derived 0–100 supplier reliability scores are also exposed at `GET /api/v1/providers/reliability`.

Each store reports its circuit state and metrics from the last 100 search events observed by the API process. Unified searches, direct provider searches, and watchlist checks feed the same collector. Cache hits and market calls outside these entry points are excluded. The dashboard does not initiate marketplace traffic.

| Field | Interpretation |
| --- | --- |
| `circuit` | `closed` allows unified searches, `open` skips them, and `half_open` permits a recovery probe. |
| `successes`, `failures`, `skipped` | Completed calls that returned normally, calls with a known terminal scraper error, and calls skipped by the circuit breaker. A valid response with no matches counts as a success. |
| `success_rate` | Successes divided by attempted calls, on a 0–1 scale. Skipped calls are excluded. |
| `average_latency_ms` | Mean elapsed time of attempted calls, including failures and excluding executor wait, per-store admission wait and skipped calls. |
| `last_error_kind` | `network`, `timeout`, `rate_limit`, `forbidden`, `parsing`, `schema_drift`, `partial_response`, `unknown`, or null. Partial results remain usable but count as failures. |
| `error_counts` | Per-error-kind failure counts observed within the rolling window (e.g. `{"timeout": 2, "rate_limit": 1}`). |
| `last_outcome`, `last_attempt_at` | Latest event and latest completed attempt time in Unix seconds. |

Single-process setups admit at most two common-entry searches per store via `LocalProviderAdmission`. Multi-worker deployments can configure `RedisProviderAdmission` (backed by `ROBO_REDIS_URL` with automatic lease expiry) so workers share the per-store cap. Queued searches are not attempts until they receive a slot; guarded calls then check the current breaker state. This keeps queueing time out of scraper latency. Different stores do not share slots.

The rate and latency are null when the sample contains no attempts. In `robo-api`, telemetry is persisted across restarts using Redis when `ROBO_REDIS_URL` is set, or SQLite at `ROBO_HEALTH_DB_PATH` (default `~/.local/share/robo_market_search/provider_health.db`). Direct SDK calls without a configured store remain process-local. The scheduled scraper health workflow runs separate marketplace checks.

<!-- explanatory-diagram:start -->

## Explanatory diagram

Reading the dashboard creates no marketplace requests. Cache hits are excluded. `robo-api` persists metrics; direct SDK use keeps them in the process.

![Observed store health](diagrams/provider-health.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Observed store calls<br/>unified / direct / watchlist"]
    N1["Process-local collector<br/>last 100 search events per store"]
    N0 -->|"COLLECT"| N1
    N2["Provider health endpoint<br/>GET /api/v1/providers/health"]
    N1 -->|"SNAPSHOT"| N2
    N3["Store health panel<br/>refreshes every five seconds"]
    N2 -->|"DISPLAY"| N3
```

</details>

[Standalone HTML diagram](diagrams/provider-health.html)
<!-- explanatory-diagram:end -->
