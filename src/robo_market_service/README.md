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
| `component_alternatives.py` | Sınırlı parça kataloğu ve veri sayfası temelli karşılaştırma |

`SearchService(use_cache=True, cache_ttl_seconds=7200, max_retries=..., retry_delay_seconds=...)` servis davranışını yapılandırır. `ServiceCache` Redis kullanmaz. İç `UnifiedSearchClient` kendi önbellek altyapısını kullanır ve `ROBO_REDIS_URL` üzerinden Redis seçebilir. `use_cache=False` çevrimdışı çalıştırma anlamına gelmez; mağaza istekleri devam eder.

[Katman sınırları](../../docs/architecture.md) · [Önbellek ayarları](../../docs/configuration.md) · [SDK](../../docs/sdk.md)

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
