# Product roadmap

This is a backlog, not a release schedule. Checked items describe implemented behavior; unchecked items are proposals. Release Please owns actual version assignment. See [CHANGELOG](../CHANGELOG.md) for release history.

## Current capabilities

The code contains six store clients, optional unified Redis caching, SQLite service caching, circuit breakers, quantity-aware cart planning, the seven-step agent, SSE BOM generation, a web/desktop interface, browser-local BOM/inventory workflows and server-side offer monitoring. Some proposed items below extend these existing capabilities rather than introducing them from scratch.

## Backlog

### P0. Doğruluk, BYOK ve önbellek sınırları

Aşağıdaki kapsam kod ve çevrimdışı regresyon testleriyle tamamlandı. Kanıtlar: [P0 regresyonları](../tests/test_p0_regressions.py), [sepet testleri](../tests/test_cart_optimization.py), [ajan API testleri](../tests/test_api/test_agent.py).

- [x] **Sepet miktar doğruluğu**. SDK, REST ve ajan BOM adetlerini ürün ve kargo hesabına taşır. Tekrarlı satırların adetleri korunur; aynı teklifin bildirilen stoğu ortak kullanılır. Ajan raporu birim fiyatı ve adetle çarpılmış satır tutarını ayırır.
- [x] **Sepette stok filtresi**. Stok dışı, ön sipariş ve doğrulanmamış teklifler satın alma planına alınmaz. Tam plan bulunamazsa ajan eski eşleşmelerden stoksuz veya kargosuz bir öneri üretmez; eksikleri bildirir.
- [x] **Stok kapsamını genişletme**. `stock_status`, `in_stock`, `out_of_stock`, `preorder` veya `unknown` olur. Sağlayıcı yanıtındaki açık durum metadatası ve Schema.org availability değerleri kullanılır; tanınmayan durumlar belirsiz kalır. API, önbellek ve arayüz bu ayrımı korur.
- [x] **REST BYOK güvenliği**. İstek anahtarları, sunucu varsayılanları ve iç içe bağlantı alanları istek kapsamındaki log maskelemesine girer. Doğrulama hataları ham girdiyi; JSON ve SSE sağlayıcı hataları ham istisnayı döndürmez. Paralel isteklerde redaksiyon bağlamları ayrılır ve iş bitiminde temizlenir. REST ajan aramaları disk önbelleği kullanmaz. Gerçek sağlayıcılara yönlendirilen özel URL'ler sunucuda yapılandırılmış olmalıdır; Ollama anahtarı host olarak yorumlanmaz.
- [x] **Optimizasyon API sözleşmesi**. Satır bazında parça ve pozitif adet alır; mağaza, kargo ve atanamayan satır dökümü döndürür. Tam plan yoksa REST toplamı ve öneri null olur. [REST sözleşmesi](api.md#3-post-apiv1optimize)
- [x] **Önbellek anahtarı doğruluğu**. SQLite ve Redis, `robo:v2` ad alanında kanonik SHA-256 anahtarı kullanır. Servis anahtarı normalize sorgu, limit, mağaza kümesi, eşanlamlı seçenekleri ve açılmış sorguları ayırır. `use_cache=false` okumayı ve yazmayı atlar; fiyat sıralaması önbellekten sonra uygulanır. Eski anahtarlar yeniden kullanılmaz.
- [x] **Asenkron ajan çalışması**. JSON analiz ve BOM işleri süreç başına dört worker ile sınırlıdır. Ek çağrılar sıraya girerken API sağlık isteğine yanıt verebilir. SSE yaşam döngüsü ve istemci kapanışında akış temizliği ayrıca test edilir.

#### Kabul koşulları

| Sınır | Doğrulanan davranış |
| :--- | :--- |
| Stok belirsizliği | Eksik metadata stok var kabul edilmez; explicit preorder, pozitif adet bulunsa bile sepete girmez. |
| Ajan adetleri | Aynı parça için 2 ve 3 adetlik satırlar ayrı hesaplanır; toplam ihtiyaç stoğu aşınca satın alma önerisi kaldırılır. |
| BYOK hataları | Sahte test anahtarı JSON/SSE yanıtında, doğrulama detayında ve standart log çıktısında görünmez. |
| İstek izolasyonu | Eşzamanlı iki farklı anahtar kendi bağlamında maskelenir; istek sonrasında bağlam boşalır. |
| Önbellek izolasyonu | Aynı sorguda farklı mağaza, limit veya eşanlamlı ayarı önceki isteğin sonuçlarını kullanmaz. |
| API seçenekleri | `use_cache=false` servise taşınır; sıralama önbellekteki listeyi değiştirmez. |

Bu kapanış REST istekleri, yerleşik sağlayıcıların ayrıştırdığı stok alanları ve mevcut arama seçenekleriyle sınırlıdır. CLI'nin açıkça kaydettiği düz metin kimlik bilgileri için [saklama davranışı](configuration.md#agent-cli-credentials) geçerlidir. Yeni mağaza alanları veya yeni sorgu filtreleri eklendiğinde ilgili stok eşlemesi, cache kapsamı ve testler de genişletilmelidir. Sepet çözümü adaylara dayalı sezgisel aramadır; küresel optimum çalışması P1'de kalır.

#### P1. Domain Model, Search Quality & Advanced Optimization
Foundational domain models, scraping stability, and mathematical optimization:
- [ ] **[P1] Canonical Component modeli**. *Domain*: Canonical representation of electronic parts across disparate vendors (package, footprint, specs).
- [ ] **[P1] Component / Offer ayrımı**. *Domain*: Decoupling abstract components from vendor-specific market offers (price, stock, URL, currency).
- [ ] **[P1] MPN matching**. *Search*: Manufacturer Part Number exact and fuzzy matching engine.
- [ ] **[P1] Teknik özellik normalizasyonu**. *Search*: Standardized unit normalization (resistance, capacitance, voltage ratings, tolerance).
- [ ] **[P1] Parametrik arama**. *Search*: Parametric search filters across component specifications (e.g., package, ratings).
- [ ] **[P1] Provider registry refactor**. *Core*: Extend dynamic registry discovery to explicit unified-client, API, functional-provider and UI mappings. BaseStore registration already exists.
- [ ] **[P1] Provider hata durumları**. *Core*: Extend the existing `RoboMarketError` hierarchy and provider telemetry to cover additional DOM drift and partial-response cases.
- [x] **[P1] Bounded concurrency**. *Core*: SDK senkron/asenkron aramaları, `search_provider` ve takip worker’ı aynı süreç içindeki mağaza başına iki arama slotunu paylaşır. Bekleyen işler slot aldıktan sonra devre kesiciyi kontrol eder; hata ve boş sonuçta slot serbest bırakılır. Kuyruk süresi mağaza gecikmesine katılmaz. [Regresyon testleri](../tests/test_provider_concurrency.py)
- [ ] **[P1] Scraper regression fixtures**. *Testing*: Offline HTML snapshot fixtures for comprehensive scraper regression test suites.
- [ ] **[P1] Kesin sepet optimizasyonu**. *Optimizer*: Exact mathematical optimization (Mixed-Integer Linear Programming) replacing pure heuristics for global minimum cost.
- [ ] **[P1] Stok adedi ve MOQ**. *Optimizer*: Extend existing stock-count constraints with Minimum Order Quantities (MOQ).
- [ ] **[P1] Bütçe kısıtlamaları**. *Optimizer*: Budget-constrained optimization prioritizing essential components and suggesting cost-effective tradeoffs.
- [ ] **[P1] Çoklu para birimi doğruluğu**. *Domain*: Real-time exchange rate normalization (USD/EUR/TRY) for international and foreign-indexed pricing.

##### İlk P1 dilimi: mağaza başına eşzamanlılık

Tamamlanma sınırı arama yürütmesidir: bir süreçte aynı mağaza için en fazla iki `run_provider_search` çağrısı çalışır. Mağazalar ayrı slot havuzları kullanır; bekleyen işler sonraki boş slotu alır. Bu bir saniye başına istek kotası değildir. Ayrı API worker’ları kendi havuzlarına sahiptir; doğrudan mağaza sınıfı çağrıları ve istemci kurucularının token hazırlığı bu ortak giriş noktasının dışındadır.

[Çevrimdışı testler](../tests/test_provider_concurrency.py), aynı mağazaya altı eşzamanlı çağrıda sınırı, farklı mağazaların bağımsızlığını, SDK/API girişlerinin ortak havuz kullanımını, hata sonrası slot iadesini, bekleme sonrası devre kontrolünü, tek half-open denemesini ve ölçümlerden kuyruk süresinin çıkarılmasını doğrular. Diğer P1 maddeleri açık kalır.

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
