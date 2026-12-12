[Ana depo](../README.md)

[← Ana Depoya Dön](../README.md)

# Robo Market Search: Uygulama Katmanı (Desktop & Web)

Bu dizin, `robo-market-search` ekosisteminin masaüstü ve web uygulaması ile servis katmanını barındırır. İki bağımsız katmana ayrılmıştır:

- **`frontend/`**: Vite + React + TypeScript + Tailwind CSS tabanlı Web Arayüzü ve Tauri v2 Masaüstü Uygulaması (macOS, Windows, Linux).
- **`backend/`**: `robo_market_api` REST Sunucusu ve Masaüstü Sidecar Servisi (Port `8000`).

---

## Frontend & Masaüstü Modülleri

1. **Birleştirilmiş Arama (Unified Search)**:
   - 6 markette paralel canlı arama, mağaza rozetleri, stok filtreleme, fiyat sıralama.
   - **Dışa Aktar (Export)**: Sonuçları **CSV / Excel**, **JSON**, **Markdown** olarak indirme ve **Panoya Kopyalama**.
2. **Toplu Arama (Batch Search)**:
   - Birden fazla parçayı tek ekranda arama ve sonuçları gruplama.
3. **Sepet Optimizasyonu (Cart Optimizer)**:
   - Mağazalar arası kargo barajları ve bölünmüş sepet hesabı. CSV, TSV ve KiCad BOM XML dosyalarını sepete aktarma.
4. **BYOK Yapay Zeka Donanım Ajanı**:
   - **Bring Your Own API Key**: OpenAI (GPT-4o), Google Gemini, Anthropic Claude, DeepSeek, Groq veya Ollama (Lokal) API anahtarı bağlama ve otonom BOM analizi.
5. **Masaüstü Uygulaması (Tauri v2)**:
   - macOS (`.dmg`, `.app`), Windows (`.msi`, `.exe`) ve Linux (`.AppImage`, `.deb`) için bağımsız yerel masaüstü uygulaması.

---

## Sepete CSV veya KiCad BOM aktarma

