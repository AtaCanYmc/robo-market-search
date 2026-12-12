# Uygulama incelemesi ve tasarım güncellemesi

Kapsam: `app/frontend`, React/Tauri çalışma alanı. Web sitesiyle aynı kâğıt, mürekkep ve bakır kimliği; iş yoğunluğuna uygun **ENERGY 2 / RHYTHM 2 / MOTION 1**. Native Tauri paketi oluşturulmadı veya kullanıcının kurulu uygulaması değiştirilmedi.

## Bulgular ve uygulanan düzeltmeler

| Öncelik | Bulgu                                                                    | Yapılan değişiklik                                                                                                                   |
| ------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| P1      | DEV modunda `/health`, API önekiyle `/api/v1/health` oluyordu            | Sağlık URL'si origin'e göre çözümleniyor; regresyon tarayıcı testinde doğrulanıyor                                                   |
| P1      | Sayfa açılışı otomatik ESP32 araması başlatıyordu                        | Açıklayıcı ilk kullanım ekranı; yalnızca kullanıcının eylemi arama başlatır                                                          |
| P1      | Mağaza seçimi temizlenince tüm ürünler görünüyordu                       | Boş seçim artık sıfır sonuç ve açıklama gösterir                                                                                     |
| P1      | Stok filtresi yalnızca `in_stock` alanına bakıyordu                      | Ön sipariş, bilinmeyen veya doğrulanmamış stok elenir; en düşük fiyat hesabı ve kart/tablo vurgusu da aynı kuralı kullanır           |
| P1      | Eşzamanlı aramalar eski yanıtla yeni sonucu ezebilirdi                   | Yeni arama önceki isteği iptal eder; sekmeden çıkarken istek temizlenir; eski ürünler hata sırasında tutulmaz                        |
| P1      | AI analizi anahtarı otomatik kalıcı saklıyordu                           | Varsayılan olarak yalnızca bellekte; açık hatırlama tercihiyle yerel depolama. Şifrelenmeden kaydedildiği görünür biçimde belirtilir |
| P1      | AI cevabında `success:false` olsa bile rapor görünümü açılabiliyordu     | Başarısız cevap hata gösterir, eski rapor temizlenir                                                                                 |
| P1      | Sağlayıcı değiştirildiğinde önceki anahtar taşınabiliyordu               | Sağlayıcı değişiminde bellek ve kayıtlı eski anahtar temizlenir                                                                      |
| P1      | Masaüstü yan paneli dar ekranda alanı daraltıyordu                       | Tetikleyicili mobil menü, odak sınırı, Escape, kapatınca tetikleyiciye dönüş; görünüm seçince içeriğe odak                           |
| P2      | Bağlantı penceresi polling sırasında tekrar açılıyordu                   | Pencere yalnızca çevrimdışıya geçişte açılır; kullanıcının kapatma tercihi sonraki kontrollerde korunur                              |
| P2      | Bağlantı diyaloğunda odak sınırı ve erişilebilir başlık eksikti          | Native `dialog`, başlık/açıklama ilişkileri, Escape, tarayıcının modal odak yönetimi                                                 |
| P2      | Kopyalama sonucu beklenmeden başarı bildiriliyordu                       | Arama, AI raporu ve bağlantı komutunda başarı/hata dalları                                                                           |
| P2      | Dil ve tema tercihi ile HTML başlangıcı uyuşmuyordu                      | Yeni kurulumda açık tema, kayıtlı koyu tercih korunur; tema doğrulama; dil değişince `html.lang` güncellenir                         |
| P2      | `/` kısayolu başka alana yazarken odağı kaçırabiliyordu                  | Yalnızca düzenlenebilir alan dışındayken uygulanır; Ctrl/Cmd+K tek yerde yönetilir                                                   |
| P2      | Mağaza listesi geç gelirse kullanıcının seçimi sıfırlanabilirdi          | Kullanıcının filtreye dokunup dokunmadığı izlenir; metadata yanıtı yapılan seçimi bozmaz                                             |
| P2      | Koyu mavi, cam efektleri, ping animasyonları ve küçük etkileşim alanları | Ortak marka tokenları, düz yüzeyler, görev odaklı tipografi, mobilde okunabilir düzen, minimum 44 px kontrol yüksekliği              |
| P2      | Düşük kontrastlı yardımcı yazılar                                        | Açık tema yardımcı tonu kontrast taramasının sonucuna göre koyulaştırıldı                                                            |
| P2      | Harici Google Fonts bağımlılığı                                          | Sistem sans + Georgia; ek font isteği yok                                                                                            |

