# React / Tauri arayüzü

Uygulama çalıştırma ve backend kurulumu için [üst dizindeki rehber](../README.md) kullanılabilir. Görsel yön: [DESIGN.md](DESIGN.md). İnceleme ve test kapsamı: [uygulama raporu](../../docs/reports/app-review.md).

```sh
npm run dev
npm run build
npm test
```

Arayüz 3000 portunda açılır; geliştirme API proxy'si 8000 portundaki yerel servise yönlenir. Üretim/Tauri derlemesi varsayılan olarak `http://127.0.0.1:8000` kullanır; `VITE_API_URL` ile değiştirilebilir. Açılışta sağlık ve provider bilgisi alınır; mağaza araması kullanıcı eylemiyle başlar.

## Çevrimdışı tarayıcı testi

Node.js ve Playwright gerekir. İsteğe bağlı test bağımlılığını repo dışında kurabilirsiniz:

```sh
npm install --prefix /tmp/robo-ui-tests playwright@1.65.2
node /tmp/robo-ui-tests/node_modules/playwright/cli.js install chromium
```

Vite açıkken, bu dizinde:

```sh
PLAYWRIGHT_MODULE=/tmp/robo-ui-tests/node_modules/playwright node tests/workspace-browser.cjs
```

`CHROME_PATH`, kurulu Chrome binary'sini kullanır. `APP_TEST_URL` varsayılan `http://127.0.0.1:3000` adresini, `APP_TEST_OUTPUT` varsayılan `/tmp/robo-app-check` ekran kaydı klasörünü değiştirir.

API yanıtları test tarafından üretilir; canlı mağaza veya AI isteği gönderilmez. Pano mock'u sistem panosunu değiştirmez. Test, altı görünümü iki temada ve altı ekran genişliğinde doğrular; davranış kontrollerinin ayrıntısı test dosyası ve inceleme raporundadır. Bu test native Tauri paketleme testi değildir.

Mevcut `npm run lint` betiği ESLint'e başvuruyor, ancak ESLint bağımlılığı/yapılandırması henüz bulunmuyor. TypeScript kontrolü `npm run build` içindedir; başarılı build'i ESLint sonucu olarak raporlamayın.
