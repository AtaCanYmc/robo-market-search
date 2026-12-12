[Ana depo](../../README.md)

# `robo_market_service`

AI içermeyen arama servis katmanı. Temel SDK üzerinden normalleştirme, eşanlamlı açılımı, yeniden deneme, tekilleştirme ve sıralama yapar.

## Kullanım

```python
from robo_market_service import SearchService, ServiceSearchRequest

service = SearchService(use_cache=False)
result = service.search_single(
    ServiceSearchRequest(
        query="solenoid valve",
        limit_per_store=3,
        expand_synonyms=True,
    )
)
print(result.total_found, result.expanded_queries)
by_query = service.search_concurrent(["ESP32", "DHT22"], limit_per_store=3)
cart = service.cart_search(["ESP32", "DHT22"], limit_per_store=3)
```

## Sorumluluklar

| Modül | İşlev |
| :--- | :--- |
| `search_service.py` | `search_single`, `search_concurrent`, `cart_search`, yeniden deneme ve sıralama |
| `synonym.py` | `SynonymExpander` |
| `cache.py` | SQLite-only `ServiceCache`; varsayılan `search_cache.db` çalışma dizinindedir |
| `models.py` | `ServiceSearchRequest`, `ServiceSearchResult` |
| `component_alternatives.py` | 74HC595, 74HC14, 74HC00 ve 74HC04 için sınırlı, kaynaklı alternatif kataloğu |
| `circuit.py` | Açık DC netlist için besleme, pin, lojik seviye ve toplam çıkış akımı kuralları |
| `datasheets.py` | Metin/PDF alanlarının kaynak, sayfa ve satır kanıtlı çıkarımı |
| `documents.py`, `document_worker.py` | İsteğe bağlı PDFium metin/render işçisi ve yerel Tesseract OCR |
| `schematics.py` | Ortogonal tel takibi, OCR pin etiketleri ve açık inceleme sonrası net aktarımı |

`SearchService(use_cache=True, cache_ttl_seconds=7200, max_retries=..., retry_delay_seconds=...)` servis davranışını yapılandırır. `ServiceCache` Redis kullanmaz. İç `UnifiedSearchClient` kendi önbellek altyapısını kullanır ve `ROBO_REDIS_URL` üzerinden Redis seçebilir. `use_cache=False` çevrimdışı çalıştırma anlamına gelmez; mağaza istekleri devam eder.

[Katman sınırları](../../docs/architecture.md) · [Önbellek ayarları](../../docs/configuration.md) · [SDK](../../docs/sdk.md)

PDF ve görsel işlemleri için `pip install "robo-market-search[documents]"` ve OCR için yerel Tesseract gerekir. `[all]` Python bağımlılıklarını içerir. Şema çıktıları inceleme bekleyen önerilerdir. [Kurulum, örnekler ve sınırlar](../../docs/sdk.md#pdf-ocr-and-schematic-images)

## Mühendislik verisi ve kaynaklar

Kural motoru AI çağırmaz. Kullanıcı netlisti ve koşula bağlı garantili elektrik sınırlarını açıkça verir. Eksik bilgi `unknown`, çatışma `incompatible` döner. Metin çıkarıcı katalogla aynı üretici URL’sini bekler; hiçbir URL’yi indirmez ve çıkarılan veriyi kataloğa otomatik yazmaz. [SDK örnekleri ve sınırlar](../../docs/sdk.md#deterministic-circuit-checks)

Yeni katalog aileleri 74HC00 NAND ve 74HC04 inverterdir. Her ailede TI ve Nexperia SOIC-14/TSSOP-14 varyantları vardır. TI `DR` ve `PWR` ambalaj kodları ilgili `D` ve `PW` referanslarının alias’ıdır. HC/HCT, düz inverter/Schmitt inverter ve farklı paketler birbirine karıştırılmaz. Bu kapsam, genel amaçlı işlevsel alternatif keşfi değildir.

| Aile | Üretici kaynakları |
| --- | --- |
| 74HC00 | [TI SCLS181H](https://www.ti.com/lit/ds/symlink/sn74hc00.pdf), [Nexperia Rev. 11](https://assets.nexperia.com/documents/data-sheet/74HC_HCT00.pdf) |
| 74HC04 | [TI SCLS078H](https://www.ti.com/lit/ds/symlink/sn74hc04.pdf), [Nexperia Rev. 10](https://assets.nexperia.com/documents/data-sheet/74HC_HCT04.pdf) |

Testlerdeki elektrik limitleri sentetik kural örnekleridir; tasarım spesifikasyonu olarak kullanılmaz. Üretim kontrolünde gerçek sıcaklık, yük ve besleme koşullarına ait garanti değerleri verilmelidir.

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

ServiceCache is SQLite-only; the unified cache has its own optional Redis backend.

![AI-free search service](../../docs/diagrams/package-service.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["ServiceSearchRequest<br/>query + synonyms + provider options"]
    N1["SearchService<br/>normalize + optional expansion"]
    N0 -->|"NORMALIZE"| N1
    N2["Core search<br/>store calls + retry handling"]
    N1 -->|"QUERY"| N2
    N3["ServiceSearchResult<br/>deduplicated and ranked products"]
    N2 -->|"RANK"| N3
```

</details>

[Bağımsız HTML diyagramı](../../docs/diagrams/package-service.html)
<!-- explanatory-diagram:end -->
