<div align="center">
  <a href="https://atacanymc.com.tr/robo-market-search/">
    <img src=".github/screenshots/logo.svg" alt="Robo Market Search logosu" width="112" height="112" />
  </a>

  <h1>Robo Market Search</h1>

  <p><strong>Altı elektronik mağazasında tek arama, kargo dahil sepet planı.</strong><br />
  Robolink, Robotistan, Robo90, Direnç.net, Özdisan ve Motorobit için açık kaynak Python araçları.</p>

[![PyPI](https://img.shields.io/pypi/v/robo-market-search.svg)](https://pypi.org/project/robo-market-search/)
[![npm SDK](https://img.shields.io/npm/v/%40robo-market-search%2Fsdk.svg?label=npm%20SDK)](https://www.npmjs.com/package/@robo-market-search/sdk)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![CI](https://github.com/AtaCanYmc/robo-market-search/actions/workflows/test.yml/badge.svg)](https://github.com/AtaCanYmc/robo-market-search/actions/workflows/test.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

[Web sitesi](https://atacanymc.com.tr/robo-market-search/) | [Dokümantasyon](docs/README.md) | [Masaüstü indirmeleri](https://github.com/AtaCanYmc/robo-market-search/releases) | [Tanıtım videosu](https://youtu.be/zGbcepQuVU0)

</div>

![Altı mağazanın sonuçlarını tek tabloda gösteren arama ekranı](.github/screenshots/web_demo_example.png)

<sub>Ekrandaki ürün, fiyat ve stoklar örnek veridir.</sub>

Bir parçanın en ucuz olduğu mağaza, kargo eklenince en ucuz seçenek olmayabilir. Robo Market Search altı mağazayı paralel arar, fiyat ve stokları karşılaştırır, parça listeniz için tek mağazalı ve bölünmüş siparişleri kargo dahil hesaplar.

- **Arama:** Altı mağaza tek sorguda. Stok filtresi, JSON ve Markdown çıktısı.
- **Sepet:** Adet, stok, minimum sipariş, paket katı, kargo ve bütçe birlikte hesaplanır.
- **BOM:** CSV, TSV ve KiCad XML içe aktarılır, eldeki envanter düşülür, plan mağaza bazında CSV olarak iner.
- **Donanım ajanı:** Proje tanımından malzeme listesi ve uyumluluk raporu. İsteğe bağlıdır; kendi LLM anahtarınızı veya yerel Ollama'yı kullanır.

Arama ve sepet için LLM anahtarı gerekmez.

> **English:** Search six Turkish electronics stores in parallel and plan a shipping-inclusive cart from Python, the terminal, REST, MCP or a desktop app. Start with the [English guide](docs/getting-started.md).

## İçindekiler

- [Hızlı başlangıç](#hızlı-başlangıç)
- [Arayüzünü seç](#arayüzünü-seç)
- [Kullanım](#kullanım)
- [BOM ve satın alma](#bom-ve-satın-alma)
- [Mimari](#mimari)
- [Veriler nerede tutulur](#veriler-nerede-tutulur)
- [Sınırlar](#sınırlar)
- [Geliştirme ve katkı](#geliştirme-ve-katkı)
- [Lisans ve güvenlik](#lisans-ve-güvenlik)

## Hızlı başlangıç

Terminalden, Homebrew ile (macOS ve Linux):

```bash
brew install atacanymc/tap/robo-market-search
robo-search "ESP32" --limit 3
```

`pipx` ile (Python 3.10+):

```bash
pipx install "robo-market-search[cli]"
robo-search "ESP32" --limit 3
```

REST API'yi Docker ile, depoyu klonlamadan:

```bash
docker run -d --name robo-market-api -p 8000:8000 -v robo-data:/data ghcr.io/atacanymc/robo-market-search:latest
```

API belgeleri [localhost:8000/docs](http://localhost:8000/docs) adresinde açılır. İmaj `linux/amd64` ve `linux/arm64` destekler. `latest` değişebilen bir etikettir; tekrarlanabilir kurulumda sürüm etiketi veya digest sabitleyin. [İmajı güncelleme](docs/hosting.md#updating-the-ghcr-image)

![Robo Market Search CLI sürüm, arama ve sepet komutları](docs/demos/overview.gif)

## Arayüzünü seç

Tüm arayüzler aynı mağaza istemcilerini kullanır.

| Arayüz | Kurulum | Başlatma | Rehber |
| :--- | :--- | :--- | :--- |
| Python SDK | `pip install robo-market-search` | `from robo_market_search import Client` | [SDK](docs/sdk.md) |
| CLI | `pip install "robo-market-search[cli]"` | `robo-search` | [CLI](docs/cli.md) |
| REST API | `pip install "robo-market-search[api]"` | `robo-api` | [API](docs/api.md) |
| TypeScript SDK | `npm install @robo-market-search/sdk` | REST API gerekir | [TypeScript](sdks/typescript/README.md) |
| Donanım ajanı | `pip install "robo-market-search[agent]"` | `robo-agent` | [Ajan](src/robo_market_agent/README.md) |
| MCP sunucusu | `pip install "robo-market-search[mcp]"` | `robo-mcp` | [MCP](docs/mcp.md) |
| Telegram botu | `pip install "robo-market-search[bot]"` | `robo-bot` | [Telegram](docs/telegram.md) |
| Masaüstü ve web | [Sürüm paketleri](https://github.com/AtaCanYmc/robo-market-search/releases) veya Compose | `docker compose --profile web up -d` | [Uygulama](app/README.md) |

Beş konsol komutunu birlikte kurmak için `pipx install "robo-market-search[all]"` kullanın. Redis eki ayrıdır: `pip install "robo-market-search[redis]"`. [Tüm kurulum seçenekleri](docs/installation.md)

Compose profilleri depo kökünden çalışır:

```bash
git clone https://github.com/AtaCanYmc/robo-market-search.git
cd robo-market-search
docker compose --profile web up -d     # API :8000, web arayüzü :3000
docker compose --profile full up -d    # Redis, worker ve PostgreSQL dahil
```

## Kullanım

### Komut satırı

```bash
robo-search "ESP32-WROOM" --limit 3 --stock-only
robo-search "DHT22" --limit 2 --markdown
robo-search cart "ESP32" "DHT22" "Jumper" --limit 3
```

`--limit` mağaza başına aday sayısıdır. Sonuçlar varsayılan olarak fiyata göre sıralanır.

### Python SDK

```python
from robo_market_search import Client

client = Client()
for product in client.search("Arduino Uno R3", limit_per_store=3):
    print(product.store, product.name, product.price, product.currency)

cart = client.cart_search(["ESP32", "DHT22"], quantities=[2, 1])
label, total = cart.best_overall()
if label:
    print(label, total)
else:
    print("Tüm satırları karşılayan bir plan bulunamadı.")
```

Çekirdek paketin iki bağımlılığı vardır: `curl_cffi` ve `beautifulsoup4`.

### REST API

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"ESP32","limit":3}'
```

Yanıt `success`, `query`, `count` ve `products` alanlarını içerir. Ürün adı REST'te `title`, Python SDK'da `name` alanındadır. Hazır istekler için [Bruno koleksiyonu](bruno/README.md).

### Donanım ajanı

```bash
robo-agent run "ESP32 ile sıcaklık takip cihazı" --provider mock
```

Sağlayıcılar: OpenAI, Anthropic, Gemini, DeepSeek, Groq, Ollama ve mock. Mock harici LLM çağrısı yapmaz, ancak mağazaları arayabilir. AI çıktısını veri sayfalarıyla doğrulayın. [Anahtar ayarları](docs/configuration.md#agent-cli-credentials) | [Kesilen çalışmayı sürdürme](src/robo_market_agent/README.md#kesilen-çalışmadan-devam-etme)

### MCP istemcisi

```json
{
  "mcpServers": {
    "robo-market-search": {"command": "robo-mcp", "args": []}
  }
}
```

Komut istemcinin PATH'inde yoksa tam yolunu yazın. Kodlama ajanları için hazır skill paketleri `npx skills add AtaCanYmc/robo-market-search` ile kurulur. [Agent skilleri](docs/skills.md)

### Kendi mağazanı ekle

Mağaza eklentileri ayrı Python paketleridir. `BaseStore` sınıfından türetin, `robo_market_search.stores` entry point'iyle tanıtın ve `ROBO_STORE_PLUGINS=mystore` ile açıkça etkinleştirin. [Eklenti rehberi](docs/plugin-development.md) | [Çevrimdışı örnek paket](examples/store-plugin)

## BOM ve satın alma

1. CSV, TSV veya KiCad BOM XML dosyasını web arayüzüne aktarın.
2. Elinizdeki envanteri düşün; plan yalnızca eksik adetleri kapsar.
3. Karşılanamayan satır için alternatif parça seçin.
4. Mağaza bazında ürün bağlantılarını, adetleri ve kargoyu CSV olarak indirin.
5. Teslimat ve iadeleri kaydedin, tekliflerin fiyat ve stok değişimini izleyin.

`optimal` sonucu, bulunan adaylar içinde kanıtlanmış en düşük maliyetli plandır. Çözücü düğüm sınırına ulaşırsa bulduğu planı `feasible` olarak döndürür. [BOM rehberi](docs/bom-workflow.md) | [bom-sourcing ve bomTR](docs/integrations.md)

SDK ve REST ayrıca AI kullanmayan DC devre kuralı kontrolü ve PDF/OCR veri sayfası çıkarımı sunar. [Mühendislik sözleşmeleri](docs/sdk.md#deterministic-circuit-checks)

## Mimari

| Paket | Sorumluluk |
| :--- | :--- |
| [`robo_market_search`](src/robo_market_search/README.md) | Mağaza istemcileri, paralel arama, devre kesici, önbellek ve sepet |
| [`robo_market_service`](src/robo_market_service/README.md) | Eşanlamlılar, tekilleştirme ve sıralama; AI içermez |
| [`robo_market_agent`](src/robo_market_agent/README.md) | Yedi adımlı BOM ve uyumluluk analizi, LLM sağlayıcıları |
| [`robo_market_api`](src/robo_market_api/README.md) | FastAPI, istek başına anahtar, SSE ve teklif takibi |

CLI, MCP ve Telegram doğrudan çekirdek SDK'yı çağırır. Web ve masaüstü uygulaması REST API'ye bağlanır. [Mimari ayrıntılar](docs/architecture.md)

<!-- explanatory-diagram:start -->

### Arama akışı

Arayüzler aynı mağaza verilerini kullanır; ajan ve servis katmanları kullanım yoluna göre devreye girer.

![Aramadan ürün ve sepet sonuçlarına veri akışı](docs/diagrams/readme-overview.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["Arayüz<br/>CLI / MCP / Telegram / REST"]
    N1["UnifiedSearchClient<br/>ThreadPoolExecutor + cache"]
    N0 -->|"QUERY"| N1
    N2["Altı mağaza<br/>Robolink / Robotistan / Robo90 + 3"]
    N1 -->|"SEARCH"| N2
    N3["Ürünler ve sepet<br/>Product / CartSearchResult"]
    N2 -->|"COMPARE"| N3
```

</details>

[Bağımsız HTML diyagramı](docs/diagrams/readme-overview.html)
<!-- explanatory-diagram:end -->

## Veriler nerede tutulur

| Veri | Konum |
| :--- | :--- |
| Arama önbelleği | Yerel SQLite; `ROBO_REDIS_URL` ve `[redis]` ile Redis |
| BOM, envanter ve teslimatlar | Tarayıcı profili; isteğe bağlı sunucu çalışma alanı (SQLite veya PostgreSQL) |
| Teklif takibi ve fiyat geçmişi | API sunucusundaki SQLite dosyası |
| Ajan CLI anahtarları | İşletim sistemi credential store'u; yoksa `0600` izinli dosya |

[Tüm ayarlar ve ortam değişkenleri](docs/configuration.md)

## Sınırlar

- Fiyat, stok ve kargo mağazadan okunan gözlemlerdir. Satın almadan önce mağazada doğrulayın.
- Mağazalar istekleri engelleyebilir veya sayfa yapısını değiştirebilir. Boş sonuç, parçanın bulunmadığını kanıtlamaz. [Sorun giderme](docs/troubleshooting.md)
- Sepet planı yalnızca aramanın döndürdüğü adayları değerlendirir.
- Proje mağazalardan bağımsızdır; satış veya ödeme yapmaz.

## Geliştirme ve katkı

```bash
python3 -m venv .venv
source .venv/bin/activate
make setup
make check
make test
```

Python testleri mock kullanır ve mağazalara bağlanmaz. Pre-commit hook'ları Python 3.11 gerektirir. Arayüz kontrolleri `app/frontend` içinde `npm ci`, `npm test` ve `npm run build` ile çalışır.

Commit'ler [Conventional Commits](CONTRIBUTING.md#commit-message-convention) biçimini izler; sürümleri ve `CHANGELOG.md` dosyasını Release Please yönetir. Başlamak için [katkı rehberi](CONTRIBUTING.md), [geliştirme ortamı](docs/development.md) ve [yol haritası](docs/roadmap.md).

Sepet optimizasyonu ve kargo hesaplamasına katkıları için [Sha-Dox](https://github.com/Sha-Dox)'a teşekkürler.

## Lisans ve güvenlik

[Apache-2.0](LICENSE). Güvenlik açıklarını [SECURITY.md](SECURITY.md) üzerinden özel olarak bildirin. Topluluk etkileşimleri [davranış kurallarına](CODE_OF_CONDUCT.md) tabidir. Yardım için [SUPPORT.md](SUPPORT.md).
