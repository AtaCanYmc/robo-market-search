# Plugin web bölümü teslim kontrolü

13 Aralık 2026. Kapsam: tanıtım sitesinin `#plugins` bölümü, bu bölüme navigasyon ve kaynak belge bağlantıları. Görsel yön `website/DESIGN.md` içindeki teknik yayın kimliğidir: ENERGY 3 / RHYTHM 3 / MOTION 2. Yeni logo, görsel veya ikon üretilmedi.

Kanıtlar: `python website/tests/test_seo.py` ile 8 kontrol; `website/tests/browser.cjs` ile masaüstü/mobil tarayıcı regresyonu. Test kayıtları `/tmp/robo-website-check` altındadır. Bölüm ekran görüntülerinde sticky header ve skip-link yalnızca kayıt sırasında gizlenir; normal menü ve odak davranışı ayrıca test edilir. GitHub bağlantılarının klavye aktivasyonu testte navigasyon yakalanarak doğrulanır; hedef kaynak dosyaların depoda bulunduğu kontrol edilir. Harici sitelerin erişilebilirliği ve canlı SEO sıralaması ölçülmedi.

## Hard Gate

- R-02 PASS: yeni bölüm metninde em dash kullanılmadı; doğrudan HTML incelemesi.
- R-03 PASS: tarayıcı testi 320/375/390/768/1024/1440 px genişliklerde yatay taşma bulmadı.
- R-17 PASS: yeni bölümde kullanıcı, performans veya başarı istatistiği yok; altı yerleşik mağaza registry sözleşmesiyle doğrulandı.
- R-18 PASS: referans, yorum veya hayali müşteri eklenmedi; kaynak HTML kontrol edildi.
- R-23 PASS: kullanıcı plugin bölümü istedi; yalnızca bu gerçek bölüme navigasyon eklendi, yeni görsel varlık yok.
- R-24 PASS: `#plugins` hedefi SEO testinde mevcut; üç GitHub bağlantısı gerçek rehber/örnek/app kaynaklarına işaret ediyor.
- R-25 PASS: browser regresyonunun AA kontrast kontrolü yeni bölüm dahil geçti.
- R-26 PASS: bölüm navigasyonu gerçek anchor; iki açıklama native `details`; rehber bağlantıları gerçek `href` kullanıyor.
- R-27 PASS: yeni bölüm statik; mevcut demo boş/hata ve görsel yükleme/hata/tekrar deneme testleri geçti.
- R-28 PASS: yeni açıklamalar açık etkinleştirme ve frozen masaüstü paketleme sorularına cevap veriyor; ürün sözleşmesiyle karşılaştırıldı.
- R-32 PASS: açıklamalar tıklama ve Enter ile açılıp kapandı; üç rehber bağlantısı klavyeyle etkinleştirildi; menü/Escape/odak kontrolleri geçti.
- R-33 PASS: HTML/CSS doğrudan kaynak dosyalarında; runtime patch veya CSS üreten script yok.
- R-34 PASS: tanıtım sitesi tasarım yönüne göre tek açık tema; çalışmayan tema seçici eklenmedi.
- R-35 PASS: yerel site çalıştırıldı; yeni anchor, iki açıklama ve üç rehber bağlantısı tarayıcı regresyonunda etkinleştirildi.
- R-36 PASS: güvenlik/performans garantisi yok; sandbox olmadığı ve örneğin test verisi kullandığı açıkça yazıyor.
- R-37 PASS: mevcut DESIGN yönü ve 3/3/2 düzeyleri geliştirme öncesinde uygulandı.
- R-38 PASS: `BaseStore`, entry point, ortam ayarı ve build parametresi gerçek kaynaklarla eşleşiyor; fixture niteliği görünür.
- R-39 PASS: native bağlantı/summary, mevcut focus/hover stilleri, Türkçe belge dili ve azaltılmış hareket davranışı korundu; tarayıcı kontrolleri geçti.
- R-40 PASS: bölüm yeni medya veya üçüncü taraf script yüklemiyor; mevcut hero boyutları/önceliği SEO testinde doğrulandı. Ölçülmemiş hız puanı raporlanmadı.

## Purpose Gate

