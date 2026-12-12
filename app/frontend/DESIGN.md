# Uygulama / çalışma alanı tasarımı

Yön: web sitesindeki kâğıt, mürekkep ve bakır dilini elektronik parça arama, malzeme listesi ve sepet kararlarına uyarlama. Kullanıcı aynı tasarımın uygulamaya taşınmasını istedi. Mevcut işlevler ve veri sınırları korunur.

**ENERGY 2 / RHYTHM 2 / MOTION 1.** Web sitesindeki büyük editoryal dil çalışma alanında daha küçük ve işlevsel kullanılır. Ekranın odağı kullanıcının mevcut görevidir.

- Açık görünüm: sıcak kâğıt zemin, açık panel, mürekkep metin, bakır ana eylem. Yeni kurulumlarda açık tema; kayıtlı açık/koyu tercih korunur.
- Koyu görünüm: aynı nötrlerin koyu zeytin/mürekkep tonları ve bakırın açık karşılığı. Ayrı, mavi bir görsel kimliğe dönülmez.
- Tipografi: sistem sans; arama başlığı ve görev boş durumunda italik Georgia. Monospace yalnızca veri girişi ve kod için. Harici font isteği yok.
- Navigasyon: mevcut altı görünüm, okunabilir adları ve bölüm indeksleriyle korunur. Aktif görünüm dolu yüzey ve yazı ağırlığıyla ayırt edilir. Daraltılmış panelde erişilebilir adlar korunur. Mobilde ayrı tetikleyici, arka plan, Escape, odak sınırı ve tetikleyiciye dönüş vardır.
- Lucide: uygulamada zaten bulunan arama, liste, sepet, terminal, bildirim, durum ikonları görevleri ayırt etmek için korunur; yeni dekoratif ikon seti eklenmez.
- Hareket: hover/active geçişleri; yüklenme göstergeleri yalnızca gerçek işlem sırasında. Arka planda sonsuz ping/pulse yok. Azaltılmış hareket tercihi korunur.
- Veri yüzeyleri: tutarlı nötr panel/alan tokenları mevcut BOM, envanter ve rapor bileşenlerini de kapsar. Parça resimleri gerçek ürün görsellerini bozmamak için beyaz zemin taşır. Veri ve iş kuralları stil katmanına taşınmaz.
- Fiyat: kargo dahil olduğu ileri sürülmez. En düşük ürün fiyatı yalnızca doğrulanmış stok ve karşılaştırılabilir para birimleri üzerinden vurgulanır.
- Başlangıç: örnek ürün ve metriklerle dolu bir dashboard yerine açıklayıcı boş durum. Kullanıcı açıkça arama yapmadan mağaza sorgusu başlatılmaz.
- Anahtar: otomatik kalıcı kayıt yok. Hatırlama açık tercihtir; şifrelenmeden yerel depolama kullanıldığı görünür biçimde belirtilir. Mevcut kaydedilmiş anahtarlar tanınır; sağlayıcı değişiminde eski anahtar yeni sağlayıcıya taşınmaz.

Bu tasarım, kodu React içinde çalışan web/Tauri arayüzüne uygulanır. Native Tauri paketinin imzalama, dağıtım ve platform penceresi davranışı ayrı doğrulama gerektirir.
