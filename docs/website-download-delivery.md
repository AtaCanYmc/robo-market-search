# Cihaza uygun indirme ve GHCR teslim kontrolü

15 Aralık 2026. Kapsam: `website/#downloads`, hero indirme bağlantısı ve gerçek GitHub release asset seçimi. Yön: mevcut teknik yayın kimliği, ENERGY 3 / RHYTHM 3 / MOTION 2. Renk, yerleşim ve native select tercihleri `website/DESIGN.md` içinde açıklanır.

Kanıt: 7 Node indirme testi, 8 SEO testi, `downloads-browser.cjs` ve mevcut `browser.cjs` regresyonu geçti. Chrome ile Windows, Mac ARM/CPU belirsizliği, Linux, iPad, SDK latest, CLI-only ve hata/tekrar deneme fixture’ları çalıştırıldı. Gerçek dosya indirilmedi. Masaüstü ve mobil görüntüler `/tmp/robo-downloads-desktop.png` ve `/tmp/robo-downloads-mobile.png` üzerinden incelendi. 320/375/390/768/1024/1440 px regresyon görüntüleri `/tmp/robo-website-check` altındadır. Bu geçici kayıtlar repo dışında tutulur.

## Hard Gate

- R-02 PASS: yeni UI metninde em dash yok; kaynak kontrolü.
- R-03 PASS: altı genişlikte regresyon ve iPad indirme listesinde taşma kontrolü geçti.
- R-17 PASS: kullanıcı veya performans istatistiği eklenmedi.
- R-18 PASS: yorum veya müşteri referansı eklenmedi.
- R-23 PASS: kullanıcının istediği indirme eylemi güncellendi; yeni medya veya navigasyon yapısı üretilmedi.
- R-24 PASS: gerçek `#downloads`, `#download-options` ve GitHub hedefleri tarayıcıda doğrulandı.
- R-25 PASS: mevcut palet korunuyor; regresyonun normal metin AA kontrast kontrolü geçti.
- R-26 PASS: ana link, hero, sistem seçici ve tekrar deneme gerçek davranışlarıyla test edildi.
- R-27 PASS: loading, hazır, paket yok ve API hatası durumlarının mesajları ve sonraki eylemleri mevcut.
- R-28 PASS: ürünle ilgili mevcut SSS korundu; tüm açıklamalar regresyonda açıldı.
- R-32 PASS: Enter ile indirme linki etkinleşti; native select ve görünür focus stilleri kaynakta, menü/Tab/Escape regresyonu geçti.
- R-33 PASS: davranış yerel ES modülünde, stiller kaynak CSS dosyasında; runtime kaynak yaması yok.
- R-34 PASS: DESIGN’daki tek açık tema korundu; bozuk tema seçici yok.
- R-35 PASS: site yerelde çalıştırıldı; yeni kontroller ve mevcut etkileşimler iki tarayıcı testiyle yürütüldü.
- R-36 PASS: hız, güvenlik veya platform build başarısı hakkında ölçülmemiş iddia yok.
- R-37 PASS: mevcut DESIGN yönü ve 3/3/2 düzeyleri uygulandı.
- R-38 PASS: production bağlantıları API’nin gerçek asset URL’lerinden gelir; fixture’lar yalnızca testlerde.
- R-39 PASS: görünür etiket, native bağlantı/select/button, 44 px kontroller, focus/hover ve `aria-live` durum alanı mevcut; reduced-motion regresyonu geçti.
- R-40 PASS: yeni medya veya harici script yok; modül render engellemez. Mevcut hero boyutları/önceliği SEO testinde geçti; performans skoru raporlanmadı.

## Purpose Gate

- R-01 PASS: yeni gradient veya glow yok; DESIGN paleti kullanıldı.
- R-04 PASS: dekoratif ikon veya emoji eklenmedi.
- R-06 PASS: kontroller mevcut okunabilir sistem sans ailesini kullanır.
- R-07 PASS: arka plan deseni eklenmedi.
- R-08 PASS: tek harici hedef oku GitHub sürümleri bağlantısını belirtir.
- R-09 PASS: rozet veya kapsül eklenmedi.
- R-10 PASS: glass/blur eklenmedi.
- R-12 PASS: gölge eklenmedi; kontroller düz yüzeyde.
- R-13 PASS: glow veya durum ışığı yok.
- R-14 PASS: paketler tek sütun bağlantı listesiyle karşılaştırılır; kart ızgarası eklenmedi.
- R-19 PASS: yeni animasyon yok; mevcut hareket tercihi test edildi.
- R-22 PASS: yeni illüstrasyon yok.

