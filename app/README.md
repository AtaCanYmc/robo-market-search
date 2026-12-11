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

1. **Sepet Optimizasyonu** ekranında **CSV veya KiCad BOM içe aktar** alanından UTF-8 dosyanızı seçin.
2. **Parça adı sütunu** ve **Adet sütunu** seçimlerini kontrol edin. KiCad dışa aktarımındaki `Value` ve `Qty` gibi tanınan başlıklar önerilir. Parça kodunuz ayrı bir sütundaysa onu seçebilirsiniz. Adet sütunu bulunmayan bir dosyada **Her satır için 1 adet** seçeneğini kullanın.
3. Önizlemede adları ve adetleri kontrol edin. **Sepeti bu listeyle değiştir** düğmesi sepetteki mevcut satırların yerine dosyadaki satırları koyar. Dosya sırası ve tekrarlanan parçalar korunur.
4. **Sepeti Optimize Et** ile mevcut stok ve kargo hesabını çalıştırın.

CSV veya TSV dosyasında ilk dolu satır sütun başlıklarını içermeli. Virgül, noktalı virgül ve sekme ayracı desteklenir. Başlıklı bir CSV örneği:

```csv
Parça Adı,Adet
ESP32-WROOM,2
ESP32-WROOM,3
5V Röle,1
```

KiCad şema editöründe **Edit Symbol Fields → Export** üzerinden CSV veya TSV dışa aktarabilirsiniz. Sürümünüze göre dışa aktarma ayarlarında satın almayacağınız DNP parçalarını hariç tutun. Eski XML BOM çıktısında her bileşen bir satır ve bir adet olarak açılır. `Value`, `Reference`, `Footprint` ve varsa MPN gibi özel alanlar eşleme menüsünde görünür. [KiCad BOM dışa aktarma kılavuzu](https://docs.kicad.org/10.0/en/eeschema/eeschema.html)

Dosya sınırı 1 MiB ve sepet başına 50 parça satırıdır. Adet için 1–1.000.000 aralığında tam sayı gerekir. Geçersiz satırlar önizlemede işaretlenir ve dosya düzeltilene veya uygun sütun seçilene kadar mevcut sepet korunur. Dosya tarayıcıda okunur. Optimizasyon isteği yalnızca sepetteki parça adlarını, adetleri ve kargo ayarlarını gönderir.

BOM ayrıştırma testlerini Node.js 22.18 veya üzeriyle `app/frontend` dizininde `npm test` komutuyla çalıştırabilirsiniz.

---

## Teklif takibi ve bildirimler

1. Parça arama sonuçlarında **Teklifi takip et** zilini seçin. Teklif mağazası ve ürün bağlantısıyla kaydedilir.
2. **Takip Listesi** ekranında dilerseniz TL cinsinden bir **Hedef fiyat** kaydedin. Alanı boş bırakarak fiyat bildirimini kapatabilirsiniz. Stok dönüşü takip edilen tüm teklifler için izlenir.
3. **Fiyat ve stok geçmişi** son değişimleri gösterir. Fiyat hedefe veya altına ilk kez geçtiğinde ve stok yoktan vara döndüğünde uygulama içi **Bildirimler** bölümüne birer kayıt gelir. Bildirimi okundu olarak işaretleyebilirsiniz.

İlk doğrulanmış gözlem başlangıç noktasıdır. Fiyat hedefin altında veya stok durumu aynı kaldığı sürece aynı bildirim tekrar oluşmaz. Mağaza yanıt vermezse veya arama sonuçları kaydedilen bağlantıyı içermiyorsa son doğrulanmış değer korunur. Takipten çıkarmak teklifin geçmişini ve bildirimlerini siler.

REST API çalıştığı sürece tarayıcı kapalıyken de kontroller sürer. Web arayüzü açıkken okunmamış bildirimleri gösterir. Takip listesi tarayıcı profilinde saklanan erişim anahtarına bağlıdır. Kontrol aralığı ve SQLite dosyasının konumu sunucudan ayarlanabilir. [Sunucu ayarları](../docs/configuration.md#saved-offers-and-notifications)

---

## Stok dışı parçalar için alternatifler

Arama sonuçlarında stok dışı bir parçanın veya sepette karşılanamayan bir satırın yanındaki **Alternatifleri incele** düğmesini kullanın. Üretici parça numarasını paket son ekiyle birlikte kontrol edin. Devrenin besleme gerilimini biliyorsanız volt cinsinden girin. Gerilim boş bırakıldığında adayın aralığı referans parçanın önerilen besleme aralığının tamamını kapsamalıdır.

İlk katalog, belirli **74HC595** kaydırma yazmaçlarını ve **74HC14** Schmitt tetikleyicili eviricileri kapsar. Adaylar aynı lojik ailesi, paket ve numaralandırılmış pin işlevleri üzerinden eşleştirilir. Örneğin `SN74HC595D` için dar SOIC-16 paketli `CD74HC595M` ve `74HC595D` adaydır. Genel aile adı `74HC595` tek başına paket seçmek için yetersizdir. [TI SN74HC595](https://www.ti.com/lit/ds/symlink/sn74hc595.pdf) · [TI CD74HC595](https://www.ti.com/lit/ds/symlink/cd74hc595.pdf) · [Nexperia 74HC595](https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf) · [TI SN74HC14](https://www.ti.com/lit/ds/symlink/sn74hc14.pdf) · [Nexperia 74HC14](https://assets.nexperia.com/documents/data-sheet/74HC_HCT14.pdf)

Her karşılaştırma üretici veri sayfalarını, pin işlevlerini ve devreye bağlı olarak doğrulanması gereken giriş eşiklerini, çıkış yükünü, zamanlamayı, çalışma sıcaklığını ve PCB ayak izi toleranslarını gösterir. Teknik adaylar, mağaza stoğu doğrulanamadığında da gösterilir. Sepetten açılan karşılaştırmalarda mağaza teklifi, gerekli satır adedini karşılayabilmelidir. Çok adetli bir satır için kesin stok adedi gerekir.

Sepette, uygun stok teklifi bulunan adayın yanındaki **Bu alternatifle değiştir** düğmesini seçin. Yalnızca ilgili BOM satırının parça kodu değişir. Adet, sıralama, tekrarlanan diğer satırlar ve kargo ayarları korunur. Sepet otomatik olarak yeniden hesaplanır ve mağazalar seçilen üretici parça numarası için tekrar kontrol edilir. Seçilen parça artık yeterli stokta değilse satır eksik olarak gösterilir. Bir hesaplama hatasında seçim listede kalır ve **Sepeti Optimize Et** ile tekrar denenebilir.

---

## Ekran Görüntüleri (Screenshots)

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

---

## Yerel Çalıştırma

### Yöntem 1: Masaüstü Uygulaması (Tauri)

```bash
cd app/frontend/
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
cd app/backend/
python main.py
```
*(Sunucu http://localhost:8000 üzerinde çalışır)*

#### Frontend Web UI'ı Başlatma
```bash
cd app/frontend/
npm run dev
```
*(Arayüz http://localhost:3000 üzerinde çalışır)*

---

## Konteyner & Sunucu Dağıtımı (Docker)

FastAPI REST API `app/backend/Dockerfile` veya `app/docker-compose.yml` yapılandırması ile herhangi bir sunucuda veya Docker ortamında çalıştırılabilir:
- **Docker Compose**: `docker compose up -d`
- **Healthcheck Endpoint**: `/health`
