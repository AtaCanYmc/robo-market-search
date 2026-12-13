[← Ana Depoya Dön](../README.md) · [Dokümantasyon Rehberi](../docs/skills.md)

# Robo Market Search — Agent Skilleri (`skills/`)

Bu dizin, yapay zeka kodlama ajanlarının (Antigravity, Claude Code, Cursor, Codex, OpenCode vb.) `robo-market-search` ekosistemindeki CLI, Python SDK, MCP, REST API ve mağaza eklenti sözleşmelerini tutarlı ve hatasız şekilde kullanabilmesi için hazırlanmış `SKILL.md` paketlerini içerir.

## Dizin Yapısı

```text
skills/
├── README.md
├── robo-market-search/
│   └── SKILL.md
├── robo-market-cart-bom/
│   └── SKILL.md
├── robo-market-agent/
│   └── SKILL.md
└── robo-market-store-plugin/
    └── SKILL.md
```

## Mevcut Skiller

### 1. [`robo-market-search`](robo-market-search/SKILL.md)
- **Odak**: 6 Türk elektronik ve robotik mağazasında (`robolink`, `robotistan`, `robo90`, `direncnet`, `ozdisan`, `motorobit`) paralel ürün arama ve fiyat/stok karşılaştırması.
- **Kapsanan arayüzler**: `robo-search` CLI, Python SDK (`Client`, `search_provider`), `robo-mcp` stdio sunucusu ve `POST /api/v1/search`.
- **Öne çıkanlar**: `--stock-only`, `--store`, `--json`, `--markdown`, `--csv` toplu arama, SQLite/Redis önbellek yönetimi ve REST (`title`) vs. SDK (`name`) alan farkı uyarısı.
- **Örnek istem**: *"ESP32-WROOM-32 için 6 mağazada stokta olan en ucuz 3 ürünü JSON olarak getir ve karşılaştır."*

### 2. [`robo-market-cart-bom`](robo-market-cart-bom/SKILL.md)
- **Odak**: Çoklu parça listesi ve BOM (Bill of Materials) için kargo dahil tek mağaza vs. bölünmüş sipariş (split-cart) maliyet optimizasyonu.
- **Kapsanan arayüzler**: `robo-search cart`, Python SDK (`client.cart_search`, `ShippingInfo`) ve `POST /api/v1/cart`.
- **Öne çıkanlar**: Kargo ücreti ve ücretsiz kargo baremi ezme (`--shipping-*`, `--free-*`, `shipping_overrides`), adet/stok/MOQ/paket katı/bütçe değerlendirmesi, `optimal` vs. `feasible` çözüm yorumlama ve CSV/TSV/KiCad BOM XML içe aktarma akışı.
- **Örnek istem**: *"Elimdeki `bom.csv` listesi için kargo dahil tek mağaza ve bölünmüş sipariş maliyetlerini karşılaştır, stokta olmayanları ayrıca belirt."*

### 3. [`robo-market-agent`](robo-market-agent/SKILL.md)
- **Odak**: Doğal dildeki donanım projesi tanımından 7 adımlı pipeline ile gereksinim, BOM, voltaj/pin uyumluluk raporu ve satın alma planı üretme.
- **Kapsanan arayüzler**: `robo-agent` CLI, Python SDK (`RoboMarketAgent`) ve `/api/v1/agent/*` REST uç noktaları.
- **Öne çıkanlar**: BYOK LLM sağlayıcıları (`openai`, `anthropic`, `gemini`, `deepseek`, `groq`, `ollama`, `mock`), kesilen çalışmayı `--checkpoint` / `--resume` ile sürdürme, BYOK başlık öncelik sırası ve AI içermeyen deterministik DC devre kural kontrolleri.
- **Örnek istem**: *"LiPo pille çalışan 2WD çizgi izleyen robot için `robo-agent` ile BOM ve voltaj uyumluluk raporu çıkar; önce `mock` ile doğrula."*

### 4. [`robo-market-store-plugin`](robo-market-store-plugin/SKILL.md)
- **Odak**: `robo-market-search` için yeni bir yerleşik mağaza sağlayıcısı veya harici topluluk mağaza eklentisi geliştirme.
- **Kapsanan arayüzler**: `BaseStore`, `@register_store`, `StoreCapability`, `HTTPClient`, `CircuitBreaker`, `discover_store_plugins()`, `load_store_plugins()` ve `ROBO_STORE_PLUGINS`.
- **Öne çıkanlar**: Katman 1 bağımlılık sınırı (`curl_cffi` + `beautifulsoup4`), `robo_market_search.stores` entry point paketlemesi, açık seçim (opt-in) güvenlik modeli ve çevrimdışı contract testleri (`pytest tests/test_store_contract.py`, `make check`, `make test`).
- **Örnek istem**: *"Yeni bir elektronik mağazası için `BaseStore` uyumlu harici eklenti iskeleti ve çevrimdışı birim/contract testleri oluştur."*

