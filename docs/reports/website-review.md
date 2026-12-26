# Web sitesi incelemesi ve geliştirme kaydı

Kapsam: GitHub Pages'e yayımlanan `website/`. React/Tauri uygulaması bu çalışmanın kapsamına dahil değildir. İnceleme yerel kaynak kodu ve yerel Chrome önizlemesi üzerinden yapıldı. Canlı GitHub Pages ve Awwwards sayfaları web aracıyla açılamadı; canlı siteye ilişkin görsel veya performans ölçümü iddia edilmiyor. Awwwards ifadesi, kullanıcının verdiği görsel kalite yönü olarak ele alındı; ödül veya puan iddiası değildir.

## Bulgular ve uygulanan karşılıklar

| Öncelik | Önceki sorun                                                                                     | Etki                                                         | Uygulanan çözüm                                                                                      |
| ------- | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| P0      | Demo, serbest metni `innerHTML` içine yerleştiriyordu                                            | HTML/olay işleyicisi enjeksiyonu                             | DOM oluşturma ve `textContent`; boş ve bilinmeyen sorgulara açıklayıcı sonuç durumu                  |
| P1      | Mobilde menü gizleniyor, açma kontrolü bulunmuyordu                                              | Kurulum ve diğer bölümlere erişim zorlaşıyordu               | Native menü düğmesi, `aria-expanded`, Escape, hedefe ve tetikleyiciye odak yönetimi                  |
| P1      | `robo-market`, `robo-market-agent` komutları gerçek console script'leriyle uyuşmuyordu           | İlk kullanım başarısız olabilirdi                            | `robo-search search` ve doğru `[cli]` extra'sı; SDK, Docker ve Homebrew seçenekleri                  |
| P1      | Bilinmeyen aramalara da uydurma ürünler üretiliyordu; AI demosu her isteme aynı cevabı veriyordu | Örneğin yeteneği olduğundan fazla görünebilirdi              | Üç açıkça kurgusal örnekle sınırlı karşılaştırma; sahte AI üretimi yerine kayıtlı uygulama görüntüsü |
| P1      | Tarayıcıda çalışan Tailwind CDN ve harici font bağımlılığı                                       | Ağ kesilince görünüm bozulabilir, açılış yükü artardı        | Yerel CSS ve ertelenmiş yerel JS; sistem fontları                                                    |
| P1      | TR/EN seçici sayfanın yalnızca bazı metinlerini çeviriyordu; belge dili değişmiyordu             | Karışık dil ve tutarsız ekran okuyucu deneyimi               | Tam Türkçe içerik; eksik dil seçici kaldırıldı                                                       |
| P2      | `event.target` globaline bağımlı ekran seçici                                                    | Tarayıcıya ve tıklanan alt öğeye bağımlı davranış            | Her düğmede kendi event listener'ı, `aria-pressed`                                                   |
| P2      | Pano işlemi sonucu kontrol edilmeden başarı bildiriliyordu                                       | Başarısız kopyalama gizleniyordu                             | Clipboard API sonucu bekleniyor; reddedilirse elle kopyalama açıklanıyor                             |
| P2      | Fazla parıltı, gradyan, döngüsel hareket ve teknik terim                                         | Temel fayda ve bir sonraki adım geri planda kalıyordu        | Editoryal tipografi, bakır vurgu, görev odaklı koyu demo, sade kurulum akışı                         |
| P2      | Fiyat, kargo ve AI uyumluluğu için kesin ifadeler                                                | Yanlış beklenti yaratıyordu                                  | Örnek veri, önbellek, mağaza doğrulaması, AI kontrolü ve sağlayıcı ücreti açıklamaları               |
| P2      | İndirmeler için çalışma anında releases API'sinden dosya seçiliyordu                             | API kesintisi/oran sınırı ve yanlış sürüm eşleştirmesi riski | Doğrudan Releases sayfası; mevcut paketlerin sürüme göre değiştiği açıklaması                        |
| P2      | Bazı footer hedefleri eski dosya yollarını işaret ediyordu                                       | Geçersiz hedef riski                                         | Kaynak kodu, mevcut CONTRIBUTING, issues ve docs dizini hedefleri                                    |