## Liveliness

- Dials PASS: DESIGN içinde ENERGY 3 / RHYTHM 3 / MOTION 2 açık.
- Consistency PASS: mevcut bölüm ritmi korunuyor; indirme alanı kurulumun sonunda.
- Focal point PASS: koyu ana indirme eylemi iki ekran kaydında belirgin.
- Whitespace PASS: solda açıklama, sağda eylem; mobilde dikey akış kayıtlarında incelendi.
- Accent PASS: mevcut bakır vurgu/focus korunuyor; yeni renk eklenmedi.
- Motif PASS: kâğıt/mürekkep yüzey ve teknik yayın tipografisi korunuyor.
- Design Read PASS: amaç ve tercihlerin gerekçesi DESIGN içinde kayıtlı.

## Craftsmanship ve Quality Locks

- C-1 PASS: sistem seçici, tek ana eylem ve bağlantı listesi gerekçesi DESIGN’da.
- C-2 PASS: yeni etkileşimler browser fixture’larıyla test edildi.
- C-3 PASS: kontroller kullanıcının cihazına uygun yükleyiciyi seçme görevini karşılar.
- C-4 PASS: mobil/masaüstü, hata/boş, mimari belirsizliği, klavye ve JS kapalı akış testleri geçti.
- C-5 PASS: gerçek latest release yalnızca CLI içeriyorsa masaüstü yükleyicisi varmış gibi gösterilmez.
- R-05 PASS: yeni şablon bölüm yok; mevcut kurulum akışı genişletildi.
- R-11 PASS: native dikdörtgen kontroller, kapsül varsayılanı yok.
- R-15 PASS: eylemler sistem ve paket adını açıkça belirtir.
- R-16 PASS: yeni metinde pazarlama sıfatları yok.
- R-20 PASS: paket formatları ve mimari seçimi ürünün dağıtım yapısına dayanır.
- R-21 PASS: açık tema DESIGN kararıyla korunur.
- R-29 PASS: mevcut kâğıt, mürekkep ve bakır paleti korundu.
- R-30 PASS: yeni ürün klonu düzeni eklenmedi; ekran kayıtları incelendi.
- R-31 PASS: önemli kararlar DESIGN’da birer cümleyle gerekçelendirildi.

Sınırlar: tarayıcı mimari bilgisi her cihazda bulunmaz; bu durumda kullanıcı seçer. GitHub API erişimi başarısız olabilir; gerçek sürümler bağlantısı kullanılabilir. Uzaktaki release workflow’u bu doğrulama sırasında başlatılmadı.

## GHCR kurulum güncellemesi

Aynı tasarım yönü ve yukarıdaki Delivery Gate bu küçük kurulum değişikliğine de uygulandı. Yeni medya, navigasyon, renk veya animasyon yok; diğer maddeler aynı kaynak ve regresyon kanıtlarıyla PASS.

- R-03 PASS: GHCR metni `overflow-wrap` kullanır; altı genişlik regresyonu geçti.
- R-24 PASS: paket sayfası ve mevcut hosting rehberi statik gerçek hedeflere bağlanır.
- R-26 PASS: Docker seçimi gerçek `docker run` komutunu gösterir; kopyalanan değerle eşitliği tarayıcıda doğrulandı.
- R-35 PASS: mevcut dört kurulum yöntemi ve GHCR komut/not doğrulaması tarayıcıda çalıştırıldı.
- R-38 PASS: public anonymous registry sorgusunda `latest` ve `sha-c83e1d5` etiketleri ile Linux amd64/arm64 manifestleri doğrulandı. Var olmayan semver etiketi önerilmedi.
- C-1 PASS: mevcut kurulum alanı ve düz belge bağlantısı tercihleri DESIGN içinde açıklanır.
- C-3 PASS: Docker kurulu kullanıcının Python kurmadan hazır API imajını çalıştırmasını sağlar.

Konteyner indirme/başlatma yapılmadı; Docker Compose imaj hedefi `docker compose config --images` ile doğrulandı. Kaynak değişikliği içermez; canlı API çalışma testi raporlanmadı.
