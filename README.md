<div align="center">
  <a href="https://github.com/AtaCanYmc/robo-market-search">
    <img src=".github/screenshots/logo.svg" alt="Robo Market Search logosu" width="140" height="140" />
  </a>

  <h1>Robo Market Search</h1>

  <p>Altı elektronik ve robotik mağazasında arama, BOM analizi ve kargo dahil sepet karşılaştırması.</p>

[![PyPI version](https://img.shields.io/pypi/v/robo-market-search.svg)](https://pypi.org/project/robo-market-search/)
[![PyPI downloads](https://img.shields.io/pypi/dm/robo-market-search.svg)](https://pypi.org/project/robo-market-search/)
[![npm SDK](https://img.shields.io/npm/v/%40robo-market-search%2Fsdk.svg?label=npm%20SDK&logo=npm&logoColor=white)](https://www.npmjs.com/package/@robo-market-search/sdk)
[![npm downloads](https://img.shields.io/npm/dm/%40robo-market-search%2Fsdk.svg?label=npm%20downloads)](https://www.npmjs.com/package/@robo-market-search/sdk)
[![Homebrew tap](https://img.shields.io/badge/brew-atacanymc%2Ftap-FBB040?logo=homebrew&logoColor=white)](https://github.com/AtaCanYmc/homebrew-tap)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Wiki](https://img.shields.io/badge/docs-GitHub%20Wiki-blue?logo=github)](https://github.com/AtaCanYmc/robo-market-search/wiki)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-4%20packs-7c3aed)](skills/README.md)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![CI](https://github.com/AtaCanYmc/robo-market-search/actions/workflows/test.yml/badge.svg)](https://github.com/AtaCanYmc/robo-market-search/actions/workflows/test.yml)
[![Release](https://github.com/AtaCanYmc/robo-market-search/actions/workflows/release-please.yml/badge.svg)](https://github.com/AtaCanYmc/robo-market-search/actions/workflows/release-please.yml)
[![GitHub stars](https://img.shields.io/github/stars/AtaCanYmc/robo-market-search.svg?style=flat)](https://github.com/AtaCanYmc/robo-market-search/stargazers)
[![Last commit](https://img.shields.io/github/last-commit/AtaCanYmc/robo-market-search.svg)](https://github.com/AtaCanYmc/robo-market-search/commits/main)
[![Contributor Covenant](https://img.shields.io/badge/Contributor%20Covenant-2.1-4baaaa.svg)](CODE_OF_CONDUCT.md)

</div>


Robolink, Robotistan, Robo90, Direnç.net, Özdisan ve Motorobit mağazalarını tek sorguyla arayın. Ürünleri fiyat ve stok bilgileriyle karşılaştırın, parça listeniz için kargo dahil satın alma planı oluşturun. Donanım projelerinden BOM çıkarmak için isteğe bağlı LLM ajanını kullanın.

Python SDK, CLI, REST API, MCP sunucusu, Telegram botu ve Tauri/React uygulaması aynı arama altyapısını kullanır. Temel arama için LLM anahtarı gerekmez. Fiyatlar TL cinsindedir.

## İçindekiler

- [Demo](#demo)
- [Hızlı başlangıç: Docker](#hızlı-başlangıç-docker)
- [Kurulum](#kurulum)
- [Kullanım](#kullanım)
- [BOM ve satın alma](#bom-ve-satın-alma)
- [Mimari](#mimari)
- [Yapılandırma ve verilerin konumu](#yapılandırma-ve-verilerin-konumu)
- [Dokümantasyon](#dokümantasyon)
- [Geliştirme ve katkı](#geliştirme-ve-katkı)
- [Lisans ve güvenlik](#lisans-ve-güvenlik)

## Demo

CLI sürüm bilgisini, arama seçeneklerini ve sepet komutlarını gösteren VHS kaydı:

![Robo Market Search CLI tanıtımı](docs/demos/overview.gif)

Bu kayıt çevrimdışı sürüm ve yardım komutlarını gösterir. Canlı arama, sepet ve ajan kayıtları için [VHS senaryoları ve kayıt rehberi](docs/demos/README.md) hazırdır. [Tanıtım videosu](https://youtu.be/zGbcepQuVU0).

## Hızlı başlangıç: Docker

Depoyu klonlamadan [GitHub Container Registry (GHCR) imajıyla](https://github.com/AtaCanYmc/robo-market-search/pkgs/container/robo-market-search) doğrudan çalıştırabilirsiniz. Docker yeterlidir; bilgisayarınıza Python kurmanız gerekmez. İmaj `linux/amd64` ve `linux/arm64` platformlarını destekler ve REST API'yi başlatır.

```bash
docker run -d --name robo-market-api -p 8000:8000 -v robo-data:/data ghcr.io/atacanymc/robo-market-search:latest
```

`latest` değişebilen bir etikettir. Tekrarlanabilir kurulum için paket sayfasındaki mevcut sürüm etiketini veya digest'i sabitleyin. `/data` için kullanılan `robo-data` volume'ü konteyner yenilendiğinde verileri korur. [İmajı güncelleme ve Compose kullanımı](docs/hosting.md#updating-the-ghcr-image).

Veya kaynaktan Docker Compose ile:

```bash
git clone https://github.com/AtaCanYmc/robo-market-search.git
cd robo-market-search
docker compose up --build -d
```

API, `http://localhost:8000` adresinde çalışır: [Swagger](http://localhost:8000/docs), [ReDoc](http://localhost:8000/redoc), [sağlık kontrolü](http://localhost:8000/health).

Web arayüzünü, Redis'i, arka plan worker'ını veya PostgreSQL'i de başlatmak için tek birleşik `docker-compose.yml` içindeki profilleri kullanın (`API_PORT` / `WEB_PORT` özelleştirilebilir):

```bash
docker compose --profile web up -d        # API + Web arayüzü
docker compose --profile worker up -d     # API + Redis + Watchlist worker
docker compose --profile full up -d       # API + Web + Redis + Worker + PostgreSQL
```

Arayüz `http://localhost:3000`, API `http://localhost:8000` adresindedir. [Uygulama rehberi](app/README.md)

## Kurulum

Python kurulumu için 3.10 veya üzeri gerekir. CI, Python 3.10, 3.11 ve 3.12 sürümlerini test eder.

### Homebrew

macOS veya Linux üzerinde [kişisel tap](https://github.com/AtaCanYmc/homebrew-tap) üzerinden CLI kurulumu:

```bash
brew install atacanymc/tap/robo-market-search
robo-search "ESP32" --limit 3
```

### pip ve pipx

Bir Python projesinde kullanacağınız paketleri sanal ortamınıza kurun. Yalnızca terminal araçları için `pipx` ayrı bir ortam oluşturur.

| İhtiyaç | Kurulum | Giriş noktası |
| :--- | :--- | :--- |
| Python SDK | `pip install robo-market-search` | `from robo_market_search import Client` |
| CLI | `pip install "robo-market-search[cli]"` | `robo-search` |
| REST API | `pip install "robo-market-search[api]"` | `robo-api` |
| Donanım ajanı | `pip install "robo-market-search[agent]"` | `robo-agent` |
| MCP | `pip install "robo-market-search[mcp]"` | `robo-mcp` |
| Telegram | `pip install "robo-market-search[bot]"` | `robo-bot` |
| Tüm arayüzler | `pipx install "robo-market-search[all]"` | Beş konsol komutu |
| Redis önbellek / sağlık / dağıtık kilit | `pip install "robo-market-search[redis]"` | `ROBO_REDIS_URL` |

`[all]`, Redis ekini içermez. Konsol komutları paketle kaydedilir; çalışmaları için ilgili ekin bağımlılıkları gerekir. Tüm arayüzleri projenizin Python ortamına kurmak için `pip install "robo-market-search[all]"` kullanın.

### Kurulum betiği ve sürüm dosyaları

Depodaki [install.sh](install.sh), `pipx` üzerinden `[all]` kurulumunu yapar:

```bash
curl -fsSL https://raw.githubusercontent.com/AtaCanYmc/robo-market-search/main/install.sh | bash
```

Masaüstü yükleyicileri ve bağımsız CLI dosyaları için ilgili sürümün [GitHub Releases](https://github.com/AtaCanYmc/robo-market-search/releases) sayfasına bakın. [Kurulum rehberi](docs/installation.md)

## Kullanım

### Komut satırı

```bash
robo-search "ESP32-WROOM" --limit 3 --stock-only
robo-search "DHT22" --limit 2 --markdown
robo-search cart "ESP32" "DHT22" "Jumper" --limit 3
```

Arama sonuçları varsayılan olarak fiyata göre sıralanır. `--limit`, mağaza başına aday sayısını belirler. Sepet komutu tek mağaza ve bölünmüş sipariş planlarını kargo dahil karşılaştırır. [CLI seçenekleri](docs/cli.md)

### Python SDK

```python
from robo_market_search import Client

client = Client(use_cache=False)
for product in client.search("Arduino Uno R3", limit_per_store=3):
    print(product.store, product.name, product.price, product.currency)

cart = client.cart_search(["ESP32", "DHT22"], quantities=[2, 1])
label, total = cart.best_overall()
if label:
    print(label, total)
else:
    print("Tüm satırları karşılayan bir plan bulunamadı.")
```

`Client`, `UnifiedSearchClient` sınıfının takma adıdır. Mağazalar her sorgu için paralel taranır. Stok ve fiyat, mağazanın döndürdüğü gözlemdir; satın almadan önce mağazada doğrulayın. Sepet çözümü bulunan adaylarla çalışır ve küresel en düşük maliyeti garanti etmez. [SDK rehberi](docs/sdk.md)

### Harici mağaza eklentileri

Topluluk sağlayıcıları ayrı Python paketlerinde `robo_market_search.stores` entry point'iyle tanımlanabilir. `discover_store_plugins()` yalnızca metadata okur; `load_store_plugins(["mystore"])` seçilen sınıfları doğrulayıp kaydeder. CLI/REST başlangıcında `ROBO_STORE_PLUGINS=mystore` açık seçimi de desteklenir. Kurulu eklentiler kendiliğinden etkinleşmez. [SDK sözleşmesi](docs/plugin-development.md) · [Çevrimdışı örnek paket](examples/store-plugin)

### REST API

`[api]` kurulumu sonrasında `robo-api` ile sunucuyu başlatın. Ayrı bir terminalden:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/api/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"ESP32","limit":3}'
```

Arama yanıtı `success`, `query`, `count` ve `products` alanlarını içerir. REST ürün adı `title`, Python SDK ürün adı `name` alanındadır. [API sözleşmesi](docs/api.md) · [Bruno koleksiyonu](bruno/README.md)

### Donanım ajanı

`[agent]` kurulumuyla proje tanımından gereksinim, BOM ve uyumluluk raporu oluşturabilirsiniz. Sağlayıcılar: OpenAI, Anthropic, Gemini, DeepSeek, Groq, Ollama ve mock.

```bash
robo-agent run "ESP32 ile sıcaklık takip cihazı" --provider mock
```

Mock sağlayıcı harici LLM çağrısı yapmaz; tam ajan çalışması yine mağazaları arayabilir. Kendi anahtarınızı kullanmak için [CLI ve BYOK ayarlarına](docs/configuration.md#agent-cli-credentials) bakın.

Ajanın kesilen planlamasını `--checkpoint proje.checkpoint.json --resume` ile sürdürebilirsiniz. İlk çalışmada yalnızca `--checkpoint` verin. [SDK/CLI checkpoint rehberi](src/robo_market_agent/README.md#kesilen-çalışmadan-devam-etme)

### Web ve masaüstü

React/Vite arayüzü tekli ve toplu arama, sepet, ajan, envanter, teklif takibi ve mağaza sağlığı ekranlarını içerir. Tauri masaüstü paketleri aynı arayüzü kullanır. [Çalıştırma ve derleme](app/README.md)

![Web ve masaüstü ürün arama ekranı](.github/screenshots/web_demo_example.png)

Güncel arayüzün bu kaydı örnek ürün, fiyat ve stok verileriyle alınmıştır; canlı mağaza veya AI çağrısı yapılmamıştır. [Açık/koyu tema, mobil görünüm ve ajan ekranları](app/README.md#ekran-görüntüleri-screenshots) · [Kayıtları yeniden üretme](docs/demos/README.md#uygulama-ekran-görüntüleri)

### MCP, Agent Skilleri ve Telegram

`[mcp]` kurulumundan sonra MCP istemcinize stdio sunucusunu ekleyin:

```json
{
  "mcpServers": {
    "robo-market-search": {"command": "robo-mcp", "args": []}
  }
}
```

İstemcinin PATH'inde komut yoksa çalıştırılabilir dosyanın tam yolunu kullanın. [MCP rehberi](docs/mcp.md)

Kodlama ajanları (Antigravity, Claude Code, Cursor, Codex vb.) için `skills/` klasöründe 4 hazır `SKILL.md` paketi bulunur: `robo-market-search`, `robo-market-cart-bom`, `robo-market-agent` ve `robo-market-store-plugin`. Kurulum ve kullanım için:

```bash
npx skills add AtaCanYmc/robo-market-search
```

Ayrıntılı yerel/küresel kurulum ve örnek istemler için [Agent Skilleri rehberine](docs/skills.md) bakın.

`[bot]` kurulumu sonrasında token'ı `TELEGRAM_BOT_TOKEN` ortam değişkeninde veya `--token` ile verip `robo-bot` başlatın. Telegram'da `/ara ESP32` gönderin. Bot long polling kullanır. [Telegram rehberi](docs/telegram.md)

## BOM ve satın alma

Sepet çözücüsü adet, stok, MOQ, paket katı, kargo ve isteğe bağlı satırlarla bütçeyi birlikte değerlendirir. `optimal` sonucu alınan adaylar içinde kanıtlanmış en iyi plandır; düğüm sınırında bulunan plan `feasible` döner. [SDK: filtreler, bütçe ve kur dönüşümü](docs/sdk.md#components-offers-and-technical-filters) · [REST sözleşmesi](docs/api.md#bounded-exact-cart-contract)


Web arayüzünde CSV, TSV ve KiCad BOM XML dosyalarını içe aktarın; elinizdeki envanteri düşüp eksik adetler için satın alma planı oluşturun. Önerilen planı ürün bağlantıları, adetler ve kargo toplamlarıyla mağaza bazında CSV olarak indirebilirsiniz.

BOM sürümleri, envanter, teslimatlar ve iadeler varsayılan olarak tarayıcı profilinde tutulur; isteğe bağlı olarak sunucu çalışma alanlarına (`/api/v1/workspaces/{id}/bom-projects`, `/inventory`, `/deliveries`, `/backup`, `/restore`) SQLite veya `ROBO_DATABASE_URL` ile PostgreSQL üzerinden senkronize edilebilir. Teklif takibi, fiyat/stok geçmişi ve bildirimler API sunucusundaki SQLite dosyasında saklanır. Genişletilebilir alternatif parça kataloğu (`ComponentCatalog`, `GET /api/v1/alternatives/catalog`, `ROBO_COMPONENT_CATALOG_PATH`) 74HC595, 74HC14, 74HC00, 74HC04, 74HC08, 74HC32, LM358, AMS1117/LM1117/LD1117 ve NE555 aileleriyle gelir ve dış JSON kataloglarıyla genişletilebilir.

[BOM’dan satın alma listesine](docs/bom-workflow.md) · [bom-sourcing ve bomTR entegrasyonları](docs/integrations.md)

Açık devre bağlantıları için AI içermeyen DC kural kontrolü, PDF/OCR veri sayfası çıkarımı ve ortogonal şema görsellerinden incelemeli bağlantı önerileri SDK ile REST üzerinden kullanılabilir. [Mühendislik sözleşmeleri](docs/sdk.md#deterministic-circuit-checks)

## Mimari

| Paket | Sorumluluk |
| :--- | :--- |
| [`robo_market_search`](src/robo_market_search/README.md) | Altı mağaza, paralel arama, HTTP, devre kesici, kalıcı sağlık, dağıtık slot, bileşen eşleştirme (`ComponentMatch`), önbellek ve sepet |
| [`robo_market_service`](src/robo_market_service/README.md) | AI içermeyen normalleştirme, eşanlamlılar, paralel çoklu sorgu, tekilleştirme ve sıralama |
| [`robo_market_agent`](src/robo_market_agent/README.md) | Yedi adımlı BOM ve uyumluluk analizi, takılabilir LLM sağlayıcıları, OS credential store |
| [`robo_market_api`](src/robo_market_api/README.md) | FastAPI istekleri, BYOK, SSE, teklif takibi ve kanonik `Offer`/`PriceObservation` uç noktaları |

Temel SDK yalnızca `curl_cffi` ve `beautifulsoup4` bağımlılıklarını ister. CLI, MCP ve bot doğrudan SDK'yı kullanır; web ve masaüstü REST API'ye bağlanır. Servis katmanı LLM içermez. [Mimari ayrıntılar](docs/architecture.md)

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

## Yapılandırma ve verilerin konumu

| Bileşen | Ayar ve saklama davranışı |
| :--- | :--- |
| SDK önbelleği | `use_cache` ve `cache_ttl_seconds` ile yönetilir. Varsayılan SQLite; `ROBO_REDIS_URL` ve `[redis]` ile Redis seçilir. |
| Servis önbelleği | `ServiceCache` SQLite kullanır; unified önbellekten ayrıdır. |
| REST API | Ortam değişkenlerini ve varsa çalışma dizinindeki `.env` dosyasını okur. Ajan varsayılanları `ROBO_AGENT_*` ve `OPENAI_*` ile belirlenir. |
| Ajan CLI | Sağlayıcı ortam anahtarlarını ve `~/.config/robo-market-agent/config.json` tercih dosyasını okur. Anahtarlar işletim sistemi credential store'unda (`keyring` / macOS Keychain; yoksa `0600` izinli yedek dosya) saklanır; eski düz metin `config.json` anahtarları otomatik taşınır. |
| BOM ve envanter | Tarayıcı profiline bağlı yerel kayıtlar. |
| Teklif takibi | Sunucu SQLite dosyasında teklifler, `PriceObservation` gözlemleri ve bildirimler (`bomTR` ile ortak kanonik API uç noktaları dahil). |
| Sağlayıcı sağlığı | API'de `ROBO_REDIS_URL` varsa Redis, yoksa `ROBO_HEALTH_DB_PATH` SQLite dosyasında kalıcı tutulur; çoklu worker dağıtımlarında `RedisProviderAdmission` desteklenir. |

`RoboMarketAgent()` Python sınıfı varsayılan olarak mock LLM kullanır. [Önbellek, BYOK, kargo ve bildirim ayarları](docs/configuration.md)

## Dokümantasyon

Teknik rehberlerde SVG diyagramları, açılabilir Mermaid kaynakları ve bağımsız HTML sürümleri bulunur.

| Konu | Rehber |
| :--- | :--- |
| Başlangıç | [Başlangıç](docs/getting-started.md), [kurulum](docs/installation.md) |
| Arayüzler | [CLI](docs/cli.md), [Python SDK](docs/sdk.md), [TypeScript SDK](sdks/typescript/README.md), [REST API](docs/api.md), [MCP](docs/mcp.md), [Agent Skilleri](docs/skills.md), [Telegram](docs/telegram.md) |
| Satın alma | [BOM, envanter ve siparişler](docs/bom-workflow.md), [entegrasyonlar](docs/integrations.md) |
| Ayarlar ve çalıştırma | [Yapılandırma](docs/configuration.md), [barındırma](docs/hosting.md), [sorun giderme](docs/troubleshooting.md), [SSS](docs/faq.md) |
| Mağazalar | [Sağlayıcılar](docs/providers.md), [eklenti geliştirme](docs/plugin-development.md), [sağlık paneli](docs/provider-health.md) |
| Tasarım | [Mimari](docs/architecture.md), [ADR 0001](docs/adr/0001-use-threadpool-and-curl-cffi.md), [ADR 0002](docs/adr/0002-four-layered-architecture.md) |
| Geliştirme | [Katkı](CONTRIBUTING.md), [geliştirme ortamı](docs/development.md), [CI ve sürüm](docs/ci.md), [VHS kayıtları](docs/demos/README.md) |
| Bakım | [Masaüstü bağımlılık takibi](docs/desktop-security.md), [yol haritası](docs/roadmap.md) |

## Geliştirme ve katkı

Depo kökünde:

```bash
python3 -m venv .venv
source .venv/bin/activate
make setup
make check
make test
```

Yerel pre-commit hook'ları Python 3.11 gerektirir. Python testleri mock kullanır ve mağazalara bağlanmaz. Frontend kontrolleri ayrı çalışır:

```bash
cd app/frontend
npm ci
npm test
npm run build
```

Bruno kontrolleri çalışan API ve bazı isteklerde canlı mağaza erişimi ister. PR açıklamasında çalıştırılan kontrolleri belirtin ve Conventional Commits kullanın. Sürüm dosyalarını ve `CHANGELOG.md` içeriğini Release Please yönetir. [Katkı rehberi](CONTRIBUTING.md)

Sepet optimizasyonu ve kargo hesaplamasına katkıları için [Sha-Dox](https://github.com/Sha-Dox)'a teşekkürler.

## Lisans ve güvenlik

Lisans: [Apache-2.0](LICENSE). Güvenlik açıklarını [SECURITY.md](SECURITY.md) üzerinden özel olarak bildirin. Topluluk etkileşimleri [davranış kurallarına](CODE_OF_CONDUCT.md) tabidir.
