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
- [ ] **[P3] TypeScript SDK**. *Integration*: Type-safe TypeScript/JavaScript client SDK generated from OpenAPI specs.
- [ ] **[P3] Çok amaçlı Pareto optimizer**. *Optimizer*: Multi-objective Pareto frontier solver balancing price, shipping speed, and package consolidation.
- [x] **[P3] Harici provider SDK**. Ayrı Python dağıtımlarında `robo_market_search.stores` entry point'i; import etmeden metadata keşfi, açık ad listesiyle yükleme, protokol/sözleşme kontrolü, atomik kayıt ve çakışma koruması. SDK/REST/CLI başlangıcında seçili yükleme; sync/async arama, kargo ve mevcut metadata akışlarıyla entegrasyon. [Geliştirme rehberi](plugin-development.md) · [Çevrimdışı örnek paket](../examples/store-plugin) · [Regresyonlar](../tests/test_store_plugins.py) · [Kurulu wheel kontrolü](../scripts/verify_store_plugin.py)

- [x] **Yerleşik sağlayıcıların ortak plugin sözleşmesi**. Altı mağaza çekirdek paket içinde korunur; dekoratör, özel registry ve harici yükleyici aynı sürüm/metadata/imza doğrulamasını kullanır. Ortak çevrimdışı parser/SDK sözleşmeleri, boş sorgu ve limit davranışı, Python 3.10–3.12 kurulu wheel doğrulaması. [Testler](../tests/test_store_contract.py)

##### P3 provider SDK sınırları

Yalnızca açıkça seçilen kurulu eklentiler çalışır. Eklentiler güvenilen Python kodudur; import yan etkileri sandbox içinde değildir ve geri alınamaz. Kısmi kayıt yapılmaz; aynı adla farklı sınıfın örtük olarak üzerine yazılması reddedilir. Factory/instance entry point'leri, uzaktan paket yükleme, hot-reload, process izolasyonu ve otomatik CLI bayrağı üretimi kapsam dışıdır. Python 3.10–3.12 CI işi çekirdek ve örnek eklenti wheel'lerini ayrı bir ortamda, checkout dışından doğrular. Bu çalışma yeni yerleşik veya uluslararası mağaza eklemez.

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