CSV, TSV ve KiCad BOM dosyalarında parça ve adet sütunlarını eşleyip önizlemeyi sepete aktarabilirsiniz. [Rehber](../docs/bom-workflow.md#sepete-csv-veya-kicad-bom-aktarma)

## BOM projeleri ve sürümler

BOM satırlarını proje olarak kaydedebilir, eski bir sürümü tekrar sepete yükleyebilir ve sürümler arasındaki farkları inceleyebilirsiniz. [Proje ve sürüm rehberi](../docs/bom-workflow.md#bom-projelerini-kaydetme-ve-sürümleri-karşılaştırma)

## Parça envanteri

Elinizdeki parçaları kaydedip satın alma hesabında BOM adetlerinden düşebilirsiniz. Aynı parça birden fazla BOM satırında geçiyorsa eldeki adet satırlar arasında paylaşılır. [Envanter rehberi](../docs/bom-workflow.md#envanterdeki-parçaları-sepetten-düşme) · [Hareket geçmişi ve CSV](../docs/bom-workflow.md#envanter-hareket-geçmişini-inceleme)

## Optimize edilen sepeti CSV indirme

Tamamlanan planı mağaza toplamları, kargo, seçilen alternatifler ve ürün bağlantılarıyla indirebilirsiniz. [Rehber](../docs/bom-workflow.md#optimize-edilen-sepeti-csv-indirme)

## Sipariş teslimatları

Optimize edilen mağaza siparişini numarasıyla kaydedebilir, gelen adetleri sipariş satırı bazında envantere işleyebilirsiniz. Kalan adetleri iptal edebilir ve iade edilen parçaları envanterden düşebilirsiniz. [Teslimat rehberi](../docs/bom-workflow.md#teslim-alınan-siparişi-envantere-ekleme) · [İptal ve iade](../docs/bom-workflow.md#sipariş-satırını-iptal-etme-veya-iade-kaydetme)

## Teklif takibi ve bildirimler

Arama sonuçlarından teklif kaydedip fiyat ve stok geçmişini, hedef fiyatı ve uygulama içi bildirimleri yönetebilirsiniz. [Rehber](../docs/bom-workflow.md#teklif-takibi-ve-bildirimler)

## Stok dışı parçalar için alternatifler

Karşılanamayan BOM satırında veri sayfasına dayalı bir alternatif seçip sepeti aynı adetle yeniden hesaplayabilirsiniz. [Rehber](../docs/bom-workflow.md#stok-dışı-parçalar-için-alternatifler)

---

## Ekran Görüntüleri (Screenshots)

Görseller güncel React arayüzünden, açıkça etiketli çevrimdışı örnek verilerle alınır. Ürünler, fiyatlar, stoklar ve AI çıktıları gerçek sorgu sonucu değildir. API anahtarı kullanılmaz. [Kayıt betiği ve yeniden üretme adımları](../docs/demos/README.md#uygulama-ekran-görüntüleri)

### 1. Birleştirilmiş Arama (Unified Search)
![Web & Masaüstü UI Arama Ekranı](../.github/screenshots/web_demo_example.png)

### 2. BYOK Yapay Zeka Donanım Ajanı Ekranları
<div align="center">
  <img src="../.github/screenshots/agent_malzeme_listesi.png" width="48%" alt="Ajan Malzeme Listesi" />
  &nbsp;
  <img src="../.github/screenshots/agent_donanim_uyumlulugu.png" width="48%" alt="Ajan Donanım Uyumluluğu" />
  <br/><br/>
  <img src="../.github/screenshots/agent_proje_ihtiyaclari.png" width="48%" alt="Ajan Proje İhtiyaçları" />
  &nbsp;
  <img src="../.github/screenshots/agent_example_cart.png" width="48%" alt="Ajan Sepet Bölüşümü" />
</div>

### 3. Koyu Tema ve Mobil Görünüm

![Güncel uygulamada koyu temalı örnek arama sonuçları](../.github/screenshots/app_dark.png)

<img src="../.github/screenshots/app_mobile.png" width="390" height="844" alt="Güncel uygulamanın mobil arama başlangıç ekranı; örnek veri etiketiyle" />

---

## Yerel Çalıştırma

### Yöntem 1: Masaüstü Uygulaması (Tauri)

```bash
cd app/frontend/
npm ci
npm run desktop:dev    # Geliştirici modunda çalıştırma
npm run desktop:build  # Kurulum paketi oluşturma (.dmg / .app)
```

---

### Yöntem 2: Docker Compose

Tüm sistemi (Frontend + Backend) tek bir komutla ayağa kaldırabilirsiniz:

```bash
cd app/
docker compose up -d
```

- **Web Önyüzü**: [http://localhost:3000](http://localhost:3000)
- **REST API Sunucusu & Swagger**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

### Yöntem 3: Bağımsız Çalıştırma (Lokal)

#### Backend REST API'yi Başlatma
```bash
pip install -e ".[all]"
python app/backend/main.py
```
*(Sunucu http://localhost:8000 üzerinde çalışır)*

#### Frontend Web UI'ı Başlatma
```bash
cd app/frontend/
npm ci
npm run dev
```
*(Arayüz http://localhost:3000 üzerinde çalışır)*

---

## Konteyner & Sunucu Dağıtımı (Docker)

FastAPI REST API `app/backend/Dockerfile` veya `app/docker-compose.yml` yapılandırması ile herhangi bir sunucuda veya Docker ortamında çalıştırılabilir:
- **Docker Compose**: `docker compose up -d`
- **Healthcheck Endpoint**: `/health`

## Veri ve doğrulama sınırları

BOM projeleri, envanter, teslimatlar ve iadeler tarayıcı profilinde tutulur. Takip listesi anahtarı da istemcidedir; teklif geçmişi ve bildirimler sunucudaki SQLite veritabanındadır. Tarayıcı verisini silmekle sunucu verisini silmek aynı işlem değildir.

Depo kökünden frontend kontrolleri:

```bash
cd app/frontend
npm ci
npm test
npm run build
```

Tauri geliştirmesi ayrıca Rust, işletim sisteminin Tauri derleme gereksinimleri ve sidecar ister. `src-tauri/tauri.conf.json` ile `scripts/build_sidecar.py` derleme kaynaklarıdır. [Linux bağımlılık takibi](../docs/desktop-security.md)

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

BOM projects, inventory and deliveries live in the browser profile; offer history lives in server SQLite.

![Web and desktop application](../docs/diagrams/app.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["React interface<br/>Vite web / Tauri desktop"]
    N1["REST API<br/>Python process or sidecar"]
    N0 -->|"REQUEST"| N1
    N2["Search and agent services<br/>core SDK + optional LLM"]
    N1 -->|"DELEGATE"| N2
    N3["Six marketplaces<br/>normalized price and stock"]
    N2 -->|"QUERY"| N3
```

</details>

[Bağımsız HTML diyagramı](../docs/diagrams/app.html)
<!-- explanatory-diagram:end -->
