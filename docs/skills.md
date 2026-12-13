[← Ana Dokümantasyona Dön](../README.md)

# Agent Skilleri (Agent Skills)

`robo-market-search`, yapay zeka kodlama ajanlarının (Antigravity, Claude Code, Cursor, Codex, OpenCode vb.) bu repodaki CLI, Python SDK, MCP, REST API ve mağaza eklenti sözleşmelerini doğru şekilde kullanabilmesi için `skills/` klasöründe hazır `SKILL.md` paketleri sunar.

## Mevcut Skiller

| Skill | Dizin | Kapsam |
| :--- | :--- | :--- |
| `robo-market-search` | [`skills/robo-market-search/SKILL.md`](../skills/robo-market-search/SKILL.md) | 6 Türk elektronik mağazasında `robo-search` CLI, Python SDK, `robo-mcp` ve REST API ile paralel arama, fiyat/stok karşılaştırma ve JSON/Markdown dışa aktarma |
| `robo-market-cart-bom` | [`skills/robo-market-cart-bom/SKILL.md`](../skills/robo-market-cart-bom/SKILL.md) | `robo-search cart`, `client.cart_search` ve `POST /api/v1/cart` ile kargo dahil tek mağaza vs. bölünmüş sipariş optimizasyonu, adet/MOQ/bütçe ve CSV/KiCad BOM akışı |
| `robo-market-agent` | [`skills/robo-market-agent/SKILL.md`](../skills/robo-market-agent/SKILL.md) | `robo-agent` CLI ve `RoboMarketAgent` SDK ile 7 adımlı BOM/uyumluluk analizi, BYOK sağlayıcıları, checkpoint/resume ve deterministik DC devre kontrolleri |
| `robo-market-store-plugin` | [`skills/robo-market-store-plugin/SKILL.md`](../skills/robo-market-store-plugin/SKILL.md) | `BaseStore`, `@register_store`, `robo_market_search.stores` entry point, `ROBO_STORE_PLUGINS` ve çevrimdışı contract testleriyle yeni mağaza eklentisi geliştirme |

## Kurulum

### 1. Depo içi kullanım (Proje bazlı)

Depoyu klonladığınızda `skills/` dizini proje kökünde hazırdır. Proje içi `skills/` dizinini tarayan ajanlar bu skilleri doğrudan algılayabilir.

### 2. Küresel (Global) kurulum — Kopyalama veya Symlink

Skilleri tüm projelerinizde kullanmak için ajanınızın küresel skills dizinine kopyalayabilir veya sembolik bağ (symlink) oluşturabilirsiniz:

```bash
# Antigravity (~/.gemini/config/skills)
mkdir -p ~/.gemini/config/skills
ln -s "$(pwd)"/skills/* ~/.gemini/config/skills/

# Claude Code (~/.claude/skills)
mkdir -p ~/.claude/skills
ln -s "$(pwd)"/skills/* ~/.claude/skills/

# Codex (~/.codex/skills)
mkdir -p ~/.codex/skills
ln -s "$(pwd)"/skills/* ~/.codex/skills/
```

Yalnızca belirli bir skilli kurmak için (örneğin `robo-market-search`):

```bash
ln -s "$(pwd)/skills/robo-market-search" ~/.gemini/config/skills/robo-market-search
```

### 3. Skills CLI ile kurulum

`skills` CLI kullanıyorsanız doğrudan GitHub deposundan kurabilirsiniz:

```bash
npx skills add AtaCanYmc/robo-market-search
```

## Önkoşullar

Skiller ilgili arayüz komutlarını çağırır. Kullanacağınız skille göre gerekli Python eklerini kurun:

```bash
# Arama ve sepet CLI skilleri için
pip install "robo-market-search[cli]"

# Donanım ajanı skilli için
pip install "robo-market-search[agent]"

# Tüm arayüzler için (önerilen)
pipx install "robo-market-search[all]"
```

## Kullanım Örnekleri

Kurulumdan sonra ajanınıza doğal dilde istek gönderdiğinizde ilgili skill otomatik olarak devreye girer:

- **Bileşen arama (`robo-market-search`)**: *"ESP32-WROOM-32 için 6 mağazada stokta olan en ucuz 3 ürünü JSON olarak getir ve karşılaştır."*
- **Sepet / BOM optimizasyonu (`robo-market-cart-bom`)**: *"Elimdeki `bom.csv` listesi için kargo dahil tek mağaza ve bölünmüş sipariş maliyetlerini karşılaştır."*
- **Donanım projesi analizi (`robo-market-agent`)**: *"LiPo pille çalışan 2WD çizgi izleyen robot için `robo-agent` ile BOM ve voltaj uyumluluk raporu çıkar."*
- **Mağaza eklentisi geliştirme (`robo-market-store-plugin`)**: *"Yeni bir elektronik mağazası için `BaseStore` uyumlu harici eklenti iskeleti ve çevrimdışı contract testleri oluştur."*

## İlgili Rehberler

- [CLI Başvuru Kılavuzu](cli.md)
- [Python SDK Rehberi](sdk.md)
- [MCP Sunucusu](mcp.md)
- [BOM'dan Satın Alma Listesine](bom-workflow.md)
- [Eklenti Geliştirme](plugin-development.md)
