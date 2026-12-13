# Native plugin doğrulaması

13 Aralık 2026 tarihinde macOS Apple Silicon üzerinde kaynak depodan PyInstaller sidecar, Tauri `.app` ve DMG üretildi. Çevrimdışı örnek paket build ortamına kuruldu ve `--store-plugin examplecomponents` ile binary'ye dahil edildi. Bu örneğin ürünleri, fiyatları ve kargo kuralları test verisidir.

## Tekrarlanabilir build

Depo geliştirme ortamı, PyInstaller ve Tauri/Rust gereksinimleri hazırken:

```sh
uv pip install --python .venv/bin/python --no-deps ./examples/store-plugin
PYINSTALLER_CONFIG_DIR=/tmp/robo-native-pyinstaller .venv/bin/python scripts/build_sidecar.py --store-plugin examplecomponents
cd app/frontend
npm ci
VITE_API_URL=http://127.0.0.1:8000 npm run tauri -- build --bundles app,dmg --ci --config '{"bundle":{"macOS":{"signingIdentity":"-"}}}'
```

Yerel standart çıktı `app/frontend/src-tauri/target/release/bundle/macos/RoboMarketSearch.app`, disk görüntüsü `app/frontend/src-tauri/target/release/bundle/dmg/RoboMarketSearch_1.13.0_aarch64.dmg` konumundadır. Dosya adındaki sürüm build sırasında release-please tarafından yönetilen mevcut sürümden alınır; sürüm elle artırılmadı. Bunlar yerel build çıktılarıdır; GitHub Release'e yüklenmedi ve Apple notarization uygulanmadı.

Son `.app` paketi yerel ad-hoc imzalıdır; `codesign --verify --deep --strict` kontrolünden geçti. DMG, `hdiutil verify` ile doğrulandı. Noter onayı olmaması nedeniyle bunlar bir Apple Developer ID dağıtımının yerini tutmaz.

Bu yerel DMG'nin SHA-256 değeri:

```text
58261f5e10e6eb4264ec4bfb391a514a4283df093f02bdf521ddf9632b39aed3
```

Plugin etkin başlatma için seçimi sidecar'ın ortamına aktarın. Depo kökünden macOS örneği:

```sh
HOST=127.0.0.1 ROBO_STORE_PLUGINS=examplecomponents \
  app/frontend/src-tauri/target/release/bundle/macos/RoboMarketSearch.app/Contents/MacOS/robo-market-search-desktop
```

Cold-start sırasında backend hazırlanırken bağlantı penceresi görünebilir. Çevrimiçi durumuna geçtikten sonra çalışma alanına dönün. Ardından farklı terminalde:

```sh
.venv/bin/python scripts/verify_native_plugin_demo.py
```

Bu kontrol yalnızca yerel API metadata'sını ve tek örnek sağlayıcıyı sorgular; gerçek mağazalarda arama yapmaz. Native arayüzden genel arama ve sepet hesabı ise yerleşik mağazaları da sorgular. Başka bir API kullanılıyorsa `--api-url` ile açıkça seçin.

## Gözlenen sonuçlar

| Kontrol | Sonuç |
| --- | --- |
| Kaynak dizin dışında frozen sidecar | 7 sağlayıcı; örnek entry point ve JSON paket verisi bulundu |
| Native başlangıç | `.app` içindeki `robo-backend` otomatik başlatıldı; bağımsız Python API gerekmiyor |
| Native arama ve tablo | `LM358N DIP-8 (offline fixture)`, `Example Components (offline fixture)` ve 12,50 TL doğru göründü |
| Native kargo ayarları | Örnek mağaza için 10 TL kargo, 100 TL ücretsiz kargo eşiği |
| Native sepet | 2 adet LM358N: 25 TL ara toplam + 10 TL kargo = 35 TL |
| Stok sözleşmesi | LM358N doğrulanmış; BME280 bilinmeyen stok olarak korundu |
| Sağlık ve katalog yenileme | Plugin adı ve başarılı arama olayları göründü; yenileme çalıştı |
| Tema | Native açık ve koyu tema kontrol edildi |
| Uygulamadan çıkış | Sidecar ve PyInstaller worker süreç grubu sonlandırıldı; API portu kapandı |
| Plugin kapalı yeniden açılış | Aynı binary'de boş seçimle native UI ve API yalnızca 6 yerleşik sağlayıcı gösterdi |

Native UI testi, mevcut uygulama profilini etkilememek için `com.robomarket.search.plugintest` kimliğiyle ayrıca üretilen `RoboMarketSearch Plugin Test.app` üzerinde yürütüldü. Standart paket aynı frontend/Rust kaynakları ve aynı plugin içeren sidecar ile üretildi.

## Başlangıç ve kapanış düzeltmeleri

Tauri, `externalBin` dosyasını ana executable'ın yanına `robo-backend` adıyla koyar. Önceki launcher `binaries/robo-backend` yolunu kullanıyor; komut nesnesi oluşturulurken hata vermediği için fallback, spawn hatasını yakalamıyordu. Launcher artık paket içindeki adı kullanır.

Rust üzerinden başlatılan sidecar handle'ı uygulama state'inde tutulur. Uygulamadan çıkışta yalnızca PyInstaller bootloader değil, worker dahil süreç grubu kapatılır. Böylece yeniden açılışta eski plugin seçimini kullanan bir backend portu meşgul etmez.

## Sınırlar

Bu doğrulama macOS ARM64 içindir; Windows/Linux binary'leri bu ortamda test edilmedi. Örnek pluginin başarılı olması canlı mağaza ayrıştırıcılarının güncelliğini kanıtlamaz. Native genel arama sırasında bazı yerleşik mağazalar schema drift bildirdi; bunlar örnek pluginin paketlenmesi veya hesap sonucundan ayrıdır. Harici pluginler güvenilen Python kodudur; bu paketleme bir sandbox sağlamaz.
