# Store health dashboard

Open **Mağaza Sağlığı** in the web or desktop sidebar. While the panel is open, it refreshes from `GET /api/v1/providers/health` every five seconds. The API returns the six stores even before any searches have run.

Each store reports its circuit state and metrics from the last 100 search events observed by the API process. Unified searches, direct provider searches, and watchlist checks feed the same collector. Cache hits and market calls outside these entry points are excluded. The dashboard does not initiate marketplace traffic.

| Field | Interpretation |
| --- | --- |
| `circuit` | `closed` allows unified searches, `open` skips them, and `half_open` permits a recovery probe. |
| `successes`, `failures`, `skipped` | Completed calls that returned normally, calls with a known terminal scraper error, and calls skipped by the circuit breaker. A valid response with no matches counts as a success. |
| `success_rate` | Successes divided by attempted calls, on a 0–1 scale. Skipped calls are excluded. |
| `average_latency_ms` | Mean elapsed time of attempted calls, including failures and excluding executor wait and skipped calls. |
| `last_outcome`, `last_attempt_at` | Latest event and latest completed attempt time in Unix seconds. |

The rate and latency are null when the sample contains no attempts. The store metrics reset on process restart and are independent across workers. They describe observed traffic and can be stale during idle periods. The scheduled scraper health workflow runs separate marketplace checks.