## Görsel uygulama

Altı ana görünüm (arama, toplu arama, sepet/BOM/envanter, donanım ajanı, takip listesi, mağaza sağlığı) aynı tema tokenlarını kullanır. Sayfa başlıkları, navigasyon, durum alanı, formlar ve ürün kartları yenilendi. Uygulamanın mevcut Lucide ikonları yalnızca görevleri ayırt etmek için kullanılıyor. Görseller ve veri tabloları aynı çalışma alanına aittir; yeni logo, avatar, müşteri veya başarı metriği üretilmedi.

Mevcut BOM/en­vanter/teslimat iş kuralları yeniden yazılmadı. Ortak panel ve alan yüzeyleri CSS tokenlarıyla güncellendi. Gelecekte yeni bileşenler eklenirken eski hex değerleri yerine bu tokenlar kullanılmalı. Ayrıntılı yön: `app/frontend/DESIGN.md`.

## Doğrulama

- `npm run build`: TypeScript ve Vite üretim derlemesi başarılı.
- `npm test`: **45 test başarılı**. Yeni test; bilinmeyen, ön sipariş ve doğrulanmamış stokun en düşük mevcut fiyatı kazanmasını engelleyen kuralı doğrular.
- `make check`: Python format, Ruff ve pre-commit mypy başarılı.
- `make test`: **292 test başarılı**.
- `tests/workspace-browser.cjs`: API yanıtları mock'lanmış gerçek Chrome'da çalıştırıldı. Canlı mağaza veya AI sağlayıcısı çağrılmaz; test anahtarı gerçek değildir.
- Altı görünüm hem açık hem koyu temada kaydedildi. Altı görünüm için 320, 375, 390, 768, 1024 ve 1440 px genişliklerde çalışma alanı taşması kontrol edildi.
- Otomatik arama yapılmaması, doğru sağlık yolu, mağaza ve stok filtreleri, arama yarış koşulu, boş/hatalı sonuç, kart/tablo, dışa aktarma menüsünün Escape ile kapanması, pano başarı/hata, opt-in anahtar saklama, başarısız AI cevabı, HTML dil güncellemesi, düzenleme sırasında kısayol, panel daraltma, mobil Escape/odak, native bağlantı diyaloğu, polling sonrası kapalı kalma ve yeniden bağlantı test edildi.
- Görünür DOM metinleri opak yüzeylerde, normal metin için 4,5:1 ve büyük metin için 3:1 kontrast eşiklerine karşı tarandı. Devre dışı, dekoratif ve yarı saydam yüzeyler bu otomatik taramaya dahil değil; tam WCAG denetimi yapılmadı.
- **Mevcut araç eksikliği:** `npm run lint`, `eslint: command not found` hatası veriyor. Paket bildiriminde ESLint bağımlılığı ve bir ESLint yapılandırması bulunmuyor. Bu çalışma yeni bir lint araç zinciri eklemedi; TypeScript üretim derlemesi ve davranış testleri ayrı olarak geçti.

Native macOS/Windows/Linux paketleme, Safari/Firefox, gerçek mağaza yanıtları ve gerçek sağlayıcı ücretli AI çağrıları doğrulanmadı. Örnek API yanıtlarıyla alınan ekran kayıtları gerçek fiyat veya servis kullanılabilirliği kanıtı değildir.

## Sonraki aşama

1. **Tam dil denetimi:** mevcut uygulamanın bazı eski rapor ve yardımcı metinleri sabit Türkçe. Yeni navigasyon ve geri bildirimler iki dilde; eski metinlerin tamamını çeviri sözlüğüne taşımak ayrı içerik işi.
2. **Görünüm durumunu koruma:** sekmeler arasında gidip gelince arama/AI ekranı yeniden kuruluyor. Sonuçları güvenli biçimde korumak için anahtarları saklamayan merkezi çalışma alanı durumu tasarlanabilir.
3. **ESLint kurulumu:** proje için uygun kural seti ve sürüm sabitlenerek dev bağımlılıklarına eklenmeli; mevcut dosyalardaki borç kademeli temizlenmeli.
4. **Native test:** Tauri pencere sürükleme, sistem panosu, dış bağlantı açılması ve paket davranışı hedef işletim sistemlerinde kontrol edilmeli.
5. **Güvenli kalıcı anahtar:** yerel depolama açıkça isteğe bağlıdır. Native keychain desteği ayrı bir masaüstü entegrasyonu olarak planlanabilir.

