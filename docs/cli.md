[← Ana Dokümantasyona Dön](../README.md)

# CLI Başvuru Kılavuzu (CLI Reference Guide)

Robo Market Search ekosistemi, terminal üzerinden hızlı işlem yapmanızı sağlayan 5 adet bağımsız komut satırı aracı sunar:

- **`robo-search`**: 6 markette canlı ürün arama, stok filtreleme, Markdown/JSON dışa aktarma ve sepet optimizasyonu.
- **`robo-agent`**: Yapay zeka donanım asistanı (BOM çıkarma, uyumluluk denetimi, BYOK anahtar yönetimi).
- **`robo-api`**: FastAPI tabanlı REST API sunucu başlatıcısı.
- **`robo-mcp`**: Claude Desktop, Cursor ve VS Code için Model Context Protocol (MCP) sunucusu.
- **`robo-bot`**: Telegram bot servisi.

---

## Kurulum

### Homebrew ile Kurulum (macOS & Linux)
```bash
brew install atacanymc/tap/robo-market-search
```

### pipx ile Kurulum (İzole Ortam - Önerilen)
```bash
pipx install "robo-market-search[all]"
```

### pip ile Kurulum
```bash
pip install "robo-market-search[cli]"
```

---

## 1. `robo-search`: Ürün Arama & Sepet Optimizasyonu

`robo-search`, akıllı komut yönlendirmesi (smart subcommand routing) sayesinde `search` kelimesini yazmadan doğrudan ürün adıyla çalıştırılabilir.

### Arama Komutu (`search` veya doğrudan sorgu)

```bash
# Doğrudan akıllı arama
robo-search "ESP32-WROOM"

# Parametrelerle arama
robo-search "Raspberry Pi 5" -l 3 -s -m robolink

# Açık alt komut formatı
robo-search search "Arduino Uno R3" --limit 5
```

#### Seçenekler:
- `QUERY`: Aranacak ürün veya parça adı. Belirtilmezse terminalde interaktif olarak sorulur.
- `-c, --csv PATH`: Parça listesi içeren CSV dosyası yolu.
- `-l, --limit INT`: Mağaza başına getirilecek maksimum sonuç sayısı (varsayılan: `10`).
- `--sort / --no-sort`: Fiyata göre en ucuzdan sıralama (varsayılan: `sort`).
- `-s, --stock-only`: Yalnızca stokta bulunan ürünleri listeler.
- `-m, --store TEXT`: Yalnızca belirli bir mağazayı filtreler (`robotistan`, `robolink`, `robo90`, `direncnet`, `ozdisan`, `motorobit`).
- `--json`: Sonuçları JSON formatında yazdırır.
- `--markdown`: Sonuçları Markdown tablosu olarak yazdırır.

#### Arayüz Özellikleri:
- **Tıklanabilir Linkler (OSC 8)**: Terminal destekliyorsa ürün adına veya bağlantıya tıklayarak doğrudan tarayıcıda ilgili mağaza sayfasını açabilirsiniz.
- **En Ucuz Rozeti**: Stokta bulunan en avantajlı fiyata sahip üründe ` EN UCUZ` etiketi vurgulanır.
- **Özet Kartı**: Sorgu, bulunan toplam ürün adedi, stok durumu ve en uygun fiyat panelde özetlenir.

---

### Sepet Optimizasyonu Komutu (`cart`)

Birden fazla bileşeni analiz ederek tek bir mağazadan toplu alım ile mağazalar arasında kargo baremlerine göre paylaştırılmış bölünmüş sipariş (split-cart) maliyetlerini karşılaştırır.

```bash
robo-search cart [ITEMS...] [OPTIONS]
```

#### Seçenekler:
- `ITEMS...`: Boşluk veya virgülle ayrılmış bileşen listesi.
- `--csv PATH`: Her satırında bir bileşen adı bulunan CSV dosyası.
- `--limit INT`: Her parça için mağaza başına taranacak aday sayısı (varsayılan: `5`).
- `--shipping-[store] FLOAT`: Robolink, Robotistan, Robo90 veya Direncnet sabit kargo ücretini ezme (`--shipping-robotistan 45.0`, vb.).
- `--free-[store] FLOAT`: Bu dört mağazanın ücretsiz kargo limitini ezme (`--free-robotistan 1000`, `--free-robolink 750`).

CLI kargo seçenekleri bu dört mağazayla sınırlıdır. Altı mağazanın tamamı için Python SDK veya REST `shipping_overrides` kullanın.

#### Örnekler:
```bash
# 3 parçalık sepet analizi
robo-search cart "ESP32" "5V Relay Module" "0.96 OLED Display"

# Virgülle ayrılmış liste formatı
robo-search cart "ESP32, Relay 5V, OLED 0.96"

# Özel kargo baremleri belirterek hesaplama
robo-search cart "Arduino Uno" "Step Motor" --free-robotistan 1000 --free-robolink 1000
```

---

### Sürüm Bilgisi Komutu (`version` veya `--version`)

CLI sürümünü, desteklenen 6 mağazanın listesini ve sistem bilgilerini gösterir:

```bash
robo-search version
# veya
robo-search --version
# veya
robo-search -v
```

---

## 2. `robo-agent`: Yapay Zeka Donanım Ajanı

