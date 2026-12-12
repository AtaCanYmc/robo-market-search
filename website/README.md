# Tanıtım sitesi

`website/`, `.github/workflows/pages.yml` tarafından doğrudan GitHub Pages'e yüklenen statik sitedir. `app/frontend` içindeki React/Tauri uygulamasından ayrıdır. Build, CDN, harici font veya bir API gerektirmez.

## Önizleme

Repo kökünde:

```sh
.venv/bin/python -m http.server 8765 --bind 127.0.0.1 --directory website
```

Tarayıcıda `http://127.0.0.1:8765` adresini açın. `assets/site.css` tasarımı, `assets/site.js` etkileşimleri içerir. JS kapalıyken içerik, navigasyon, CLI örneği ve harici bağlantılar kullanılabilir; etkileşim gerektiren kontroller gizlenir.

Demo verileri kurgusaldır. Buradan canlı mağaza araması veya ödeme yapılmaz. Ekran görüntüleri eski sürüm kayıtlarıdır ve güncel fiyat/mağaza bilgisi sayılmaz. Sürüm numarası ve `x-release-please-version` işaretçisi release-please tarafından yönetilir; aynı satırda kalmalıdır.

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
