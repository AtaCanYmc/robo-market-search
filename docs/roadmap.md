# Product Roadmap

This document defines the development milestones, architecture evolution, and release schedule for Robo Market Search.

The project follows [Semantic Versioning 2.0.0](https://semver.org/). Releases are automated through Conventional Commits and [Release Please](https://github.com/googleapis/release-please).

---

## Milestone Overview

| Milestone | Target Scope | Status | Focus Area |
| :--- | :--- | :--- | :--- |
| **v1.0.0 - v1.9.0** | Foundation & Ecosystem | Completed | Core scrapers, Unified Search, MCP server, Telegram bot, Vite Web UI. |
| **v1.10.0** | Desktop App & Store Expansion | Current Release | Tauri v2 desktop app, Özdisan & Motorobit scrapers, `src/` migration, Release Please automation. |
| **v1.11.0** | Pipeline & Automation | Planned | Full Dependabot ecosystem coverage, automated pre-commit updates, CI optimizations. |
| **v1.12.0** | Distributed Cache & Queues | Planned | Redis caching layer in `robo_market_service`, rate-limiting backpressure. |
| **v1.13.0** | Real-Time Streaming | Implemented | SSE events for BOM steps, provider text deltas and the validated result. |
| **v2.0.0** | Graph & Multi-Currency | Future Architecture | Component pin-compatibility graph, multi-currency conversion, unified GraphQL API. |

---

## Detailed Milestones

### Completed Milestones

#### v1.0.0 - v1.9.0: Foundation & Multi-Interface Support
- Core HTTP client with `curl_cffi` browser fingerprint impersonation.
- Scraper engines for Robotistan, Robolink, Robo90, and Direncnet.
- Unified search orchestrator with parallel query execution and deduplication.
- Split-cart shopping cost optimizer with store-specific free shipping thresholds.
- Fast-path containerization with root and demo Dockerfiles.
- REST API layer built on FastAPI with BYOK (Bring Your Own API Key) authentication.
- Model Context Protocol (MCP) server for Claude Desktop and AI editor integration.
- Telegram bot interface for real-time component queries and cart calculation.
- Web demonstration application using React 18, Tailwind CSS v3, and Vite.

#### v1.10.0: Desktop App, Store Expansion & Packaging Hardening
- Complete redesign of the terminal interface using Rich with rounded box layouts.
- Clickable terminal hyperlinks (OSC 8) for product titles and direct store links.
- Smart subcommand routing: queries such as `robo-search "ESP32"` execute without explicit `search` keyword.
- Best-price detection with visual in-stock badges.
- Official Homebrew Tap distribution via `atacanymc/tap/robo-market-search`.
- Scraper engine expansion with Özdisan and Motorobit client integrations.
- Tauri v2 cross-platform desktop application with traffic-light drag regions, custom activity sidebar, status bar, and keyboard shortcuts (`⌘1`..`⌘4`, `⌘B`, `⌘K`).
- Dynamic package metadata resolution across Python (`importlib.metadata`) and Frontend (`package.json`).
- Automated multi-target version bumping with Release Please.

---

### In Progress & Priority Matrix

The project development is tracked across four priority tiers based on core correctness, domain architecture, ecosystem expansion, and developer experience:

```mermaid
quadrantChart
    title Feature Priority & Impact Matrix
    x-axis Low Architectural Scope --> High Architectural Scope
    y-axis Low Immediate Risk --> Critical Correctness / Risk
    quadrant-1 "P1: Domain & Search Core"
    quadrant-2 "P0: Critical Correctness & Security"
    quadrant-3 "P3: Global Integrations & SDKs"
    quadrant-4 "P2: Market Intelligence & Agent Workflows"
    "Sepet Miktar Doğruluğu": [0.25, 0.95]
    "Stok Kontrolü": [0.30, 0.90]
    "BYOK Güvenliği": [0.20, 0.88]
    "Optimizasyon API Sözleşmesi": [0.35, 0.85]
    "Cache Key Düzeltmesi": [0.22, 0.82]
    "Async Agent Execution": [0.45, 0.80]
    "Canonical Component Modeli": [0.75, 0.75]
    "Component / Offer Ayrımı": [0.80, 0.72]
    "MPN & Parametrik Arama": [0.70, 0.68]
    "Kesin Sepet Optimizasyonu": [0.65, 0.65]
    "Scraper Regressions & Concurrency": [0.55, 0.62]
    "Fiyat & Stok Geçmişi / Alarmlar": [0.60, 0.45]
    "KiCad Entegrasyonu & BOM": [0.68, 0.40]
    "Agent SSE Streaming & Datasheet": [0.72, 0.38]
    "TypeScript SDK & Global Stores": [0.85, 0.25]
    "Çok Amaçlı Pareto Optimizer": [0.88, 0.20]
```

#### P0 — Critical Correctness, Security & Core Stability
Urgent architectural and data integrity items required for production correctness:
- [x] **[P0] Sepet miktar doğruluğu**. Satır adedi ürün, kargo ve bölünmüş sepet hesaplarına girer. Tekrarlı BOM satırları korunur.
- [x] **[P0] Sepette stok filtresi**. Stok dışı teklifler elenir ve bildirilen adet satırlar arasında paylaşılır.
- [ ] **[P0] Stok kapsamını genişletme**. Sağlayıcıların ön sipariş ve belirsiz stok durumlarını daha ayrıntılı modelleme.
- [ ] **[P0] BYOK güvenliği** — *Security*: Strict memory isolation and sanitization preventing user API keys (OpenAI, Anthropic, Gemini) from leaking into logs, error traces, or disk caches.
- [x] **[P0] Optimizasyon API sözleşmesi**. `/api/v1/optimize` satır bazında parça ve adet alır, yapısal mağaza ve kargo dökümü döndürür. [REST sözleşmesi](api.md#3-post-apiv1optimize)
- [ ] **[P0] Cache key düzeltmesi** — *Core*: Include all active query parameters, store filters, and currency/stock flags in cache key hashing to prevent collisions and stale hits.
- [x] **[P0] Async agent execution** — *API*: JSON analysis and BOM pipelines run in bounded worker threads. [Worker behavior](api.md#agent-worker-behavior)

#### P1 — Domain Model, Search Quality & Advanced Optimization
Foundational domain models, scraping stability, and mathematical optimization:
- [ ] **[P1] Canonical Component modeli** — *Domain*: Canonical representation of electronic parts across disparate vendors (package, footprint, specs).
- [ ] **[P1] Component / Offer ayrımı** — *Domain*: Decoupling abstract components from vendor-specific market offers (price, stock, URL, currency).
- [ ] **[P1] MPN matching** — *Search*: Manufacturer Part Number exact and fuzzy matching engine.
- [ ] **[P1] Teknik özellik normalizasyonu** — *Search*: Standardized unit normalization (resistance, capacitance, voltage ratings, tolerance).
- [ ] **[P1] Parametrik arama** — *Search*: Parametric search filters across component specifications (e.g., package, ratings).
- [ ] **[P1] Provider registry refactor** — *Core*: Fully decoupled, dynamic store registry and lifecycle hooks.
- [ ] **[P1] Provider hata durumları** — *Core*: Standardized error hierarchy (`StoreError`) covering Cloudflare/bot mitigation, 403, 429, timeouts, and DOM drift.
- [ ] **[P1] Bounded concurrency** — *Core*: Per-store bounded concurrency semaphores to prevent store rate limiting and anti-bot bans.
- [ ] **[P1] Scraper regression fixtures** — *Testing*: Offline HTML snapshot fixtures for comprehensive scraper regression test suites.
- [ ] **[P1] Kesin sepet optimizasyonu** — *Optimizer*: Exact mathematical optimization (Mixed-Integer Linear Programming) replacing pure heuristics for global minimum cost.
- [ ] **[P1] Stok adedi ve MOQ** — *Optimizer*: Handling exact available stock limits and Minimum Order Quantities (MOQ) in cart solver.
- [ ] **[P1] Bütçe kısıtlamaları** — *Optimizer*: Budget-constrained optimization prioritizing essential components and suggesting cost-effective tradeoffs.
- [ ] **[P1] Çoklu para birimi doğruluğu** — *Domain*: Real-time exchange rate normalization (USD/EUR/TRY) for international and foreign-indexed pricing.

#### P2 — Market Intelligence, Workspace & Agent Intelligence
Enhanced user workspace workflows, EDA integrations, and LLM agent capabilities:
- [x] **[P2] Fiyat ve stok geçmişi**. Kaydedilen teklifler için SQLite geçmişi ve web tablosu.
- [x] **[P2] Uygulama içi fiyat ve stok bildirimleri**. Hedef fiyat geçişi ve yeniden stoklanma bildirimleri.
- [x] **[P2] Harici bildirim kanalları**. [Webhook ve Telegram teslimatı](configuration.md#saved-offers-and-notifications).
- [x] **[P2] Provider health dashboard** — *Core*: [Store telemetry](provider-health.md) for scraper outcomes, latency, and circuit status.
- [x] **[P2] BOM kaydetme ve versiyonlama**. Yerel proje kayıtları, sürümleri sepette yeniden açma ve satır bazında karşılaştırma. [BOM rehberi](bom-workflow.md#bom-projelerini-kaydetme-ve-sürümleri-karşılaştırma)
- [x] **[P2] Elektronik envanteri**. Yerel parça ve adet kayıtları, tekrarlı BOM satırlarında ortak stok paylaştırma ve yalnızca eksik adetleri sepete gönderme. [Envanter rehberi](bom-workflow.md#envanterdeki-parçaları-sepetten-düşme)
- [x] **[P2] Teslimatı envantere işleme**. Mağaza siparişini kaydetme, satır bazında kısmi teslimat, bakiye kontrolü ve tekrar işlemeyi önleme. [Teslimat rehberi](bom-workflow.md#teslim-alınan-siparişi-envantere-ekleme)
- [x] **[P2] Sipariş iptali ve iade**. Bekleyen adetleri iptal etme, teslim alınan parçaları iade etme ve tekrarlı işlemleri önleme. [İptal ve iade rehberi](bom-workflow.md#sipariş-satırını-iptal-etme-veya-iade-kaydetme)
- [x] **[P2] Envanter hareket geçmişi**. Teslimat, iade ve manuel stok değişikliklerinin parça bazında tarih, referans ve adet dökümü, parça ve tarih filtreli CSV. [Hareket geçmişi rehberi](bom-workflow.md#envanter-hareket-geçmişini-inceleme)
- [x] **[P2] BOM aktarımı ve sepet dışa aktarımı**. CSV, TSV ve KiCad BOM XML içe aktarımı, sütun eşleme ve önerilen sepetin mağaza bazında CSV çıktısı. [BOM rehberi](bom-workflow.md)
- [x] **[P2] Agent SSE streaming** — *Agent*: BOM stage progress and provider output via [SSE](api.md#stream-a-bom).
- [ ] **[P2] Agent checkpoint** — *Agent*: Resumable execution checkpoints for complex multi-step hardware research pipelines.
- [ ] **[P2] Datasheet intelligence** — *Agent*: Automated extraction of electrical ratings, pinouts, and application circuits from vendor datasheets.
- [ ] **[P2] Deterministik uyumluluk motoru** — *Agent*: Rule-based validation engine for voltage levels, logic compatibility, and pinouts.
- [x] **[P2] Veri sayfası temelli sınırlı alternatif kataloğu**. Belirli 74HC595 ve 74HC14 varyantlarını karşılaştırma ve seçilen alternatifi sepete uygulama.
- [ ] **[P2] Bileşen alternatif kapsamını genişletme**. Daha fazla bileşen ailesi ve işlevsel alternatifler.

#### P3 — Global Ecosystem, Extended Platforms & Advanced Solvers
Cross-platform SDKs, global marketplace integration, and multi-objective solvers:
- [ ] **[P3] TypeScript SDK** — *Integration*: Type-safe TypeScript/JavaScript client SDK generated from OpenAPI specs.
- [ ] **[P3] Uluslararası sağlayıcılar** — *Integration*: Support for global electronic distributors (Mouser, DigiKey, LCSC, Farnell).
- [ ] **[P3] Çok amaçlı Pareto optimizer** — *Optimizer*: Multi-objective Pareto frontier solver balancing price, shipping speed, and package consolidation.
- [ ] **[P3] Harici provider SDK** — *Integration*: Third-party plugin SDK allowing community developers to write and register custom store scrapers.

---

### Milestone Evolution Roadmap

#### v1.11.0: Automation & Dependency Governance
- Dynamic CLI package version resolution via `importlib.metadata`.
- Repository-wide Dependabot configuration covering root, `app/`, `app/backend`, `app/frontend`, Dockerfiles, and GitHub Actions.
- Automated weekly pre-commit hook update workflow via GitHub Actions.
- Dependency synchronization across Python packages and frontend build manifests.

#### v1.12.0: Scraper Expansion & Distributed Caching
- **New Scraper Integrations**:
  - Implement `RobitshopClient` for maker and development boards.
  - Implement `KartalOtomasyonClient` for industrial sensors and automation components.
- **Distributed Cache Layer**:
  - Add optional Redis backend to `robo_market_service` alongside the in-memory cache.
  - Implement TTL-based cache invalidation per market source.
- **Scraper Resilience**:
  - Circuit-breaker pattern to gracefully isolate failing market endpoints.
  - Automated fallback headers and catalog pagination recovery.

#### v1.13.0: Streaming Agent & Telemetry
- **Agent Streaming Protocol** sends requirements, BOM generation and compatibility events over SSE. OpenAI, Anthropic, Gemini, Groq and Ollama stream output deltas. [SSE contract](api.md#stream-a-bom)
- **Platform Security** tracks Tauri’s GTK4 migration for the Linux `glib` advisory. [Migration and verification checklist](desktop-security.md)
- **Price Alerting** is available in the web watchlist and REST API, with optional server-configured webhook and Telegram delivery. [Watchlist contract](api.md#saved-offers-and-notifications)

#### v2.0.0: Advanced Component Graph & Enterprise Features
- **Component Equivalence Graph**:
  - Pin-to-pin and functional replacement suggestion engine for out-of-stock items.
  - Datasheet parameter normalization (voltage, footprint, current rating).
- **Internationalization & Currency**:
  - Multi-currency normalization (USD, EUR, TRY) using central bank exchange feeds.
  - Multi-language catalog matching for international components.
- **Client SDK Generation**:
  - Automated TypeScript client generation from OpenAPI specifications.
  - Python SDK asynchronous client parity across all endpoints.

---

## Release Process

Releases follow an automated continuous delivery flow:

```mermaid
flowchart LR
    A["Pull Request Merged"] --> B["Release Please Action"]
    B --> C{"Version Bump Needed?"}
    C -->|Yes| D["Generate Release PR"]
    D --> E["Merge Release PR"]
    E --> F["Create GitHub Release & Tag"]
    F --> G["Publish to PyPI"]
    F --> H["Update Homebrew Formula"]
    C -->|No| I["No Release Action"]
```

---

## Feedback & Feature Proposals

Feature proposals and roadmap suggestions should follow the structured issue templates:

1. Check existing initiatives in the [Issue Tracker](https://github.com/AtaCanYmc/robo-market-search/issues).
2. Open a feature request using the structured GitHub Issue template with clear technical motivation and verification steps.
3. For architectural modifications, submit an Architecture Decision Record (ADR) draft in [`adr/`](adr/).
