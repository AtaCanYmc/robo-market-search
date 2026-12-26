# Robo Market Search tasarım yönü

Hedef kitle elektronik meraklıları, maker'lar ve yazılım geliştiricileri. Sayfanın tek işi, kargonun en ucuz mağazayı değiştirebileceğini göstermek ve ziyaretçiyi uygun kuruluma götürmektir.

- **Ana fikir:** İlk ekranda ürün ve kargo parçalarını gösteren çubuklu karşılaştırma bulunur. Kargo kutusu değişince satırlar yer değiştirir. Üç örnekte de kazanan mağaza değişir.
- **Malzeme:** Renkler çıplak devre kartından gelir: lehim maskesi yeşili (`--mask`), bakır (`--copper`, `--copper-light`) ve serigrafi beyazı (`--silk`). Bakır, uygulama arayüzündeki vurgu rengiyle akrabadır.
- **Bakır yollar:** Karşılaştırmadan altı mağaza pedine giden yollar tek aramanın altı kaynağa dağıldığını anlatır. Başka bölümde süs olarak kullanılmaz; dar ekranda yerini pedli listeye bırakır.
- **Tipografi:** Tek sistem ailesi: Avenir Next, Segoe UI Variable, Ubuntu. Harici font isteği yoktur. Monospace yalnızca kod içindir.
- **Numara:** Yalnızca gerçek bir sıra olan BOM adımlarında kullanılır.
- **Hareket:** Açılışta yolların bir kez çizilmesi ve satırların sıralama değişince kayması. Azaltılmış hareket tercihi ikisini de kapatır.
- **Dayanıklılık:** JS kapalıyken metin, navigasyon, CLI kurulumu ve bağlantılar çalışır. Dokunma hedefleri en az 44 px, metin karşıtlığı WCAG AA düzeyindedir.
- **İçerik:** Örnek tutarlar kurgusal olarak işaretlenir. Fiyat, stok, kargo veya AI doğruluğu garanti edilmez. Mağazalar müşteri ya da iş ortağı gibi gösterilmez.

Sayfa yalnızca açık temalı ve Türkçedir; tamamlanmamış bir tema veya dil seçici sunulmaz.

`assets/social-card.png`, ilk ekranın 1600 x 840 kaydıdır. Başlık veya örnek karşılaştırma değişirse yenilenmelidir.
