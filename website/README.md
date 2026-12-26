# Tanıtım sitesi

`website/`, `.github/workflows/pages.yml` tarafından SEO doğrulaması sonrası GitHub Pages'e yüklenen statik sitedir. Yayın paketinden testler ve iç Markdown belgeleri çıkarılır. `app/frontend` içindeki React/Tauri uygulamasından ayrıdır. Frontend build, CDN veya harici font gerektirmez. İçerik ve demolar yereldir; cihazınıza uygun masaüstü yükleyicilerini listelemek için isteğe bağlı GitHub Releases API isteği yapılır.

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

Test; kargo sıralamasını, tüm örnekleri, boş/bilinmeyen/HTML girdisini, görsel ve kurulum seçicilerini, pano başarı/hata dallarını, SSS'yi, sayfa içi bağlantıları, 320 ile 1440 px arasındaki altı genişliği (320/375/390/768/1024/1440), mobil menüyü, Escape ve odak yönetimini, klavyeyle içerik atlamayı, azaltılmış hareketi ve JS kapalı görünümü doğrular. Pano için test nesnesi kullanır; sistem panosunu değiştirmez. Harici sitelerin erişilebilirliği veya mağaza fiyatlarının doğruluğu bu yerel testin kapsamı değildir.

Tasarım gerekçeleri, bulgular, sonraki işler ve teslim kontrolü: [site incelemesi](../docs/reports/website-review.md).

Plugin bölümünün klavye, mobil, gerçek bağlantı hedefleri ve tasarım teslim kontrolü: [plugin web doğrulaması](../docs/reports/plugin-web-delivery.md).

## SEO

`#plugins` bölümü yerleşik mağazalar ile harici Python paketlerini ayırır; çalıştırılabilir çevrimdışı örnek, açık etkinleştirme, yeniden başlatma ve native sidecar paketleme sınırlarını açıklar. İçerik JS kapalıyken de görünür. Geliştirme ve masaüstü kurulum ayrıntıları depodaki gerçek belgelere bağlanır. Kaynak depodaki SDK örneği, yayımlanmış her eski masaüstü sürümünde plugin bulunduğu anlamına gelmez.

Yayın adresi `https://atacanymc.com.tr/robo-market-search/` olarak GitHub Pages ayarlarından doğrulanmıştır. Canonical, sitemap ve JSON-LD aynı adresi kullanır. Alan adı değişirse bu dosyalar ve SEO testindeki `PUBLISHED_URL` birlikte güncellenmelidir.

```sh
.venv/bin/python website/tests/test_seo.py
```

Bu testin ek bağımlılığı yoktur ve Pages yayınından önce CI'da çalışır. Testler URL/şema/görsel tutarlılığını denetler; sıralama veya indekslenme garantisi vermez. Alan adı kökündeki robots.txt kapsamı ve Search Console adımları: [SEO kaydı](../docs/reports/website-seo.md).

## Cihaza uygun indirme

`assets/downloads.mjs` işletim sistemini tarayıcıdan, mevcutsa işlemci mimarisini Client Hints üzerinden yerel olarak belirler. Bu bilgiler saklanmaz veya bir analiz servisine gönderilmez. Son kararlı `vX.Y.Z` uygulama release’inin gerçek desktop asset’leri gösterilir; ayrı SDK release’leri, CLI dosyaları ve updater arşivleri dışarıda bırakılır.

Mimari biliniyorsa uyumlu DMG, Windows EXE/MSI veya Linux AppImage doğrudan açılır. Safari Apple Silicon cihazlarda da Intel bildirebildiği için Mac mimarisi tahmin edilmez; kullanıcı paketini seçer. İşletim sistemi her zaman elle değiştirilebilir. Paket yoksa GitHub sürümleri bağlantısı; API hatasında aynı bağlantı ve tekrar deneme sunulur. JS kapalıyken GitHub bağlantısı çalışır.

```sh
node --test website/tests/downloads.test.mjs
PLAYWRIGHT_MODULE=/tmp/robo-website-tests/node_modules/playwright node website/tests/downloads-browser.cjs
```

Tarayıcı testi Windows, iki Mac mimari durumu, Linux hata/tekrar deneme, yalnızca CLI içeren release, iPad, klavye ve sistem değiştirmeyi fixture yanıtlarıyla doğrular; gerçek yükleyici indirmez. [Teslim kontrolü](../docs/reports/website-download-delivery.md).

## Docker / GHCR

Docker / GHCR kurulum seçeneği depoyu klonlamak yerine yayımlanmış `ghcr.io/atacanymc/robo-market-search:latest` API imajını başlatır. Komut `/data` için kalıcı volume kullanır; notta API dokümantasyonu ve imajın kapsamı açıklanır. Paket sayfası ve hosting rehberi bağlantıları JS kapalıyken de görünür. amd64/arm64 desteği registry manifestinden doğrulanmıştır. İmajın kendisi tanıtım sitesinin yayın paketine dahil edilmez.
