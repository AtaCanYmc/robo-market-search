[Ana depo](../../README.md)

# `robo_market_agent`

Serbest metin proje tanımından gereksinim, BOM ve uyumluluk raporu üretir; parçaları `SearchService` ile arar ve alışveriş planı oluşturur. Kurulum: `pip install "robo-market-search[agent]"`.

## Yedi adım

| Sıra | Sınıf | Çıktı |
| :--- | :--- | :--- |
| 1 | `ProjectUnderstanderStep` | Proje gereksinimleri |
| 2 | `BOMGeneratorStep` | Parça listesi |
| 3 | `CompatibilityCheckerStep` | Uyumluluk değerlendirmesi |
| 4 | `ComponentSearcherStep` | Mağaza adayları |
| 5 | `ProductNormalizerStep` | Normalleştirilmiş ürünler |
| 6 | `ShoppingOptimizerStep` | Satın alma planı |
| 7 | `ReportGeneratorStep` | Son rapor |

Uyumluluk raporu gerçek devre tasarımının doğrulanmasının yerini almaz. Fiyat ve stok, arama anındaki mağaza verileridir.

## Açık devre üzerinde kural kontrolü

SDK `agent.run(description, circuit=CircuitSpec(...))` ile açık bir devre alabilir. Kurallar AI içermeyen servis katmanında çalışır ve sonuç `compatibility_report.deterministic` alanına girer. Hata veya eksik bilgi LLM’nin olumlu değerlendirmesiyle geçersiz kılınamaz. Netlist verilmezse alan null olur; mevcut LLM raporu deterministik devre kanıtı sayılmaz. JSON ve stream adımları aynı birleştirme kuralını kullanır; REST ajan uçları ve CLI bu dilimde netlist seçeneği sunmaz.

Devre girdisi checkpoint özetine katılır. Bağlantı, besleme veya garanti sınırları değişirse eski uyumluluk çıktısından devam edilmez. Prompt/şema değişiklikleri de checkpoint sözleşmesini değiştirir; önceki sürüm kayıtları için yeni dosya oluşturun. [Kural kapsamı](../../docs/sdk.md#deterministic-circuit-checks)

## Kesilen çalışmadan devam etme

SDK ve CLI, tamamlanan gereksinim, BOM ve uyumluluk adımlarını isteğe bağlı yerel checkpoint dosyasında saklar. İlk çalıştırma yeni dosya oluşturur; `--resume` aynı dosyadaki tamamlanmış adımları kullanır.

```bash
robo-agent run "ESP32 ile sıcaklık takip cihazı" --provider mock \
  --checkpoint ./temperature.checkpoint.json

# Kesinti sonrasında aynı proje ve sağlayıcı seçenekleriyle:
robo-agent run "ESP32 ile sıcaklık takip cihazı" --provider mock \
  --checkpoint ./temperature.checkpoint.json --resume
```

```python
from pathlib import Path
from robo_market_agent import RoboMarketAgent

agent = RoboMarketAgent()
checkpoint = Path("temperature.checkpoint.json")
report = agent.run("ESP32 ile sıcaklık takip cihazı", checkpoint_path=checkpoint)
# Sonraki süreçte veya kesinti sonrası aynı girdiyle:
report = agent.run("ESP32 ile sıcaklık takip cihazı", checkpoint_path=checkpoint, resume=True)
```

| Davranış | Sınır |
| :--- | :--- |
| Kaydedilen adımlar | Gereksinimler, BOM ve uyumluluk. Her başarıdan sonra atomik dosya değişimi yapılır. Kesilen adım baştan çalışır. |
| Yeniden hesaplanan adımlar | Mağaza araması, normalizasyon, sepet ve rapor. Checkpoint kullanılan çalışmalarda arama önbelleği okuma/yazması atlanır. |
| Eşleşme kontrolü | Proje metni, sağlayıcı sınıfı, model/endpoint/sıcaklık, planlama prompt’ları ve şemalarının SHA-256 özeti. Değişiklikte devam reddedilir. |
| Dosya koruması | Var olan dosya yeni çalışmayla ezilmez; bozuk veya farklı sürümlü kayıt otomatik sıfırlanmaz. `CheckpointError` döner. |
| Eşzamanlılık | Dosya başına süreçler arası kilit. İkinci çalışma beklemeden hata verir; süreç kapanınca işletim sistemi kilidi bırakır. `.lock` dosyası diskte kalabilir. |
| Saklama | Sağlayıcı nesnesi, API anahtarı, ham endpoint ve istisnalar yazılmaz. Planlama çıktıları düz metindir ve proje bilgisi içerebilir. Dosya POSIX sistemlerde `0600` ile oluşturulur. |

Checkpoint olmadan mevcut çalışma davranışı korunur. API JSON/SSE uçları bu dosya mekanizmasını kullanmaz; sunucuya kullanıcı checkpoint yolu kabul edilmez. Dosyayı ve `.lock` eşini yalnızca çalışan süreç yokken silin; yeni plan için farklı bir dosya seçin. Örneklerdeki `*.checkpoint.json` ve kilit adları Git tarafından yok sayılır; farklı dosya adları kendiliğinden gizlenmez. Mock sağlayıcı LLM çağrısı yapmaz, ancak mağaza araması yine internet kullanabilir.

## Sağlayıcılar ve kimlik bilgileri

`BaseLLMProvider` arayüzünü OpenAI, Anthropic, Gemini, DeepSeek, Groq, Ollama ve mock sağlayıcıları uygular. `RoboMarketAgent()` varsayılan olarak `MockLLMProvider` kullanır. Tam pipeline yine mağazalara bağlanabilir.

```bash
robo-agent "ESP32 ile sıcaklık takip cihazı" --provider mock
robo-agent config show
```

CLI, sağlayıcı ortam anahtarlarını, işletim sistemi credential store'unu (`keyring`, macOS Keychain veya Linux `secret-tool`; yoksa `0600` izinli yedek dosya) ve gizli olmayan tercihler için `~/.config/robo-market-agent/config.json` dosyasını okur. Eski düz metin `*_api_key` kayıtları otomatik taşınır ve çalışma sırasında log/hata çıktıları maskelenir. Sınıf kendisi anahtar saklamaz. REST BYOK seçenekleri API katmanında çözümlenir; CLI `ROBO_AGENT_*` sunucu değişkenlerini okumaz.

[CLI](../../docs/cli.md) · [Ayarlar](../../docs/configuration.md) · [JSON worker ve SSE](../../docs/api.md#agent-worker-behavior)

![BOM ekranı](../../.github/screenshots/agent_malzeme_listesi.png)

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

Checkpoint kullanıldığında ilk iki fazın tamamlanmış çıktıları yeniden yüklenir. Mağaza araması ve satın alma planı her checkpoint çalışmasında önbellek atlanarak hesaplanır.

![Hardware agent pipeline](../../docs/diagrams/package-agent.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["Understand and generate BOM<br/>save requirements + BOM"]
    N1["Compatibility assessment<br/>save compatibility"]
    N0 -->|"VALIDATE"| N1
    N2["Search and normalize<br/>fresh marketplace search"]
    N1 -->|"SOURCE"| N2
    N3["Optimize and report<br/>recompute cart + report"]
    N2 -->|"PLAN"| N3
```

</details>

[Bağımsız HTML diyagramı](../../docs/diagrams/package-agent.html)
<!-- explanatory-diagram:end -->