## Uygulama planı ve durum

1. **İçerik ve güven: tamamlandı.** Ana değer önerisi, desteklenen altı mağaza, örnek/canlı ayrımı, AI anahtarı gereksinimi, açık kaynak lisansı ve gerçek kurulum komutları.
2. **Görsel sistem: tamamlandı.** Kâğıt/mürekkep/bakır paleti, büyük sans + italik serif başlıklar, farklı bölüm ritimleri, mevcut gerçek ekran kayıtları. Gerekçeler `website/DESIGN.md` içinde.
3. **Etkileşim ve erişim: tamamlandı.** Mobil menü, klavye, azaltılmış hareket, örnek kargo sıralaması, ekran ve kurulum seçicileri, pano hatası, görsel yüklenme/hata durumu, native SSS, JS olmadan temel kullanım.
4. **Doğrulama: tamamlandı.** Aşağıdaki yerel testler ve Chrome ekran kayıtları.

## Sonraki aşama önerileri

Bunlar bu değişiklikte uygulanmayan, ayrı kapsam gerektiren işlerdir:

- **Tamamlandı: güncel uygulama çekimleri.** Arama, BOM, proje gereksinimleri, uyumluluk ve sepet kayıtları yeni React tasarımından alındı. Koyu tema ve mobil görünüm eklendi. Kayıtlar görünür örnek veri etiketi taşır; gerçek anahtar, mağaza veya AI çağrısı kullanılmaz. [Yeniden üretme rehberi](../demos/README.md#uygulama-ekran-görüntüleri).
- **P1: yayında doğrulama.** Yayın sonrasında gerçek URL'de Lighthouse, mobil bağlantı ve paylaşım kartı kontrolü yapılmalı. LCP/INP/CLS için saha verisi toplanmadan hedeflerin sağlandığı söylenmemeli. Özel alan adı kesinleşirse canonical ve mutlak sosyal paylaşım görseli eklenmeli.
- **P2: canlı demo kararı.** İstenirse salt okunur bir arama backend'i ayrıca tasarlanmalı. Oran sınırlama, mağaza kısıtlamaları, maliyet ve hata deneyimi çözülmeden statik örnek canlı gibi sunulmamalı.
- **P2: tam İngilizce sürüm.** İngilizce hedef kitle varsa ayrı, tamamı çevrilmiş sayfa ve `hreflang` kurgusu hazırlanmalı; düğmeler, hatalar, alternatif metinler ve kurulum notları da çevrilmeli.
- **P2: dönüşüm ölçümü.** Kurulum, örnek inceleme ve Releases geçişleri için önce ölçüm ihtiyacı ve gizlilik yaklaşımı belirlenmeli; bu çalışmada izleme servisi eklenmedi.
- **P3: proje hikâyeleri.** İzinli gerçek kullanıcı örnekleri ve doğrulanmış proje çıktıları geldikçe eklenmeli. Kurgusal referans, tasarruf yüzdesi veya müşteri logosu kullanılmamalı.

## Doğrulama

- `make check`: Ruff format, lint ve pre-commit mypy başarılı.
- `make test`: **292 test başarılı**.
- `node --check website/assets/site.js`: başarılı.
- `website/tests/browser.cjs`: gerçek headless Chrome'da başarılı. Test bağımlılığının nasıl kurulacağı `website/README.md` içinde.
- Altı genişlikte taşma kontrolü ve ekran kaydı: **320, 375, 390, 768, 1024, 1440 px**. Masaüstü ve mobil görüntüler gözle incelendi.
- Tüm demo senaryoları, kargo anahtarı, sıralama, boş/bilinmeyen/HTML girdisi; dört görsel ve dört kurulum modu; pano başarı ve hata dalları; dört SSS; tüm sayfa içi hedefler; mobil menü/Escape/odak; klavye atlama bağlantısı; azaltılmış hareket ve JS kapalı görünüm test edildi.
- Pano başarı/hata testi mock ile yapılır; sistem panosu değiştirilmez. Görsel isteği bilerek kesilerek hata mesajı ve aynı düğmeyle yeniden deneme doğrulandı. Varsayılan görünümdeki görünür DOM metinleri, hesaplanan ön/arka plan renkleriyle AA kontrast eşiklerine karşı tarandı ve geçti. Görsellere gömülü yazılar bu taramaya dahil değildir. Yerel kaynaklarda beklenmeyen başarısız HTTP yanıtı ve JavaScript page error görülmedi.
- Python SDK örneği mock aramayla çalıştırıldı; CLI komutu ve parametreleri `--help` ve gerçek kaynak koduyla karşılaştırıldı. Docker build'i ve dış mağazalara canlı arama bu çalışmada çalıştırılmadı.
- Lighthouse, gerçek kullanıcı Web Vitals verisi, Safari/Firefox ve harici bağlantılarda hedef hizmet erişimi ölçülmedi. Otomatik taşma kontrolü ve klavye testi tam WCAG uygunluk denetimi yerine geçmez.

## Antislop teslim kontrolü

Aşağıdaki kontrol kaynak incelemesi, tasarım gerekçeleri ve yukarıdaki yerel testlerin kapsamıyla sınırlıdır.

| Kural    | Durum / somut kanıt                                                                                                                                                                     |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| R-01     | PASS: gradyan/parıltı yok; palet ve koyu demo yüzeyinin amacı DESIGN.md'de.                                                                                                             |
| R-02     | PASS: yazılan UI metninde uzun tire veya pazarlama kalıbı yok.                                                                                                                          |
| R-03     | PASS: altı genişlikte taşma testi; menü ve 44 px eylem alanları.                                                                                                                        |
| R-04     | PASS: ikon kütüphanesi ve dekoratif emoji yok; okların yön/harici hedef anlamı belgeli.                                                                                                 |
| R-05     | PASS: tipografi, karşılaştırma satırları, metin akışı, görüntü ve kurulum farklı kompozisyonlar.                                                                                        |
| R-06     | PASS: sans/serif/monospace kullanım amacı DESIGN.md'de.                                                                                                                                 |
| R-07     | PASS: dekoratif arka plan ızgarası yok.                                                                                                                                                 |
| R-08     | PASS: oklar sayfa içi hareket veya harici bağlantıya yön gösteriyor.                                                                                                                    |
| R-09     | PASS: başlık üstünde dekoratif pill/badge yok.                                                                                                                                          |
| R-10     | PASS: cam/backdrop blur yok.                                                                                                                                                            |
| R-11     | PASS: düğme, alan ve yüzeylerde pill biçimi yok.                                                                                                                                        |
| R-12     | PASS: gölge kullanılmıyor.                                                                                                                                                              |
| R-13     | PASS: glow ve yanıp sönen durum ışığı yok.                                                                                                                                              |
| R-14     | PASS: özellik kart ızgarası yerine iş akışı metni.                                                                                                                                      |
| R-15     | PASS: karşılaştırmayı incele, kurulum yöntemini seç, sürümleri aç gibi belirli eylemler.                                                                                                |
| R-16     | PASS: dayanaksız devrimsel/hız/başarı ifadeleri kaldırıldı.                                                                                                                             |
| R-17     | PASS: altı mağaza kayıtlı provider'larla doğrulanmış; tüm örnek fiyatlar kurgusal etiketi taşıyor.                                                                                      |
| R-18     | PASS: müşteri/referans/yorum uydurulmadı; mağazalar desteklenen kaynaklar olarak sunuluyor.                                                                                             |
| R-19     | PASS: kısa açılış ve hover geçişleri; döngü yok; reduced-motion testi başarılı.                                                                                                         |
| R-20     | PASS: parçadan projeye söylemi, gerçek araç kayıtları ve tedarik karşılaştırması ürüne özgü odak.                                                                                       |
| R-21     | PASS: okuma/kurulum odaklı açık tema; görev yüzeyi olarak koyu demo.                                                                                                                    |
| R-22     | PASS: genel illüstrasyon yok; mevcut ürün kayıtları kullanıldı.                                                                                                                         |
| R-23     | PASS: kullanıcının site geliştirme yetkisi içinde mevcut içerik yeniden düzenlendi; yeni görsel kimlik varlığı/kişi/istatistik üretilmedi; örnek tutarlar etiketli.                     |
| R-24     | PASS: tüm sayfa içi bağlantı hedefleri test edildi; harici hedefler gerçek repo/ürün adresleri.                                                                                         |
| R-25     | PASS: varsayılan görünür DOM metinleri hesaplanan renklerle 4,5:1 normal / 3:1 büyük yazı eşiklerini geçti. Görünür focus stilleri mevcut. Tam erişilebilirlik sertifikası iddiası yok. |
| R-26     | PASS: tüm yerel etkileşimler tarayıcıda çalıştırıldı; JS yokken çalışmayan kontroller gizli.                                                                                            |
| R-27     | PASS: bilinmeyen/boş sorgu, pano hatası ve görsel yükleme/hata durumları; demo senkron olduğundan yapay yükleme yok.                                                                    |
| R-28     | PASS: gerçek kullanım, stok, AI ve lisans soruları; native details testleri başarılı.                                                                                                   |
| R-29     | PASS: kâğıt/mürekkep nötrleri ve bakır ailesi; örnek seçiminin zeytin yüzeyi koyu nötr tonunun devamı.                                                                                  |
| R-30     | PASS: bir site kopyalanmadı; mevcut ürün ve kullanıcı brief'inden türetilen yön.                                                                                                        |
| R-31     | PASS: tipografi, renk, kompozisyon, görsel ve hareket gerekçeleri DESIGN.md'de.                                                                                                         |
| R-32     | PASS: native kontroller, focus-visible, Tab/Enter/Escape ve menü odak testleri.                                                                                                         |
| R-33     | PASS: HTML/CSS/JS doğrudan kaynakta; kaynak değiştiren runtime script yok.                                                                                                              |
| R-34     | PASS: tek desteklenen tema tutarlı; çalışmayan tema seçici yok.                                                                                                                         |
| R-35     | PASS: HTTP üzerinden Chrome'da açıldı; yerel kontrollerin tıklama/klavye kayıtları test betiğinde.                                                                                      |
| R-36     | PASS: ölçülmemiş Lighthouse, hız, tasarruf veya güvenlik iddiası yok.                                                                                                                   |
| R-37     | PASS: ENERGY 3 / RHYTHM 3 / MOTION 2 uygulamadan önce açıklandı ve DESIGN.md'de kaydedildi.                                                                                             |
| R-38     | PASS: eski görüntü, örnek veri, AI çıktısı ve son mağaza doğrulaması açıkça ayrılıyor.                                                                                                  |
| R-39     | PASS: lang/title/landmark, tek h1, görünür label, alt metin, native kontrol, cursor ve motion tercihi.                                                                                  |
| R-40     | PASS: boyutlu/aspect-ratio görüntüler, hero fetchpriority high, aşağıda lazy, deferred yerel JS; harici render-blocking script yok.                                                     |
| Canlılık | PASS: ana tipografik odak, indeks/italik motif, yapısal boşluk, seçili bakır vurgu ve değişen ritim ekran kayıtlarında.                                                                 |
| C-1–C-5  | PASS: karar gerekçeleri kayıtlı; işlevler testli; bölümler gerçek içeriğe dayanıyor; hata/mobil/JS kapalı durumları var; iddialar kaynak veya örnek etiketi taşıyor.                    |
