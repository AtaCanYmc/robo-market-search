[Ana depo](../../README.md)

# `robo_market_api`

SDK, servis ve ajan işlevlerini FastAPI ile HTTP'ye açar. Web arayüzü ayrı bir Vite uygulamasıdır; bu paket SPA sunmaz.

## Başlatma

```bash
pip install "robo-market-search[api]"
robo-api
```

Ajan işlevleri için `pip install "robo-market-search[api,agent]"` kullanın. Swagger `/docs`, ReDoc `/redoc`, şema `/openapi.json`, sağlık kontrolü `/health` adresindedir.

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"ESP32","limit":3}'
```

## Paket yapısı

| Konum | İşlev |
| :--- | :--- |
| `app/main.py` | `create_app`, lifespan, middleware ve `cli_main` |
| `app/api/v1` | Sağlık, arama, sağlayıcı, optimizasyon, ajan, alternatif ve takip rotaları |
| `app/core` | Ayarlar, hata işleme ve günlükleme |
| `app/models` | İstek ve yanıt şemaları |
| `app/services` | Arama/ajan adaptörleri, SQLite takip listesi ve bildirim teslimatı |
| `app/dependencies` | Servis bağımlılıkları |

## İşletim sınırları

Ayarlar ortamı ve varsa çalışma dizinindeki `.env` dosyasını okur. JSON ajan çağrıları süreç başına dört eşzamanlı worker ile sınırlıdır; SSE ayrı akış kullanır. BYOK LLM bağlantısını yapılandırır, tüm API için kullanıcı kimlik doğrulaması sağlamaz. Takip listeleri `X-Watch-Key` ile adreslenir ve sunucu SQLite dosyasında tutulur.

CORS varsayılanı `["*"]` değeridir. Uzak dağıtımda kullanılacak origin listesini ayarlayın. `/health` yalnızca API sürecini denetler; mağazaların erişilebilirliğini doğrulamaz.

[REST sözleşmesi](../../docs/api.md) · [Ayarlar](../../docs/configuration.md) · [Bruno](../../bruno/README.md) · [Barındırma](../../docs/hosting.md)

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

The frontend is served separately. Watchlist storage is SQLite, while provider health is process-local.

![API adapters and services](../../docs/diagrams/package-api.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["FastAPI application<br/>create_app + versioned routers"]
    N1["Request schemas and options<br/>Pydantic + request-scoped BYOK"]
    N0 -->|"VALIDATE"| N1
    N2["Service adapters<br/>search / agent / watchlist"]
    N1 -->|"DELEGATE"| N2
    N3["HTTP responses<br/>JSON or BOM SSE"]
    N2 -->|"RESPOND"| N3
```

</details>

[Bağımsız HTML diyagramı](../../docs/diagrams/package-api.html)
<!-- explanatory-diagram:end -->