---

## Kurulum

### Seçenek 1: Skills CLI ile (Önerilen)

```bash
npx skills add AtaCanYmc/robo-market-search
```

### Seçenek 2: Küresel (Global) Symlink / Kopyalama

Depoyu klonladıktan sonra depo kökünden kullandığınız ajanın küresel skills dizinine bağlayabilirsiniz:

```bash
# Antigravity
mkdir -p ~/.gemini/config/skills
ln -s "$(pwd)"/skills/robo-market-* ~/.gemini/config/skills/

# Claude Code
mkdir -p ~/.claude/skills
ln -s "$(pwd)"/skills/robo-market-* ~/.claude/skills/

# Codex
mkdir -p ~/.codex/skills
ln -s "$(pwd)"/skills/robo-market-* ~/.codex/skills/
```

Yalnızca tek bir skilli eklemek için ilgili klasörü hedefleyin:

```bash
ln -s "$(pwd)/skills/robo-market-search" ~/.gemini/config/skills/robo-market-search
```

### Seçenek 3: Depo İçi Kullanım

Depoyu klonladığınızda `skills/` dizini proje kökünde hazırdır. Çalışma dizinindeki `skills/` klasörünü otomatik tarayan ajanlar ek bir adım olmadan bu skilleri kullanabilir.

---

## Python Paket Önkoşulları

Skiller ilgili `robo-market-search` komutlarını ve SDK sınıflarını çağırır. İhtiyacınıza göre ilgili Python eklerini kurun:

| Kullanım | Kurulum komutu | Gerekli skill(ler) |
| :--- | :--- | :--- |
| Sadece Python SDK | `pip install robo-market-search` | `robo-market-search`, `robo-market-cart-bom` |
| CLI (`robo-search`) | `pip install "robo-market-search[cli]"` | `robo-market-search`, `robo-market-cart-bom` |
| Donanım ajanı (`robo-agent`) | `pip install "robo-market-search[agent]"` | `robo-market-agent` |
| MCP sunucusu (`robo-mcp`) | `pip install "robo-market-search[mcp]"` | `robo-market-search` |
| Tüm arayüzler (izole) | `pipx install "robo-market-search[all]"` | Tümü |
| Geliştirici / eklenti testleri | `pip install -e ".[all,dev]"` | `robo-market-store-plugin` |

---

## Yeni Skill Ekleme ve Katkı Kuralları

Bu depoya yeni bir skill eklerken şu kurallara uyun:

1. **Klasör ve dosya adı**: `skills/<skill-adi>/SKILL.md` formatını kullanın (`kebab-case`).
2. **YAML Frontmatter**: Her `SKILL.md` dosyası `name` ve net tetikleme koşullarını açıklayan `description` alanlarıyla başlamalıdır.
3. **Doğrulanmış komutlar**: Yalnızca repoda gerçekten var olan CLI bayraklarını, SDK imzalarını, ortam değişkenlerini ve REST uç noktalarını belgeleyin.
4. **Güvenlik ve sınırlar (Guardrails)**: Canlı mağaza verisinin gözlem niteliğinde olması, BYOK anahtarlarının loglanmaması veya çevrimdışı test zorunluluğu gibi kritik sınırları açıkça yazın.
5. **Dokümantasyon senkronizasyonu**: Yeni skill eklendiğinde bu dosyayı (`skills/README.md`), [`docs/skills.md`](../docs/skills.md) rehberini ve gerekirse ana [`README.md`](../README.md) dosyasını güncelleyin.

## İlgili Kaynaklar

- [Agent Skilleri Dokümantasyonu](../docs/skills.md)
- [CLI Başvuru Kılavuzu](../docs/cli.md)
- [Python SDK Rehberi](../docs/sdk.md)
- [REST API Sözleşmesi](../docs/api.md)
- [MCP Sunucusu](../docs/mcp.md)
- [BOM'dan Satın Alma Listesine](../docs/bom-workflow.md)
- [Eklenti Geliştirme Rehberi](../docs/plugin-development.md)
