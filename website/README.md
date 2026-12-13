# Tanıtım sitesi

`website/`, `.github/workflows/pages.yml` tarafından SEO doğrulaması sonrası GitHub Pages'e yüklenen statik sitedir. Yayın paketinden testler ve iç Markdown belgeleri çıkarılır. `app/frontend` içindeki React/Tauri uygulamasından ayrıdır. Frontend build, CDN, harici font veya bir API gerektirmez.

## Önizleme

Repo kökünde:

```sh
.venv/bin/python -m http.server 8765 --bind 127.0.0.1 --directory website
```

Tarayıcıda `http://127.0.0.1:8765` adresini açın. `assets/site.css` tasarımı, `assets/site.js` etkileşimleri içerir. JS kapalıyken içerik, navigasyon, CLI örneği ve harici bağlantılar kullanılabilir; etkileşim gerektiren kontroller gizlenir.

Demo verileri kurgusaldır. Buradan canlı mağaza araması veya ödeme yapılmaz. Uygulama ekranları güncel React arayüzünden etiketli örnek verilerle kaydedilir; fiyat ve stoklar gerçek sorgu sonucu değildir. CLI görseli arşiv kaydıdır. [Görselleri yeniden üretme](../docs/demos/README.md#uygulama-ekran-görüntüleri). Sürüm numarası ve `x-release-please-version` işaretçisi release-please tarafından yönetilir; aynı satırda kalmalıdır.

## Tarayıcı testi

Node.js ve Playwright gerekir. İsteğe bağlı test bağımlılıklarını repo dışında kurabilirsiniz:

```sh
npm install --prefix /tmp/robo-website-tests playwright@1.65.2
node /tmp/robo-website-tests/node_modules/playwright/cli.js install chromium
```

Önizleme sunucusu açıkken, repo kökünde:

```sh
PLAYWRIGHT_MODULE=/tmp/robo-website-tests/node_modules/playwright node website/tests/browser.cjs
```

Sistemdeki Chrome'u kullanmak için `CHROME_PATH` ortam değişkenini ayarlayın. `SITE_URL` önizleme adresini, `WEBSITE_TEST_OUTPUT` ekran görüntüsü klasörünü değiştirir. Varsayılan kayıt yeri `/tmp/robo-website-check` olur.

Test; kargo sıralamasını, tüm örnekleri, boş/bilinmeyen/HTML girdisini, görsel ve kurulum seçicilerini, pano başarı/hata dallarını, SSS'yi, sayfa içi bağlantıları, altı genişliği (320/375/390/768/1024/1440), mobil menüyü, Escape ve odak yönetimini, klavyeyle içerik atlamayı, azaltılmış hareketi ve JS kapalı görünümü doğrular. Pano için test nesnesi kullanır; sistem panosunu değiştirmez. Harici sitelerin erişilebilirliği veya mağaza fiyatlarının doğruluğu bu yerel testin kapsamı değildir.

Tasarım gerekçeleri, bulgular, sonraki işler ve teslim kontrolü: [site incelemesi](../docs/website-review.md).

Plugin bölümünün klavye, mobil, gerçek bağlantı hedefleri ve tasarım teslim kontrolü: [plugin web doğrulaması](../docs/plugin-web-delivery.md).

## SEO

`#plugins` bölümü yerleşik mağazalar ile harici Python paketlerini ayırır; çalıştırılabilir çevrimdışı örnek, açık etkinleştirme, yeniden başlatma ve native sidecar paketleme sınırlarını açıklar. İçerik JS kapalıyken de görünür. Geliştirme ve masaüstü kurulum ayrıntıları depodaki gerçek belgelere bağlanır. Kaynak depodaki SDK örneği, yayımlanmış her eski masaüstü sürümünde plugin bulunduğu anlamına gelmez.

Yayın adresi `https://atacanymc.com.tr/robo-market-search/` olarak GitHub Pages ayarlarından doğrulanmıştır. Canonical, sitemap ve JSON-LD aynı adresi kullanır. Alan adı değişirse bu dosyalar ve SEO testindeki `PUBLISHED_URL` birlikte güncellenmelidir.

```sh
.venv/bin/python website/tests/test_seo.py
```

Bu testin ek bağımlılığı yoktur ve Pages yayınından önce CI'da çalışır. Testler URL/şema/görsel tutarlılığını denetler; sıralama veya indekslenme garantisi vermez. Alan adı kökündeki robots.txt kapsamı ve Search Console adımları: [SEO kaydı](../docs/website-seo.md).