## Teslim kontrolü

| Kural grubu                        | Sonuç ve kanıt                                                                                                                                                    |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| R-01, R-06, R-07, R-10–14          | PASS: palet, tipografi, ikon ve yüzey gerekçeleri DESIGN.md'de; yeni gradyan/cam/parıltı/ızgara yok.                                                              |
| R-02, R-04, R-08, R-09, R-15, R-16 | PASS: yeni arayüz metni görev odaklı; Lucide görev ikonları mevcut sistemden; yeni pazarlama rozeti/dekoratif emoji yok.                                          |
| R-03, R-32, R-39                   | PASS: altı genişlik, mobil menü, Escape, odak ve native dialog testleri; görünür form etiketleri, focus-visible ve dil metadata'sı.                               |
| R-05, R-19–22, R-29–31, R-37       | PASS: çalışma alanına uygun 2/2/1 yoğunluğu; görev, boş durum, panel ve ürün yüzeyleri; iki tema ekran kayıtları.                                                 |
| R-17, R-18, R-23, R-36, R-38       | PASS: yeni gerçekmiş gibi sunulan veri/kişi/başarı sayısı yok; sepet başlangıcı örnek etiketi taşır; tarayıcı testi mock'ları raporda açıkça belirtilir.          |
| R-24, R-26–28, R-35                | PASS: değişen yerel kontroller çalıştırıldı; ilk kullanım, boş sonuç, hata ve yükleme mesajları; yanlış API sağlık yolu giderildi. Bu değişiklikte SSS eklenmedi. |
| R-25                               | PASS: iki temadaki opak yüzey metinleri kontrast taramasından geçti; kapsam ve istisnalar yukarıda belirtilmiştir.                                                |
| R-33, R-34, R-40                   | PASS: kaynakta doğrudan değişiklik; açık ve koyu tema kaydı; boyutlu ürün görselleri, gecikmeli ürün yükleme, harici font bağımlılığı kaldırıldı.                 |
| Canlılık, C-1–C-5                  | PASS: marka motifi ve karar gerekçeleri belgeli; görev odaklı başlangıç; testli etkileşim/hata/mobil durumları; ölçülmemiş performans iddiası yok.                |

## Hizalama taraması

Arama tablosundaki zil ve mağaza bağlantısı metin taban çizgisine göre farklı yüksekliklerde duruyordu. İşlem hücresi ortalı bir flex grubuna dönüştürüldü; düğme ve bağlantı en az 44 px yüksekliğinde. İşlem başlığı da ortalandı. Doğrulanmamış stok satırlarında kart görünümüyle aynı alternatif eylemi gösterilir. Takip hata metni kontrolün altında yer alır; yanındaki bağlantının yüksekliğini veya düğme merkezini kaydırmaz.

Diğer görünümler gerçek Chrome koordinatlarıyla tarandı. Zil ve sepet satırı silme ikonlarında 6 px, arama temizleme ve anahtar görünürlüğünde 11 px, toplu liste silme ikonlarında 13 px yatay merkez kaçıklığı bulundu. Bu kontrollerin içerikleri `inline-flex` ile merkezlendi. Ürün kartındaki takip eylemi aynı ortak düzeltmeyi kullanır.

`workspace-browser.cjs` artık kontrol ve ikon merkezleri arasında en fazla 1 px farkı doğrular. Arama tablosu açık/koyu temada, altı ekran genişliğinde ve takip başarı/hata durumlarında test edilir; alternatif eylemli satırlar da kapsanır. Diğer beş görünümde de simge merkezleri ve taşma kontrolü çalışır. Dolu BOM, gereksinim, uyumluluk ve sepet raporları kayıt betiğinde 320/390 px genişliklerde ayrıca doğrulanır. Güncel demo görselleri düzeltmeden sonra tekrar alınmıştır.
