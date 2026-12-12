# Product roadmap

This is a backlog, not a release schedule. Checked items describe implemented behavior; unchecked items are proposals. Release Please owns actual version assignment. See [CHANGELOG](../CHANGELOG.md) for release history.

## Current capabilities

The code contains six store clients, optional unified Redis caching, SQLite service caching, circuit breakers, quantity-aware cart planning, the seven-step agent, SSE BOM generation, a web/desktop interface, browser-local BOM/inventory workflows and server-side offer monitoring. Some proposed items below extend these existing capabilities rather than introducing them from scratch.

## Backlog

#### P0. Critical Correctness, Security & Core Stability
Urgent architectural and data integrity items required for production correctness:
- [x] **[P0] Sepet miktar doğruluğu**. Satır adedi ürün, kargo ve bölünmüş sepet hesaplarına girer. Tekrarlı BOM satırları korunur.
- [x] **[P0] Sepette stok filtresi**. Stok dışı teklifler elenir ve bildirilen adet satırlar arasında paylaşılır.
- [ ] **[P0] Stok kapsamını genişletme**. Sağlayıcıların ön sipariş ve belirsiz stok durumlarını daha ayrıntılı modelleme.
- [ ] **[P0] BYOK güvenliğini genişletme**. *Security*: Extend coverage for credential isolation and sanitization across provider failures, logs and caches. Endpoint allowlisting and request-scoped provider options already exist.
- [x] **[P0] Optimizasyon API sözleşmesi**. `/api/v1/optimize` satır bazında parça ve adet alır, yapısal mağaza ve kargo dökümü döndürür. [REST sözleşmesi](api.md#3-post-apiv1optimize)
- [ ] **[P0] Cache key düzeltmesi**. *Core*: Include all active query parameters, store filters, and currency/stock flags in cache key hashing to prevent collisions and stale hits.
- [x] **[P0] Async agent execution**. *API*: JSON analysis and BOM pipelines run in bounded worker threads. [Worker behavior](api.md#agent-worker-behavior)

#### P1. Domain Model, Search Quality & Advanced Optimization
Foundational domain models, scraping stability, and mathematical optimization:
- [ ] **[P1] Canonical Component modeli**. *Domain*: Canonical representation of electronic parts across disparate vendors (package, footprint, specs).
- [ ] **[P1] Component / Offer ayrımı**. *Domain*: Decoupling abstract components from vendor-specific market offers (price, stock, URL, currency).
- [ ] **[P1] MPN matching**. *Search*: Manufacturer Part Number exact and fuzzy matching engine.
- [ ] **[P1] Teknik özellik normalizasyonu**. *Search*: Standardized unit normalization (resistance, capacitance, voltage ratings, tolerance).
- [ ] **[P1] Parametrik arama**. *Search*: Parametric search filters across component specifications (e.g., package, ratings).
- [ ] **[P1] Provider registry refactor**. *Core*: Extend dynamic registry discovery to explicit unified-client, API, functional-provider and UI mappings. BaseStore registration already exists.
- [ ] **[P1] Provider hata durumları**. *Core*: Extend the existing `RoboMarketError` hierarchy and provider telemetry to cover additional DOM drift and partial-response cases.
- [ ] **[P1] Bounded concurrency**. *Core*: Per-store bounded concurrency semaphores to prevent store rate limiting and anti-bot bans.
- [ ] **[P1] Scraper regression fixtures**. *Testing*: Offline HTML snapshot fixtures for comprehensive scraper regression test suites.
- [ ] **[P1] Kesin sepet optimizasyonu**. *Optimizer*: Exact mathematical optimization (Mixed-Integer Linear Programming) replacing pure heuristics for global minimum cost.
- [ ] **[P1] Stok adedi ve MOQ**. *Optimizer*: Extend existing stock-count constraints with Minimum Order Quantities (MOQ).
- [ ] **[P1] Bütçe kısıtlamaları**. *Optimizer*: Budget-constrained optimization prioritizing essential components and suggesting cost-effective tradeoffs.
- [ ] **[P1] Çoklu para birimi doğruluğu**. *Domain*: Real-time exchange rate normalization (USD/EUR/TRY) for international and foreign-indexed pricing.

#### P2. Market Intelligence, Workspace & Agent Intelligence
Enhanced user workspace workflows, EDA integrations, and LLM agent capabilities:
- [x] **[P2] Fiyat ve stok geçmişi**. Kaydedilen teklifler için SQLite geçmişi ve web tablosu.
- [x] **[P2] Uygulama içi fiyat ve stok bildirimleri**. Hedef fiyat geçişi ve yeniden stoklanma bildirimleri.
- [x] **[P2] Harici bildirim kanalları**. [Webhook ve Telegram teslimatı](configuration.md#saved-offers-and-notifications).
- [x] **[P2] Provider health dashboard**. *Core*: [Store telemetry](provider-health.md) for scraper outcomes, latency, and circuit status.
- [x] **[P2] BOM kaydetme ve versiyonlama**. Yerel proje kayıtları, sürümleri sepette yeniden açma ve satır bazında karşılaştırma. [BOM rehberi](bom-workflow.md#bom-projelerini-kaydetme-ve-sürümleri-karşılaştırma)
- [x] **[P2] Elektronik envanteri**. Yerel parça ve adet kayıtları, tekrarlı BOM satırlarında ortak stok paylaştırma ve yalnızca eksik adetleri sepete gönderme. [Envanter rehberi](bom-workflow.md#envanterdeki-parçaları-sepetten-düşme)
- [x] **[P2] Teslimatı envantere işleme**. Mağaza siparişini kaydetme, satır bazında kısmi teslimat, bakiye kontrolü ve tekrar işlemeyi önleme. [Teslimat rehberi](bom-workflow.md#teslim-alınan-siparişi-envantere-ekleme)
- [x] **[P2] Sipariş iptali ve iade**. Bekleyen adetleri iptal etme, teslim alınan parçaları iade etme ve tekrarlı işlemleri önleme. [İptal ve iade rehberi](bom-workflow.md#sipariş-satırını-iptal-etme-veya-iade-kaydetme)
- [x] **[P2] Envanter hareket geçmişi**. Teslimat, iade ve manuel stok değişikliklerinin parça bazında tarih, referans ve adet dökümü, parça ve tarih filtreli CSV. [Hareket geçmişi rehberi](bom-workflow.md#envanter-hareket-geçmişini-inceleme)
- [x] **[P2] BOM aktarımı ve sepet dışa aktarımı**. CSV, TSV ve KiCad BOM XML içe aktarımı, sütun eşleme ve önerilen sepetin mağaza bazında CSV çıktısı. [BOM rehberi](bom-workflow.md)
- [x] **[P2] Agent SSE streaming**. *Agent*: BOM stage progress and provider output via [SSE](api.md#stream-a-bom).
- [ ] **[P2] Agent checkpoint**. *Agent*: Resumable execution checkpoints for complex multi-step hardware research pipelines.
- [ ] **[P2] Datasheet intelligence**. *Agent*: Automated extraction of electrical ratings, pinouts, and application circuits from vendor datasheets.
- [ ] **[P2] Deterministik uyumluluk motoru**. *Agent*: Rule-based validation engine for voltage levels, logic compatibility, and pinouts.
- [x] **[P2] Veri sayfası temelli sınırlı alternatif kataloğu**. Belirli 74HC595 ve 74HC14 varyantlarını karşılaştırma ve seçilen alternatifi sepete uygulama.
- [ ] **[P2] Bileşen alternatif kapsamını genişletme**. Daha fazla bileşen ailesi ve işlevsel alternatifler.

#### P3. Global Ecosystem, Extended Platforms & Advanced Solvers
Cross-platform SDKs, global marketplace integration, and multi-objective solvers:
- [ ] **[P3] TypeScript SDK**. *Integration*: Type-safe TypeScript/JavaScript client SDK generated from OpenAPI specs.
- [ ] **[P3] Uluslararası sağlayıcılar**. *Integration*: Support for global electronic distributors (Mouser, DigiKey, LCSC, Farnell).
- [ ] **[P3] Çok amaçlı Pareto optimizer**. *Optimizer*: Multi-objective Pareto frontier solver balancing price, shipping speed, and package consolidation.
- [ ] **[P3] Harici provider SDK**. *Integration*: Third-party plugin SDK allowing community developers to write and register custom store scrapers.

---

## Planning and release

1. Open a scoped proposal using the repository's feature-request template, with acceptance conditions.
2. For boundary changes, write an ADR alongside the implementation proposal.
3. Verify the change with offline Python tests and relevant frontend tests.
4. Use Conventional Commits; Release Please creates the version PR and release artifacts through the existing workflows.

[CI and release mechanics](ci.md). No date or version is committed for unchecked items.

<!-- explanatory-diagram:start -->

## Explanatory diagram

Unchecked work is proposed rather than scheduled. Implemented capabilities are separated from remaining scope.

![From backlog to verified release](diagrams/roadmap.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Scoped proposal<br/>problem + acceptance conditions"]
    N1["Implementation and tests<br/>extend existing capabilities"]
    N0 -->|"IMPLEMENT"| N1
    N2["Pull request<br/>evidence + Conventional Commit"]
    N1 -->|"REVIEW"| N2
    N3["Release Please<br/>version PR owns version assignment"]
    N2 -->|"RELEASE"| N3
```

</details>

[Standalone HTML diagram](diagrams/roadmap.html)
<!-- explanatory-diagram:end -->