Serbest metin formatında iletilen donanım projelerini analiz eder, Malzeme Listesi (BOM) çıkartır, voltaj ve pin uyumluluğunu denetler ve en uygun mağaza dağılımını hesaplar.

### Proje Analizi Çalıştırma (`run` veya doğrudan metin)

Akıllı yönlendirme sayesinde doğrudan proje tanımı girilerek çalıştırılabilir:

```bash
# Doğrudan akıllı çalıştırma (kayıtlı varsayılan sağlayıcı ile)
robo-agent "Toprak nemine göre su vanalarını açan WiFi sulama sistemi"

# Belirli bir sağlayıcı ve model belirterek çalıştırma
robo-agent "Bluetooth robot araba" --provider deepseek --model deepseek-chat

# Açık alt komut formatı
robo-agent run "ESP32 uzaktan sıcaklık takip cihazı" --provider groq -k "gsk_..."

# Mock sağlayıcı ile harici LLM çağrısı yapmadan deneme
robo-agent "IoT Meteoroloji İstasyonu" --provider mock
```

#### Seçenekler:
- `PROMPT`: Yapmak istediğiniz donanım projesinin açıklaması.
- `-p, --provider TEXT`: LLM Sağlayıcı (`openai`, `anthropic`, `gemini`, `groq`, `deepseek`, `ollama`, `mock`).
- `-k, --api-key TEXT`: Komut anında geçici API anahtarı kullanımı.
- `-u, --base-url TEXT`: Özel veya OpenAI uyumlu Base URL (`https://openrouter.ai/api/v1`, `http://localhost:11434/v1`, vb.).
- `-m, --model TEXT`: Model adı (`gpt-4o`, `deepseek-chat`, `claude-3-5-sonnet-latest`, `llama-3.3-70b-versatile`).
- `--no-cache`: Arama servis önbelleğini devre dışı bırakarak taze sorgu atar.
- `--checkpoint PATH`: Tamamlanan gereksinim, BOM ve uyumluluk adımlarını yeni yerel dosyaya kaydeder.
- `--resume`: `--checkpoint PATH` ile aynı proje ve sağlayıcı/model seçeneklerinden devam eder. Var olan dosyayı yeni çalışmayla ezmek yerine farklı bir yol seçin.

Checkpoint çalışmaları mağaza araması ve sepet hesabında önbelleği atlar; fiyat ve stok checkpoint’ten yüklenmez. [Dosya saklama, kilit ve hata davranışı](../src/robo_market_agent/README.md#kesilen-çalışmadan-devam-etme).

---

### Konfigürasyon ve API Anahtarı Yönetimi (`config`)

API anahtarlarınızı işletim sistemi credential store'unda (`keyring`, macOS Keychain veya Linux `secret-tool`; yoksa `0600` izinli yedek dosyada) saklar; gizli olmayan tercihler `~/.config/robo-market-agent/config.json` dosyasında tutulur ve eski düz metin anahtarlar otomatik taşınır:

```bash
# DeepSeek API anahtarını kaydetme ve varsayılan yapma
robo-agent config set --provider deepseek --api-key "sk-..." --default

# OpenAI API anahtarı kaydetme
robo-agent config set --provider openai --api-key "sk-..." --model gpt-4o

# Özel bir yerel sunucu (Ollama / LocalAI) kaydetme
robo-agent config set --provider openai --base-url "http://localhost:11434/v1" --api-key "ollama"

# Kayıtlı konfigürasyonları ve maskelenmiş anahtarları listeleme
robo-agent config show

# Kayıtlı tüm konfigürasyonu temizleme
robo-agent config clear
```

---

## 3. `robo-api`: REST API Sunucusu

FastAPI tabanlı REST API sunucusunu Uvicorn üzerinden yerel makinede başlatır:

```bash
# Sunucuyu başlatma (Varsayılan: http://0.0.0.0:8000)
robo-api
```

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Sağlık Kontrolü**: `curl http://localhost:8000/health`

---

## 4. `robo-mcp`: Model Context Protocol Sunucusu

Claude Desktop, Cursor veya VS Code Cline/RooCode asistanlarının 6 markette canlı donanım araması yapabilmesi için stdio protokolü üzerinden çalışan MCP sunucusudur:

```bash
# MCP stdio sunucusunu başlatma
robo-mcp
```

Claude Desktop yapılandırma dosyasına (`claude_desktop_config.json`) eklemek için:

```json
{
  "mcpServers": {
    "robo-market-search": {
      "command": "robo-mcp"
    }
  }
}
```

---

## 5. `robo-bot`: Telegram Bot Servisi

Telegram üzerinden `/start` ve `/ara <sorgu>` komutlarını sunan Aiogram tabanlı bot servisidir:

```bash
# Bot token tanımlayarak servisi başlatma
export TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
robo-bot
```

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

The separate robo-agent command requires the agent extra; robo-bot supports /ara through Telegram.

![Terminal search and cart](diagrams/cli.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["Install the CLI extra<br/>robo-market-search[cli]"]
    N1["robo-search<br/>search or cart command"]
    N0 -->|"ENTER QUERY"| N1
    N2["UnifiedSearchClient<br/>six store clients"]
    N1 -->|"SEARCH"| N2
    N3["Terminal output<br/>table / JSON / Markdown"]
    N2 -->|"DISPLAY"| N3
```

</details>

[Bağımsız HTML diyagramı](diagrams/cli.html)
<!-- explanatory-diagram:end -->
