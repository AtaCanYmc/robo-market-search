# Robo Market Search / tasarım yönü

Kullanıcı brief'i: içerik, UI ve UX iyileştirmesi; Awwwards esintili premium tanıtım sitesi. Hedef kitle elektronik meraklıları, maker'lar ve yazılım geliştiricileri. Sayfanın işi: ürünün faydasını açıklamak, dürüst bir örnekle karşılaştırmayı göstermek ve uygun kurulum yoluna yönlendirmek.

**ENERGY 3 / RHYTHM 3 / MOTION 2.**

- Kimlik: elektronik tasarım masası ve teknik yayın hissi. Sıcak kâğıt, koyu mürekkep ve bakır. Yeni logo/illüstrasyon üretmeden ürün adı ve depodaki gerçek uygulama görüntüleri kullanılır.
- Tipografi: sistem sans ailesi ürün ve komutların okunabilirliği için; Georgia italik başlıklar düşünceden üretime geçişi vurgular. Harici font isteği yoktur. Monospace yalnızca çalıştırılabilir kodda kullanılır.
- Motif: bölüm indeksleri ve italik eylem satırları. İndeksler akışta konum bildirir; ilk ekrandaki hafif eğimli görüntü bir çalışma masasındaki baskıyı çağrıştırır. Görüntü bir ürün kaydıdır, dekoratif çizim değildir.
- Ritim: geniş tipografili açılış, yatay mağaza listesi, koyu karşılaştırma alanı, metin odaklı iş akışı, geniş ürün görüntüsü, kurulum çalışma alanı. Bölümler içeriğin işine göre farklı düzenlenir.
- Vurgu: bakır açılış başlığında ve temel eylemde; koyu yüzeyde bunun okunabilir açık tonu. Koyu bölüm karşılaştırma görevini çevresinden ayırır; varsayılan koyu tema değildir.
- Hareket: yalnızca açılışta 0,65 saniyelik giriş ve kısa hover/active geçişleri. Döngü, hareketli imleç veya otomatik kayan içerik yoktur. Azaltılmış hareket tercihi tüm hareketi kapatır.
- Oklar: sayfa içi yönü veya harici hedefi belirtir. İkon kütüphanesi, parıltı, cam efekti, dekoratif arka plan ızgarası veya gölge kullanılmaz.
- Dayanıklılık: yerel CSS/JS, native bağlantı ve düğmeler, görünür form etiketi, menüde Escape ve odak aktarımı; JS kapalıyken gerçek içerik ve temel kurulum erişilebilir.
- İçerik: örnek tutarlar görünür şekilde kurgusal olarak işaretlenir. Fiyat, stok, kargo veya AI doğruluğu için garanti verilmez. Mağazalar müşteri ya da iş ortağı olarak gösterilmez.

Açık tema bilinçli seçimdir: metin ve kurulum ağırlıklı tanıtım sitesinin okunabilirliğini destekler. Tema seçici eklenmemiştir. İçerik Türkçedir; eksik bir dil seçici yerine tamamlanmış tek dil sunulur.

Plugin bölümü kurulumdan sonra gelir: önce hazır ürünü kullanma, sonra mağaza ekleme. Açıklama listesi paket türlerini ayırır; yanındaki gerçek komutlar çevrimdışı örneği çalıştırır. Ayrı kartlar veya yeni görsel varlık yerine mevcut kâğıt/mürekkep dili ve kod paneli kullanılır. Native paketleme ve açık etkinleştirme ayrıntıları açılır metinde tutulur; böylece ilk okuma kısa, teknik sınırlar erişilebilirdir.

İndirme alanı mevcut kurulum bölümünde kalır. Tek ana eylem cihazın sistemine göre adlandırılır; native etiketli select ve düz bağlantı listesi farklı mimarileri karşılaştırmaya yarar. Aynı kâğıt/mürekkep paleti, 44 px kontroller ve görünür odak korunur; yeni kart, görsel, renk veya hareket eklenmez.

GHCR hazır imajı mevcut Docker kurulum seçeneğini kullanır. Kalıcı paket/rehber bağlantıları kod panelinin altında düz metin olarak bulunur; JS kapalıyken de kurulum kaynağını gösterir. Yeni kart, ikon, renk veya hareket eklenmez; uzun imaj adı mobilde satıra bölünür.
