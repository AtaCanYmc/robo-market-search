# Product roadmap

This is a backlog, not a release schedule. Checked items describe implemented behavior; unchecked items are proposals. Release Please owns actual version assignment. See [CHANGELOG](../CHANGELOG.md) for release history.

## Current capabilities

The code contains six store clients, optional unified Redis caching, SQLite service caching, circuit breakers, quantity-aware cart planning, the seven-step agent, SSE BOM generation, a web/desktop interface, browser-local BOM/inventory workflows and server-side offer monitoring. Built-in stores and explicitly enabled external plugins share the same registration contract; the app consumes the runtime provider catalog. Some proposed items below extend these existing capabilities rather than introducing them from scratch.

## Ürün yönü

Hedef, bir elektronik projesinin hangi parçalarla, hangi maliyetle ve hangi eksik bilgilerle kurulabileceğini izlenebilir biçimde göstermek. Arama, tedarik planı, mühendislik kanıtı ve atölyedeki gerçek parça hareketleri aynı BOM sürümüne bağlanabilmeli.

Aşağıdaki vizyon maddeleri geliştirme önerileridir; kabul edilmiş sprint, sürüm veya teslim tarihi değildir. Mevcut özelliklerin sınırları uygulanmaya devam eder. Bir önerinin ilk dilimi, bağımlılıkları ve kabul koşulları netleştirilmeden geliştirmeye alınmaz.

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

Bu kapanış REST istekleri, yerleşik sağlayıcıların ayrıştırdığı stok alanları ve mevcut arama seçenekleriyle sınırlıdır. CLI'nin açıkça kaydettiği düz metin kimlik bilgileri için [saklama davranışı](configuration.md#agent-cli-credentials) geçerlidir. Yeni mağaza alanları veya yeni sorgu filtreleri eklendiğinde ilgili stok eşlemesi, cache kapsamı ve testler de genişletilmelidir. P0 sepet çözümünün kesin optimizasyonla genişletilmesi aşağıdaki P1 kapsamında tamamlandı.

#### P1. Parça modeli, arama ve kesin sepet çözümü

- [x] **Canonical Component modeli**. MPN, üretici, paket, footprint ve SI özellikleriyle mağazadan bağımsız kimlik; eksik kimlik tahmin edilmez.
- [x] **Component / Offer ayrımı**. `CanonicalComponent` ve `VendorOffer`; mevcut `Product` sözleşmesi ve `to_offer()` adaptörü korunur.
- [x] **MPN matching**. Tam kod token eşleşmesi ve açıkça seçilen fuzzy öneriler. Yerel SKU üretici kodu sayılmaz; fuzzy sonuç doğrulanmış alternatif olarak kullanılmaz.
- [x] **Teknik özellik normalizasyonu**. Açık direnç, kapasite, gerilim, akım ve tolerans değerlerini SI birimlerine çevirme; belirsiz değerleri boş bırakma.
- [x] **Parametrik arama**. SDK sync/async ve servis/REST aramalarında MPN, paket, stok, para birimi ve özellik aralıkları. Servis önbelleği filtreleri ayırır.
- [x] **Provider registry refactor**. SDK, fonksiyonel arama, REST sağlayıcı/sağlık/kargo listeleri, takip doğrulaması ve web mağaza filtreleri kayıtlı sınıfları keşfeder. `website`, `display_name`, `shipping` sağlayıcı metadatasıdır.
- [x] **Provider hata durumları**. `SchemaDriftError`, `PartialResponseError` ve sağlık yanıtında hata kategorisi. Geçerli kısmi satırlar korunur; bozuk yanıt sağlıklı sayılmaz.
- [x] **Bounded concurrency**. Senkron/asenkron SDK, doğrudan sağlayıcı araması ve takip worker’ı mağaza başına iki süreç içi slot paylaşır; bekleme sonrası devre kontrolü ve hatada slot iadesi testlidir. [Testler](../tests/test_provider_concurrency.py)
- [x] **Scraper regression fixtures**. Altı mağaza için temizlenmiş HTML/JSON sözleşme örnekleri; boş, bozuk ve kısmi yanıt regresyonları. [Fixture kapsamı](../tests/fixtures/stores/README.md)
- [x] **Kesin sepet optimizasyonu**. Kuruş bazlı branch-and-bound; alınan adaylar üzerinde kanıtlı optimum veya açık düğüm sınırı durumu. Ağır MILP bağımlılığı yerine standart kütüphane kullanılır.
- [x] **Stok adedi ve MOQ**. Aynı mağaza URL’sinin tekrarlı satırlarında ortak stok, asgari sipariş ve paket katı; istenen adet sessizce artırılmaz.
- [x] **Bütçe kısıtlamaları**. Zorunlu satırların tamamı korunur; bütçe içinde önce isteğe bağlı satır sayısı, sonra teslim toplamı optimize edilir. Atlanan satırlar ayrıca raporlanır.
- [x] **Çoklu para birimi doğruluğu**. Açık tarihli Decimal kur anlık görüntüsü, TCMB günlük XML’inden isteğe bağlı kur alma, `ForexSelling / Unit`, kuruş yuvarlama ve özgün fiyat/kur izleri. Kur alınması örtük değildir.