- R-01 PASS: yeni gradient veya glow yok; mevcut kâğıt/mürekkep paleti kullanılıyor.
- R-04 PASS: yeni ikon veya emoji yok; bölümün işi metin ve komutlarla anlatılıyor.
- R-06 PASS: monospace yalnızca Python/terminal tanımlayıcıları ve çalıştırılabilir örnekte; tipografi gerekçesi DESIGN'da.
- R-07 PASS: arka plan ızgarası veya dekoratif desen eklenmedi.
- R-08 PASS: üç ok harici belge hedefini belirtir; mevcut `.text-link` dili ve DESIGN gerekçesi kullanılır.
- R-09 PASS: yeni rozet veya kapsül eklenmedi; bölüm indeksi sayfa sırasını bildirir.
- R-10 PASS: yeni blur/glass efekti yok; CSS kaynak kontrolü.
- R-12 PASS: yeni gölge yok; kod paneli mevcut düz yüzeyi kullanıyor.
- R-13 PASS: yeni glow yok; CSS kaynak kontrolü.
- R-14 PASS: aynı boyutlu özellik kartları yerine paket türlerini ayıran açıklama listesi ve gerçek örnek kullanıldı.
- R-19 PASS: yeni animasyon yok; mevcut hareket tercihi tarayıcı testinde doğrulandı.
- R-22 PASS: yeni illüstrasyon yok; örnek doğrudan çalıştırılabilir kaynak kodu.

## Liveliness

- Dials PASS: ENERGY 3 / RHYTHM 3 / MOTION 2 mevcut tasarım yönünde açık.
- Rhythm PASS: ürün gösterimi ve kurulumdan sonra açıklama listesi/kod örneği geliyor; kart ızgarası tekrar edilmedi.
- Focal point PASS: büyük iki satırlı başlık bölümün giriş odağı; desktop ve mobil bölüm ekranları incelendi.
- Whitespace PASS: açıklama/kod ayrımı ve açılır sınırlar arasında işlevsel boşluklar var; DESIGN'da gerekçesi kayıtlı.
- Accent PASS: mevcut bakır bağlantı/focus vurgusu korundu; ek vurgu rengi eklenmedi.
- Motif PASS: bölüm indeksi ve italik ikinci başlık satırı mevcut teknik yayın motifini sürdürüyor.
- Design Read PASS: geliştirici kitlesi ve teknik yayın dili geliştirme öncesi ilan edildi; DESIGN kaydı mevcut.

## Craftsmanship ve Quality Locks

- C-1 PASS: bölüm konumu, açıklama listesi ve kod panelinin gerekçeleri DESIGN'a eklendi.
- C-2 PASS: yeni navigasyon, iki disclosure ve üç bağlantı tarayıcıda çalıştırıldı.
- C-3 PASS: kullanıcı plugin sistemini anlatan içerik istedi; bölüm paketleme/etkinleştirme kararlarını açıklıyor.
- C-4 PASS: altı genişlik, menü/Escape/odak, azaltılmış hareket ve JS kapalı görünüm kontrolleri geçti.
- C-5 PASS: fixture verisi açık etiketli; hayali mağaza entegrasyonu veya yayımlanmış sürüm iddiası yok.
- R-05 PASS: bölüm akışı hazır araçları kurduktan sonra sağlayıcı ekleme ihtiyacını izliyor; 3/3/2 tasarım gerekçesi kayıtlı.
- R-11 PASS: yeni kapsül, kart veya radius ölçeği yok; mevcut native controls ve düz kod yüzeyi kullanıldı.
- R-15 PASS: eylemler hedefi söylüyor: geliştirme rehberi, örnek paket kodu ve masaüstü paketleme adımları.
- R-16 PASS: yeni metinde pazarlama klişesi yok; gerçek API ve kurulum davranışı anlatılıyor.
- R-20 PASS: elektronik mağazası sözleşmesi, Türkçe teknik metin ve projeye özgü çalışan komutlar kullanılıyor.
- R-21 PASS: açık tema okunabilir kurulum içeriği için DESIGN'da bilinçli seçilmiş; tema vaadi eklenmedi.
- R-29 PASS: mevcut paper/ink/muted/copper değişkenleri kullanılıyor; yeni palet yok.
- R-30 PASS: mevcut proje kimliği sürüyor; başka ürünün görünümü kopyalanmadı.
- R-31 PASS: yeni kompozisyon kararı DESIGN'da tek paragrafla gerekçelendirildi.
