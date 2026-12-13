[Ana depo](../../README.md)

# `robo_market_search`

Robolink, Robotistan, Robo90, Direnç.net, Özdisan ve Motorobit için temel arama SDK'sı. Zorunlu bağımlılıklar `curl_cffi` ve `beautifulsoup4` paketleridir. AI ve web framework bağımlılıkları isteğe bağlı eklerde bulunur.

## Kullanım

```python
from robo_market_search import Client, search_provider

client = Client(use_cache=False)
products = client.search("ESP32", limit_per_store=3)
one_store = search_provider("robotistan", "ESP32", limit=3)
cart = client.cart_search(["ESP32", "DHT22"], quantities=[2, 1])
```

`Client`, `UnifiedSearchClient` sınıfının takma adıdır. Mağazalar her sorgu için paralel çalışır. `search_multiple` sorguları sırayla işler ve her sorgunun mağazalarını paralel tarar.

## Modüller

| Dizin | Kapsam |
| :--- | :--- |
| `robolink`, `robotistan`, `robo90`, `direncnet`, `ozdisan`, `motorobit` | Mağaza istemcileri |
| `providers` | `BaseStore`, yetenekler, kayıt defteri ve seçili entry-point yükleme |
| `shared` | Asıl veri modelleri, HTTP, önbellek, devre kesici, olaylar ve sağlık ölçümleri |
| `unified` | Paralel arama ve miktar/kargo dikkate alan sepet planlama |
| `search`, `cart`, `models` | İşlevsel arayüzler ve uyumluluk dışa aktarımları |
| `cli`, `mcp`, `bot` | İlgili ek bağımlılıkları gerektiren giriş noktaları |

## Sınırlar

Önbellek varsayılan olarak SQLite'tır; `ROBO_REDIS_URL` ve `[redis]` ile unified cache Redis kullanır. Sepet planı bulunan adaylara ve mağazanın bildirdiği stoğa bağlıdır; bölünmüş plan küresel optimum garantisi vermez. Hataları `on_error`, tamamlanan sonuçları `on_result` ile izleyebilirsiniz.

[SDK örnekleri](../../docs/sdk.md) · [Sağlayıcı kimlikleri](../../docs/providers.md) · [Eklenti sözleşmesi](../../docs/plugin-development.md)

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

Core has two mandatory dependencies. Optional CLI, MCP and bot modules require their matching extras.

![Core search SDK](../../docs/diagrams/package-search.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["SDK entry point<br/>Client / functional helpers"]
    N1["Built-in store clients<br/>BaseStore + six built-ins"]
    N0 -->|"DISPATCH"| N1
    N2["HTTP and response parsers<br/>curl_cffi + beautifulsoup4"]
    N1 -->|"FETCH"| N2
    N3["Shared result models<br/>Product / CartSearchResult"]
    N2 -->|"RETURN"| N3
```

</details>

[Bağımsız HTML diyagramı](../../docs/diagrams/package-search.html)
<!-- explanatory-diagram:end -->
