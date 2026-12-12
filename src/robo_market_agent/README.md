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

## Sağlayıcılar ve kimlik bilgileri

`BaseLLMProvider` arayüzünü OpenAI, Anthropic, Gemini, DeepSeek, Groq, Ollama ve mock sağlayıcıları uygular. `RoboMarketAgent()` varsayılan olarak `MockLLMProvider` kullanır. Tam pipeline yine mağazalara bağlanabilir.

```bash
robo-agent "ESP32 ile sıcaklık takip cihazı" --provider mock
robo-agent config show
```

CLI, sağlayıcı ortam anahtarlarını ve `~/.config/robo-market-agent/config.json` dosyasını okur. `config set` ile kaydedilen anahtarlar düz metindir. Sınıf kendisi anahtar saklamaz. REST BYOK seçenekleri API katmanında çözümlenir; CLI `ROBO_AGENT_*` sunucu değişkenlerini okumaz.

[CLI](../../docs/cli.md) · [Ayarlar](../../docs/configuration.md) · [JSON worker ve SSE](../../docs/api.md#agent-worker-behavior)

![BOM ekranı](../../.github/screenshots/agent_malzeme_listesi.png)

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

Seven classes are grouped into four phases. MockLLMProvider is the Python default, but component search can still use the network.

![Hardware agent pipeline](../../docs/diagrams/package-agent.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["Understand and generate BOM<br/>ProjectUnderstander + BOMGenerator"]
    N1["Compatibility assessment<br/>CompatibilityChecker"]
    N0 -->|"VALIDATE"| N1
    N2["Search and normalize<br/>ComponentSearcher + ProductNormalizer"]
    N1 -->|"SOURCE"| N2
    N3["Optimize and report<br/>ShoppingOptimizer + ReportGenerator"]
    N2 -->|"PLAN"| N3
```

</details>

[Bağımsız HTML diyagramı](../../docs/diagrams/package-agent.html)
<!-- explanatory-diagram:end -->