##### Kabul kanıtı ve sınırlar

[Domain ve filtre testleri](../tests/test_p1_domain.py), [bağımsız tüm-kombinasyon karşılaştırmalı çözücü testleri](../tests/test_p1_optimizer.py), [REST ve dinamik registry testleri](../tests/test_p1_api_registry.py), [altı mağaza ayrıştırıcı testleri](../tests/test_scraper_fixtures.py) ve [eşzamanlılık testleri](../tests/test_provider_concurrency.py) çevrimdışı çalışır.

`optimal` yalnızca alınan adayları, bildirilen stokları ve verilen kargo/kur kurallarını kapsar; mağazanın tüm kataloğunu veya sonradan değişen kasa fiyatını kapsamaz. Her satır tek teklife atanır. En fazla 50 satır ve varsayılan 100.000 global düğüm vardır; sınırda bulunan plan `feasible`, henüz plan bulunamaması `limit_reached` döner. Tek mağaza karşılaştırmaları ayrıca sınırlı aramalar yapar. Metadata eksikliği elektriksel uyumluluk kanıtı değildir.

P1 modül kaydı korunur; kurulu harici paketlerin entry-point keşfi ve seçili yüklenmesi aşağıdaki P3 SDK kapsamında tamamlandı. Yeni CLI bayrağı üretimi yapılmaz. Eşzamanlılık sınırı süreç başınadır; saniye başına HTTP kotası değildir. Doğrudan mağaza sınıfı çağrıları ve kurucu token hazırlığı ortak arama kapısının dışındadır. Fixture’lar canlı mağaza erişim kanıtı değildir. [SDK sözleşmesi](sdk.md) · [REST sözleşmesi](api.md#bounded-exact-cart-contract)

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
- [x] **[P2] Agent checkpoint**. SDK/CLI’de sürümlü, atomik ve kilitli yerel planlama kaydı. Tamamlanan gereksinim, BOM ve uyumluluk adımlarından devam eder; mağaza araması ve sepet hesabı önbellek atlanarak tekrarlanır. Farklı proje/model/prompt/şema ve bozuk kayıtlar reddedilir. [Kullanım ve sınırlar](../src/robo_market_agent/README.md#kesilen-çalışmadan-devam-etme) · [Kesinti ve kayıt regresyonları](../tests/test_agent_checkpoints.py)
- [x] **[P2] Datasheet intelligence**. Metin ve PDF katmanı, taranmış sayfa OCR’ı, sayfa/satır/token kanıtı ve sınırlı ortogonal şema tel çıkarımı. Bağlantı önerileri açık kullanıcı incelemesiyle devreye aktarılır; belirsiz etiket, noktasız kesişim, eksik elektrik verisi ve desteklenmeyen görseller otomatik onaylanmaz. [SDK ve sınırlar](sdk.md#pdf-ocr-and-schematic-images) · [PDF/OCR testleri](../tests/test_document_inputs.py) · [Şema testleri](../tests/test_schematic_extraction.py)
- [x] **[P2] Deterministik uyumluluk motoru**. Açık DC bağlantıları için besleme, pin yönü, lojik HIGH/LOW, giriş gerilim zarfı ve toplam çıkış akımı kuralları. Eksik veri unknown, hata incompatible döner; SDK ajanı kural hatasını LLM sonucuyla bastıramaz. [Testler](../tests/test_circuit_rules.py) · [REST](api.md#deterministic-engineering-endpoints)
- [x] **[P2] Veri sayfası temelli sınırlı alternatif kataloğu**. Belirli 74HC595 ve 74HC14 varyantlarını karşılaştırma ve seçilen alternatifi sepete uygulama.
- [x] **[P2] Bileşen alternatif kapsamını genişletme**. 74HC00 NAND ve 74HC04 inverter için TI/Nexperia SOIC-14 ve TSSOP-14 varyantları, ambalaj alias’ları ve mevcut doğrulanmış teklif/sepet akışına entegrasyon. Aile/paket/HC-HCT ayrımı korunur. [Kaynaklar](../src/robo_market_service/README.md#mühendislik-verisi-ve-kaynaklar)

##### P2 geliştirme durumu

Checkpoint dilimi SDK ve CLI için tamamlandı. JSON/SSE sunucu işlerini kalıcı olarak sürdürme bu sözleşmeye dahil değildir. Kural motoru ve katalog genişletmesi tamamlandı. PDF/OCR ve ortogonal görsel bağlantı çıkarımı da tanımlı sınırlarıyla tamamlandı. Bu kapanış; genel sembol tanıma, eğik/el çizimi şemalar, OCR hatalarının otomatik düzeltilmesi veya koşullu elektrik tablolarının otomatik garanti verisine dönüştürülmesi anlamına gelmez. [Metin çıkarımı testleri](../tests/test_datasheet_extraction.py) · [API/katalog entegrasyonu](../tests/test_engineering_api.py)

#### P3. Extended Platforms & Advanced Solvers
Cross-platform SDKs, provider extensibility, and multi-objective solvers:
- [x] **[P3] TypeScript SDK**. OpenAPI'den üretilen 28 işlem için tipler ve ESM HTTP istemcisi; plugin kimlikleri, BYOK/takip başlıkları, iptal, hata zarfı, 204 ve ham SSE desteği. İzole schema/type drift kontrolü, gerçek FastAPI fixture entegrasyonu ve checkout dışında npm tarball doğrulaması; Node.js 22/24 CI. İlk paket yerel/özel dağıtımdır, npm yayını yapılmadı. Tipli SSE event parser'ı ve React adaptörünün taşınması bu kapanışa dahil değildir. [SDK ve kullanım](../sdks/typescript/README.md) · [Sözleşme testleri](../tests/test_openapi_contract.py)
- [ ] **[P3] Çok amaçlı Pareto optimizer**. *Optimizer*: Multi-objective Pareto frontier solver balancing price, shipping speed, and package consolidation.
- [x] **[P3] Harici provider SDK**. Ayrı Python dağıtımlarında `robo_market_search.stores` entry point'i; import etmeden metadata keşfi, açık ad listesiyle yükleme, protokol/sözleşme kontrolü, atomik kayıt ve çakışma koruması. SDK/REST/CLI başlangıcında seçili yükleme; sync/async arama, kargo ve mevcut metadata akışlarıyla entegrasyon. [Geliştirme rehberi](plugin-development.md) · [Çevrimdışı örnek paket](../examples/store-plugin) · [Regresyonlar](../tests/test_store_plugins.py) · [Kurulu wheel kontrolü](../scripts/verify_store_plugin.py)

- [x] **Yerleşik sağlayıcıların ortak plugin sözleşmesi**. Altı mağaza çekirdek paket içinde korunur; dekoratör, özel registry ve harici yükleyici aynı sürüm/metadata/imza doğrulamasını kullanır. Ortak çevrimdışı parser/SDK sözleşmeleri, boş sorgu ve limit davranışı, Python 3.10–3.12 kurulu wheel doğrulaması. [Testler](../tests/test_store_contract.py)
- [x] **Uygulamada plugin entegrasyonu ve native doğrulama**. Ortak sağlayıcı kataloğu; arama, ürün kartları, tablo, kargo ayarları ve sağlık ekranına taşındı. Seçili pluginleri sidecar'a paketleme, native başlangıç yolu ve çıkışta süreç grubu temizliği tamamlandı. macOS ARM64 üzerinde plugin açık/kapalı yeniden açılış, arama ve sepet hesabı doğrulandı. Windows/Linux native plugin testi ve Apple notarization bu kapanışa dahil değildir. [Native test kaydı](reports/native-plugin-verification.md) · [Uygulama rehberi](../app/README.md#mağaza-eklentileri)

##### P3 provider SDK sınırları

Yalnızca açıkça seçilen kurulu eklentiler çalışır. Eklentiler güvenilen Python kodudur; import yan etkileri sandbox içinde değildir ve geri alınamaz. Kısmi kayıt yapılmaz; aynı adla farklı sınıfın örtük olarak üzerine yazılması reddedilir. Factory/instance entry point'leri, uzaktan paket yükleme, hot-reload, process izolasyonu ve otomatik CLI bayrağı üretimi mevcut SDK kapsamında değildir. Python 3.10–3.12 CI işi çekirdek ve örnek eklenti wheel'lerini ayrı bir ortamda, checkout dışından doğrular. Bu çalışma yeni yerleşik veya uluslararası mağaza eklemez. Aşağıdaki V3.1 önerisi mevcut pluginlere izolasyon sağlamaz.

#### P4. Platform dayanıklılığı, ortak veri sözleşmesi ve ürünleşme

Çekirdek kütüphaneyi ve REST katmanını çoklu worker dağıtımlarına, ortak `bomTR` veri sözleşmesine ve uzun vadeli tedarik zekâsına hazırlayan öneriler:

**P0 — Temel dayanıklılık ve ortak sözleşme**

- [x] **[RM-01] Kalıcı provider health**. Süreç içi son-100-olay bellek penceresi SQLite (`ROBO_HEALTH_DB_PATH`) veya Redis (`ROBO_REDIS_URL`) kalıcılığına taşındı; başarısızlık türleri (`schema_drift`, `partial_response`, `timeout`, `rate_limit`, `forbidden`, `network`, `parsing`, `unknown`) ayrı `error_counts` sayaçlarıyla restart sonrasında korunur. [Testler](../tests/test_provider_health.py)
- [x] **[RM-02] Component Matching Engine**. `CanonicalComponent`/`VendorOffer` ve MPN eşleştirmesi `ComponentMatch` (`component_id`, `offer_id`, `confidence`, `match_type`: `exact` / `probable` / `ambiguous` / `different`, `evidence`, `requires_review`) ve `evaluate_component_match` ile genişletildi; yalnızca başlık benzerliğiyle otomatik eşleştirme yapılmaz. [Testler](../tests/test_component_matching.py)
- [x] **[RM-03] Dağıtık oran sınırlayıcı ve eşzamanlılık kontrolü**. Tek süreçte mağaza başına 2 slot (`LocalProviderAdmission`) korunurken çoklu worker dağıtımları için otomatik lease süreli `RedisProviderAdmission` eklendi. [Testler](../tests/test_provider_concurrency.py)
- [x] **[RM-04] Ortak fiyat gözlem API'si (`Offer` / `PriceObservation`)**. Sunucu SQLite watchlist altyapısı `GET /api/v1/watchlist/canonical-offers` ve `GET/POST /api/v1/watchlist/offers/{offer_id}/observations` uç noktalarıyla `bomTR` ve diğer istemcilere açıldı; güncel teklif ile geçmiş gözlem ayrımı korunur. [Testler](../tests/test_api/test_watchlist.py)
- [x] **Sorgu seviyesinde paralellik (`SearchService.search_concurrent`)**. Benzersiz sorgular sınırlı `ThreadPoolExecutor` ile paralel yürütülür, girdi sırası korunur ve mağaza başına eşzamanlılık sınırı aşılmaz. [Testler](../tests/test_search_service.py)
- [x] **CLI kimlik bilgisi güvenliği**. `robo-agent` CLI anahtarları OS credential store (`keyring` / macOS Keychain; `0600` uyarılı fallback) içine yazılır ve eski düz metin `config.json` anahtarları otomatik taşınır. [Testler](../tests/test_agent_cli_credentials.py)
- [x] **Kur ve çözücü kapsamı görünürlüğü**. `Product` ve `CartSearchResult` çıktıları kur kaynağı/yöntemi (`exchange_rate_info`), aranan mağaza listesi (`searched_stores`), satır bazlı aday sayıları (`candidate_counts`) ve `scope_note` bilgisini raporlar. [Testler](../tests/test_p1_optimizer.py)
- [x] **Yapılandırma ve veri otoritesi tutarlılığı**. `pyproject.toml` içindeki Ruff `target-version = "py310"` ile `requires-python >= 3.10` hizalandı ve kalıcı veri otoritesi matrisi [mimari belgesine](architecture.md#persistent-data-authority) eklendi.

**P1 — Tedarik zekâsı ve revizyon analizi**

- [x] **[RM-05] Tedarikçi güvenilirlik puanı (`Supplier Reliability Score`)**. Kalıcı provider health, şema kararlılığı, devre kesici durumu ve gecikme metriklerinden türetilen 0–100 güvenilirlik puanı (`GET /api/v1/providers/reliability`). [Testler](../tests/test_supplier_reliability.py)
- [x] **[RM-06] Sunucu/API BOM sürüm farkı (`BOM Version Diff`)**. Sıradan bağımsız, EDA referans kimliklerini koruyan revizyon karşılaştırma servisi ve `POST /api/v1/bom/diff` uç noktası. [Testler](../tests/test_bom_diff.py)
- [x] **[RM-07] Tedarik ve maliyet analitiği (`Procurement Analytics`)**. Mağaza bazlı harcama dağılımı, kargo payı ve tek-kaynak/stok risk raporları (`POST /api/v1/analytics/procurement`). [Testler](../tests/test_procurement_analytics.py)
- [x] **Datasheet parça çıkarımı entegrasyonu**. Doğrulanmış PDF/metin datasheet çıkarımı `canonical_component_from_datasheet` / `match_datasheet_offers` ve `POST /api/v1/datasheets/match` ile `Component Matching Engine` aday doğrulama hattına bağlandı. [Testler](../tests/test_datasheet_extraction.py)

**P2 — Çok kullanıcılı platform ve ürünleşme**

- [x] **[RM-08] Çok kullanıcılı API kimlik doğrulama ve çalışma alanı (`Multi-user Workspace & Auth`)**. SQLite tabanlı çalışma alanı, üye rolleri (`owner`/`admin`/`member`/`viewer`), SHA-256 hash'li API anahtarları ve iptal akışı (`/api/v1/workspaces/*`). [Testler](../tests/test_api/test_workspaces.py)
- [x] **[RM-09] API kullanım ölçümü ve kota (`API Usage Metering`)**. İstek bazlı kullanım kaydı, dakikalık oran sınırı ve aylık kota uygulaması (`429`, `Retry-After`, `X-RateLimit-Remaining`, `X-Quota-Remaining`) ve `GET /api/v1/workspaces/{id}/usage`. [Testler](../tests/test_api/test_usage_metering.py)
- [x] **[RM-10] Tedarik tahmini (`Procurement Forecasting`)**. Gözlenen fiyat ve stok geçmişinden deterministik fiyat eğilimi, volatilite ve stoksuz kalma olasılığı tahmini (`POST /api/v1/analytics/forecast`, `GET /api/v1/watchlist/offers/{id}/forecast`). [Testler](../tests/test_procurement_forecasting.py)

##### Ekosistem uyumu (`robo-market-search` ↔ `bomTR`)

`robo-market-search` (sunucu tarafı arama, eşleştirme, sepet çözücü, fiyat geçmişi ve AI ajan) ile `bomTR` (Chrome Manifest V3 DOM yakalama ve yerel-öncelikli BOM çalışma alanı) ayrı depolar olarak kalır ve ortak OpenAPI + kanonik `Component` / `Offer` / `PriceObservation` sözleşmesi üzerinden birleşir. Mağaza kimlikleri merkezi olarak standartlaştırılır (`Özdisan` yalnızca `robo-market-search` tarafında, `Robot Sepeti` yalnızca `bomTR` tarafında yer alır; ortak mağazalar aynı kimliği paylaşır). Fiyat ve stok geçmişi tek kaynak olarak sunucu SQLite altyapısında toplanır.

#### P5. SDK paralelliği, paketleme olgunluğu ve ürün deneyimi

- [x] **Çekirdek paralel toplu arama (`search_multiple` / `search_many_async`)**. `UnifiedSearchClient.search_multiple`, `UnifiedSearchClient.search_many_async` ve `robo_market_search.search.api.search_multiple` için kontrollü eşzamanlılık, tekrarlı sorgu tekilleştirme, zaman aşımı ve kısmi sonuç koruması. [Testler](../tests/test_search_library.py)
- [x] **Paketleme, Docker profili ve topluluk standartları**. [pyproject.toml](../pyproject.toml) 6 mağaza metadata/keyword güncellemesi, tek profilli [docker-compose.yml](../docker-compose.yml) (`--profile web`), [SUPPORT.md](../SUPPORT.md), [CITATION.cff](../CITATION.cff) ve [.github/CODEOWNERS](../.github/CODEOWNERS).
- [x] **Universal Component Search & fiyat anomali tespiti**. Doğal dil teknik sorgularının (`"10k resistor 0603 1% 5V"`) otomatik `SearchFilters` dönüşümü (`parse_universal_query`, `POST /api/v1/analytics/parse-query`) ve gözlem geçmişinde anormal fiyat sıçramalarının işaretlenmesi (`detect_price_anomalies`, `POST /api/v1/analytics/anomalies`). [Testler](../tests/test_universal_search_and_anomalies.py)
- [x] **Excel (`.xlsx`) BOM içe/dışa aktarımı**. Sıfır ek bağımlılıklı OOXML `.xlsx` BOM dışa/içe aktarım servisi (`export_bom_xlsx` / `import_bom_xlsx`) ve `POST /api/v1/bom/export/xlsx`, `POST /api/v1/bom/import/xlsx` uç noktaları. [Testler](../tests/test_bom_excel.py)
- [x] **Web/Tauri arayüzüne P0–P2 yeteneklerinin bağlanması**. [ProviderHealthTab.tsx](../app/frontend/src/components/ProviderHealthTab.tsx) içinde mağaza güvenilirlik puanı ve `error_counts` dökümü ile [api.ts](../app/frontend/src/services/api.ts) üzerinde `providerReliability`, `listWorkspaces` ve `watchApi.forecast` istemci bağlamları tamamlandı.

## Yeni vizyon önerileri

V1–V3 tematik gruplardır; mevcut P0–P3 önceliklerinin yerine geçen bir sürüm sırası değildir. Tüm maddeler henüz uygulanmamıştır. Tamamlanan TypeScript SDK ve önerilen Pareto optimizer P3 altında izlenir.

### V1. Kanıtlanabilir ve dayanıklı tedarik

- [ ] **[V1.1] Teklif ve karar kanıt paketi**. Bir BOM planını; kullanılan teklifler, gözlem zamanı, sağlayıcı sürümü, stok doğrulaması, kargo kuralları ve kur anlık görüntüsüyle dışa aktarma. İlk dilim, sürümlü JSON kaydı ve kaydedilen adaylar üzerinde ağ erişimi olmadan tekrar hesaplamadır. Kabul: aynı kayıt aynı kuruş toplamını üretir; eksik veya eski veri açıkça gösterilir. Kayıt, sonraki kasa fiyatı veya stok garantisi sayılmaz. Mevcut fiyat geçmişinden farkı, kararın tüm girdilerini aynı plana bağlamasıdır.

- [ ] **[V1.2] Tedarik değişikliklerine dayanıklı BOM**. Bir mağazanın stoğu tükenirse hangi satırların etkileneceğini ve geçerli alternatif planları gösterme. İlk dilim, V1.1 kaydında bir teklifin kaldırılması veya adet/fiyatının kullanıcı tarafından değiştirilmesiyle senaryo karşılaştırmasıdır. Kabul: stok, MOQ, paket katı ve bütçe kuralları her senaryoda korunur; etkilenen satırlar ve maliyet farkı açıklanır. Önerilen alternatifler elektriksel eşdeğerlik olarak sunulmaz. Çok amaçlı plan sıralaması P3 Pareto çalışmasına bağlanır.

- [ ] **[V1.3] Sağlayıcı değişiklikleri için bakım asistanı**. Şema değişikliği yaşayan bir sağlayıcıyı, bozulmayı yeniden üreten küçük bir fixture ve sözleşme farkıyla incelemeye hazırlama. İlk dilim; açıkça başlatılan tanılama, temizlenmiş örnek yanıt ve çevrimdışı replay raporudur. Kabul: bozuk yanıt başarı sayılmaz; kimlik bilgileri ve oturum verileri kayda girmez; önerilen parser değişikliği test ve insan incelemesi olmadan uygulanmaz. Mevcut sağlık paneli ve fixture testlerini kullanır; kendi kendine üretime kod yayımlamaz.

### V2. Yaşayan proje ve atölye planı

- [ ] **[V2.1] BOM ve EDA proje grafiği**. Şemadaki referansları, kanonik parçaları, satın alma satırlarını ve BOM sürümlerini ilişkilendirme. İlk dilim, mevcut KiCad içe aktarımını referans bazlı sürüm farkıyla genişletmek; aynı MPN'li farklı referansları ve paket değişikliklerini korumaktır. Kabul: yeniden sıralama gereksiz satın alma oluşturmaz; silinen/değişen referanslar görünür; eşleştirme belirsizse kullanıcıya sorulur. Şemaya geri yazma ve çift yönlü senkronizasyon ayrı bir prototiple değerlendirilir.

- [ ] **[V2.2] Proje hazırlık ve teslim tarihi planı**. Eldeki stok, açık siparişler, eksik parçalar ve teslim süresi kanıtıyla projenin kurulmaya hazır olup olmadığını gösterme. İlk dilim, tek bir BOM sürümüne stok rezervasyonu ve kullanıcı tarafından girilen teslim tarihlerini bağlamaktır. Kabul: aynı fiziksel adet iki projeye birden ayrılmaz; kısmi teslimat hazırlık durumunu günceller; tarihi bilinmeyen tedarik için tahmini gün uydurulmaz. V2.1 kimlik eşlemesi ve mevcut envanter/teslimat akışına dayanır.

- [ ] **[V2.3] İhtiyaca göre yeniden tedarik önerileri**. Kritik stok seviyesini, projelere ayrılmış adetleri ve beklenen teslimatları birlikte değerlendirerek alım listesi hazırlama. İlk dilim, açıkça tanımlanan eşikler için deterministik eksik adet hesabı ve öneriyi mevcut sepette açmadır. Kabul: açık sipariş iki kez sayılmaz; iade/iptal hesabı günceller; kullanıcı önerinin nedenini ve adet dökümünü görebilir. V2.2 rezervasyon verisi gerekir; sipariş veya ödeme kendiliğinden verilmez.

- [ ] **[V2.4] Paylaşılan, yerel çalışabilen proje alanı**. Küçük ekiplerin BOM revizyonlarını, rezervasyonları ve teslimatları aynı proje üzerinden izlemesi. İlk dilim, mevcut yerel projelerin içe/dışa aktarım sözleşmesi ve kimlik doğrulamalı, self-hosted paylaşım prototipidir. Kabul: iki kullanıcının çakışan değişikliği sessizce üzerine yazılmaz; bağlantı kesilince yerel çalışma sürer; BYOK anahtarları proje paketine girmez. Mevcut tarayıcı kayıtları için taşıma yolu, yetkilendirme ve V2.2 rezervasyon tutarlılığı tasarlanmalıdır; bulut senkronizasyonu bugün mevcut değildir.

### V3. Mühendislik verisi ve geliştirici ekosistemi

- [ ] **[V3.1] İncelenebilir plugin kataloğu ve ayrı çalıştırıcı**. Sağlayıcı paketlerinin sürüm, kaynak, yetenek ve sözleşme testi sonuçlarını gösterme; aramayı ayrı bir süreçte çalıştıran prototip hazırlama. İlk dilim, yerel metadata kataloğu ve timeout/çökme durumunda ana uygulamayı koruyan sürümlü worker protokolüdür. Kabul: fixture araması, kısmi hata, sürüm uyumsuzluğu ve worker çökmesi test edilir; plugin yüklemek açık seçim gerektirir. Ayrı süreç tek başına sandbox sayılmaz; dosya/ağ yetkisi kısıtları ayrıca araştırılır. Otomatik paket kurma veya güvenli plugin sertifikası vaadi verilmez.

- [ ] **[V3.2] Kısıtlarla çalışan parça değişikliği asistanı**. Bir parçayı değiştirirken paket, pin eşlemesi, besleme ve lojik sınırları nedeniyle hangi devre bağlantılarının etkilendiğini açıklama. İlk dilim, mevcut doğrulanmış katalog ve deterministik kurallarla tek bir parça değişikliğinin etki raporudur. Kabul: her sonuç kaynak veri/kural kimliğine bağlıdır; eksik veri `unknown` kalır; LLM başarısız bir kuralı geçerli ilan edemez. V2.1 proje grafiği gerekir; genel devre doğrulaması veya otomatik güvenlik onayı kapsam dışıdır.

- [ ] **[V3.3] Atölye testlerinden geri besleme**. Montaj, ölçüm ve hata kayıtlarını BOM sürümüne, kullanılan parça varyantına ve varsa lot bilgisine bağlama. İlk dilim; manuel test adımları, beklenen/ölçülen değer, birim, cihaz referansı ve kanıt dosyası içeren yerel test defteridir. Kabul: yapılmamış test başarı olarak görünmez; değişen BOM revizyonu önceki ölçümleri otomatik devralmaz; kullanıcı gözlemi üretici verisinden ayrı gösterilir. V2.1 ve V3.2 üzerine kurulabilir; tek bir atölye ölçümü genel ürün sertifikasyonu sayılmaz.

### Önerilen başlama sırası ve başarı ölçümü

İlk değerlendirme sırası V1.1 → V1.3 → V1.2 olmalı: tekrar üretilebilir karar kaydı ve çalışan sağlayıcılar, daha ileri önerilerin veri temelidir. Sonraki büyük ürün dilimi V2.1 → V2.2; rezervasyon ve proje hazırlığı doğrulanınca V2.3 ele alınabilir. V2.4 ile V3 çalışmalarının her biri ayrı mimari öneri ve küçük prototip gerektirir. Bu sıra geliştirme taahhüdü değildir.

| Sonuç | Ölçüm yaklaşımı |
| :--- | :--- |
| Kararların yeniden üretilebilmesi | Kaydedilen planın çevrimdışı tekrar hesabı ve açıklanamayan toplam farkları |
| Tedarik değişikliğinin anlaşılması | Bozulan senaryoda doğru işaretlenen satırlar ve kısıtları ihlal etmeyen alternatifler |
| Envanterin tutarlı kullanılması | Eşzamanlı projelerde çift rezervasyon ve teslimatın iki kez işlenmesi regresyonları |
| Plugin arızalarının sınırlanması | Timeout/çökme testlerinde ana uygulamanın yanıt vermeye devam etmesi |
| Mühendislik belirsizliğinin korunması | Kaynaksız doğrulama ve eksik verinin yanlışlıkla başarılı sayıldığı test vakaları |

Sayısal ürün hedefleri için önce başlangıç verisi toplanmalı; bu öneriler kullanıcı sayısı, maliyet tasarrufu veya doğruluk yüzdesi iddiası içermez. Çekirdek katman AI/framework bağımlılığı almamalı; servis katmanı AI'dan bağımsız kalmalı. Yerel kullanım, açık dışa aktarım ve mevcut SDK sözleşmelerine uyumluluk her ilk dilimde korunmalı.

---

## Uzun vadede değerlendirilebilecek fikirler

Aşağıdaki fikirler için şu anda geliştirme planı veya takvim bulunmuyor.

- **Uluslararası sağlayıcılar**. Mouser, DigiKey, LCSC ve Farnell gibi küresel elektronik distribütörleriyle entegrasyon, ileride ihtiyaç oluşursa yeniden değerlendirilebilir.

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
