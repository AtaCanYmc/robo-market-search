# BOM'dan satın alma listesine

Bu rehberde CSV veya KiCad BOM dosyasını sepete aktaracak, karşılanamayan bir satır için alternatif seçecek ve planı mağaza bazında indireceksiniz. Teklif takibi aynı web arayüzünde ayrı bir ekrandadır.

Yerel web arayüzü için Python 3.10 veya üzeri ve Node.js 22.18 veya üzeri kullanın. Python ortamınız etkin durumdayken depo kökünde API bağımlılığını kurup sunucuyu başlatın.

```bash
python -m pip install -e ".[api]"
robo-api
```

İkinci terminalde, yine depo kökünden web arayüzünü çalıştırın.

```bash
cd app/frontend
npm ci
npm run dev
```

[Web arayüzü](http://localhost:3000) · [Swagger](http://localhost:8000/docs)

```mermaid
flowchart LR
    A["CSV veya KiCad BOM"] --> B["Sütun eşleme ve önizleme"]
    B --> C["Sepeti optimize et"]
    C --> D{"Tüm satırlar karşılandı mı?"}
    D -->|Evet| E["Mağaza bazında CSV indir"]
    D -->|Hayır| F["Eksik satır için alternatif incele"]
    F -->|Alternatif seçildi| C
```

## Sepete CSV veya KiCad BOM aktarma

1. **Sepet Optimizasyonu** ekranında **CSV veya KiCad BOM içe aktar** alanından UTF-8 dosyanızı seçin.
2. **Parça adı sütunu** ve **Adet sütunu** seçimlerini kontrol edin. KiCad dışa aktarımındaki `Value` ve `Qty` gibi tanınan başlıklar önerilir. Parça kodunuz ayrı bir sütundaysa onu seçebilirsiniz. Adet sütunu bulunmayan bir dosyada **Her satır için 1 adet** seçeneğini kullanın.
3. Önizlemede adları ve adetleri kontrol edin. **Sepeti bu listeyle değiştir** düğmesi sepetteki mevcut satırların yerine dosyadaki satırları koyar. Dosya sırası ve tekrarlanan parçalar korunur.
4. **Sepeti Optimize Et** ile mevcut stok ve kargo hesabını çalıştırın.

CSV veya TSV dosyasında ilk dolu satır sütun başlıklarını içermeli. Virgül, noktalı virgül ve sekme ayracı desteklenir. Başlıklı bir CSV örneği:

```csv
Parça Adı,Adet
ESP32-WROOM,2
ESP32-WROOM,3
5V Röle,1
```

KiCad şema editöründe **Edit Symbol Fields → Export** üzerinden CSV veya TSV dışa aktarabilirsiniz. Sürümünüze göre dışa aktarma ayarlarında satın almayacağınız DNP parçalarını hariç tutun. Eski XML BOM çıktısında her bileşen bir satır ve bir adet olarak açılır. `Value`, `Reference`, `Footprint` ve varsa MPN gibi özel alanlar eşleme menüsünde görünür. [KiCad BOM dışa aktarma kılavuzu](https://docs.kicad.org/10.0/en/eeschema/eeschema.html)

Dosya sınırı 1 MiB ve sepet başına 50 parça satırıdır. Adet için 1–1.000.000 aralığında tam sayı gerekir. Geçersiz satırlar önizlemede işaretlenir ve dosya düzeltilene veya uygun sütun seçilene kadar mevcut sepet korunur. Dosya tarayıcıda okunur. Optimizasyon isteği sepetteki parça adlarını, adetleri, varsa kesin MPN işaretini ve kargo ayarlarını gönderir.

## BOM projelerini kaydetme ve sürümleri karşılaştırma

1. **Sepet Optimizasyonu** ekranında parça listenizi hazırlayın ve **BOM projeleri** bölümünü açın.
2. Projeye bir ad verip **Yeni proje kaydet** ile ilk sürümü oluşturun. Adetleri değiştirdikten, satır ekledikten veya bir alternatif seçtikten sonra **Yeni sürüm kaydet** ile o anki listeyi ekleyin. Önceki sürümler korunur.
3. **Kayıtlı proje** listesinden projeyi seçin. **Önceki sürüm** ve **Karşılaştırılan sürüm** alanlarıyla iki kayıt seçin. Fark tablosu eklenen, çıkarılan, değiştirilen ve yer değiştiren satırları gösterir. Tekrarlanan parçalar satır bazında karşılaştırılır. Aynı listeyi dosyadan tekrar içe aktarırken aynı adlı tekrarlar görülme sırasıyla eşleştirilir.
4. Seçtiğiniz kaydı açmak için **Sepeti bu sürümle değiştir** düğmesini kullanın. Kaydedilmiş parça, adet, sıra ve alternatif seçimi geri gelir. **Sepeti Optimize Et** güncel mağaza tekliflerini ve o anda geçerli kargo ayarlarını kullanır. Eski bir sürümü açıp düzenleyerek kaydettiğinizde değişiklik yeni bir sürüm olarak eklenir.

Projeler bu tarayıcı profilinin yerel depolamasında tutulur. Farklı tarayıcı profilleri ayrı proje listeleri açar. Site verilerinin temizlenmesi yerel kayıtları siler. Sürümler BOM satırlarını saklar. Fiyat, stok, kargo ayarları ve optimizasyon sonuçları sürüm kaydına dahil edilmez.

## Envanterdeki parçaları sepetten düşme

1. **Sepet Optimizasyonu → Parça envanteri** bölümünde elinizdeki parçanın adını veya üretici kodunu, BOM satırındakiyle aynı olacak şekilde girin. Pozitif tam sayı olarak **Eldeki adet** değerini kaydedin.
2. Adedi değiştirmek için **Adedi düzenle** düğmesini kullanın. Aynı adı tekrar kaydetmek mevcut adedi günceller. Parça kalmadığında **Envanterden çıkar** seçeneğini kullanın.
3. BOM satırlarında **Envanterden** ve **Satın alınacak** adetlerini kontrol edin. **Sepeti Optimize Et** yalnızca satın alınacak satır ve adetleri mağazalara gönderir. BOM’un tamamı karşılanıyorsa mağaza sorgusu yapılmaz.

Aynı parçanın tekrarlı satırları eldeki stoğu BOM sırasına göre paylaşır. Örneğin iki satırda 2 ve 3 adet isteniyor, envanterde 4 adet bulunuyorsa birinci satır tümüyle karşılanır ve ikinci satırdan yalnızca 1 adet satın alınır. Ad eşlemesi harf büyüklüğünü ve fazla boşlukları dikkate almaz. Parça kodu, paket son eki ve noktalama farklılıkları ayrı kalır.

Alternatif seçmek BOM satırının tamamındaki parça kodunu değiştirir. Envanter, seçilen üretici koduna göre yeniden uygulanır. Yeniden optimizasyon ve CSV indirme kayıtlı envanterden tüketim düşmez. Satın alınan kalemleri teslimatta envantere ekleyebilir, diğer fiziksel stok değişikliklerini elle kaydedebilirsiniz.

Envanter tarayıcı profilinde yerel olarak tutulur ve aynı profilde açılan BOM projelerine uygulanır. Proje sürümleri BOM satırlarını saklar. Bir sürüm yeniden açıldığında o anki envanter kullanılır.

## Sepeti ve kargo hesabını kontrol etme

- **Sepeti Optimize Et**, her BOM satırının adetini koruyarak mağazaları yeniden sorgular. Aynı mağaza teklifini kullanan satırlar bildirilen stoğu paylaşır. Tek bir BOM satırı tek bir teklife atanır.
- **Limitleri Düzenle** ile mağaza başına kargo ücretini ve ücretsiz kargo eşiğini değiştirebilirsiniz. Bir mağazanın ürün ara toplamı eşiğe ulaştığında kargo sıfırlanır. [Varsayılan kargo kuralları](configuration.md#default-thresholds-tl)
- **Optimizasyon Özeti**, önerilen tek mağaza veya bölünmüş sepet planını gösterir. `details.optimization_status=optimal` dönen çözümler alınan adaylar içinde kanıtlanmış optimumdur; düğüm sınırında bulunan planlar `feasible` olarak işaretlenir. Satırlar karşılanamadığında toplam yerine eksik satırlar gösterilir. Mağazanın adet vermediği teklifler satırda işaretlenir. [Sepet REST sözleşmesi](api.md#3-post-apiv1optimize)

## Stok dışı parçalar için alternatifler

Arama sonuçlarında stok dışı bir parçanın veya sepette karşılanamayan bir satırın yanındaki **Alternatifleri incele** düğmesini kullanın. Üretici parça numarasını paket son ekiyle birlikte kontrol edin. Devrenin besleme gerilimini biliyorsanız volt cinsinden girin. Gerilim boş bırakıldığında adayın aralığı referans parçanın önerilen besleme aralığının tamamını kapsamalıdır.

Katalog, belirli **74HC595** kaydırma yazmaçları, **74HC14** Schmitt eviricileri, **74HC00** NAND kapıları ve **74HC04** düz eviricileri kapsar. Yeni NAND/inverter kapsamı TI ve Nexperia SOIC-14/TSSOP-14 varyantlarıdır. [Üretici kaynakları](../src/robo_market_service/README.md#mühendislik-verisi-ve-kaynaklar). Adaylar aynı lojik ailesi, paket ve numaralandırılmış pin işlevleri üzerinden eşleştirilir. Örneğin `SN74HC595D` için dar SOIC-16 paketli `CD74HC595M` ve `74HC595D` adaydır. Genel aile adı `74HC595` tek başına paket seçmek için yetersizdir. [TI SN74HC595](https://www.ti.com/lit/ds/symlink/sn74hc595.pdf) · [TI CD74HC595](https://www.ti.com/lit/ds/symlink/cd74hc595.pdf) · [Nexperia 74HC595](https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf) · [TI SN74HC14](https://www.ti.com/lit/ds/symlink/sn74hc14.pdf) · [Nexperia 74HC14](https://assets.nexperia.com/documents/data-sheet/74HC_HCT14.pdf)

Her karşılaştırma üretici veri sayfalarını, pin işlevlerini ve devreye bağlı olarak doğrulanması gereken giriş eşiklerini, çıkış yükünü, zamanlamayı, çalışma sıcaklığını ve PCB ayak izi toleranslarını gösterir. Teknik adaylar, mağaza stoğu doğrulanamadığında da gösterilir. Sepetten açılan karşılaştırmalarda mağaza teklifi, gerekli satır adedini karşılayabilmelidir. Çok adetli bir satır için kesin stok adedi gerekir.

Sepette, uygun stok teklifi bulunan adayın yanındaki **Bu alternatifle değiştir** düğmesini seçin. Yalnızca ilgili BOM satırının parça kodu değişir. Adet, sıralama, tekrarlanan diğer satırlar ve kargo ayarları korunur. Sepet otomatik olarak yeniden hesaplanır ve mağazalar seçilen üretici parça numarası için tekrar kontrol edilir. Seçilen parça artık yeterli stokta değilse satır eksik olarak gösterilir. Bir hesaplama hatasında seçim listede kalır ve **Sepeti Optimize Et** ile tekrar denenebilir.

## Optimize edilen sepeti CSV indirme

Sepetin tüm satırları karşılandığında **Optimizasyon Özeti → Sepeti CSV indir** düğmesini kullanın. Tek dosyada ekranda önerilen satın alma planı mağazalara göre gruplanır. Tek mağazalı ve bölünmüş planlar aynı biçimde dışa aktarılır.

Envanter kullanıldığında yalnızca satın alınacak parçalar ve eksik adetler çıktıya girer. BOM sıra numarası, envanterden karşılanan satırlar atlandığında da orijinal satırı gösterir.

Her ürün satırında BOM satır numarası, orijinal parça, seçildiyse alternatif üretici kodu (MPN), mağazadaki ürün adı, adet, ürün bağlantısı, birim fiyat ve satır ara toplamı bulunur. Tekrarlanan BOM satırları ayrı kalır. Aynı satırda birden fazla alternatif denenirse rapor ilk parça adını ve son seçimi gösterir.

Her mağazanın sonunda ürün ara toplamını, bir kez uygulanan kargoyu ve kargo dahil mağaza toplamını gösteren bir **Mağaza Toplamı** satırı bulunur. **Genel Toplam** satırı önerilen sepetin kargo dahil tutarını verir. Tutarları işlerken **Satır Türü** sütununu kullanın. Dosya UTF-8 kodlanır, sütunlar virgülle ayrılır ve tutarlar ondalık noktayla yazılır.

### CSV örneği

Bu örnek, aynı parçayı içeren iki satırdan ilkinin alternatifle değiştirildiği bir test sepetidir. Tutarlar örnek veridir.

```csv
Satır Türü,Mağaza,BOM Satırı,Orijinal Parça,Seçilen Alternatif (MPN),Ürün Adı,Adet,Ürün Bağlantısı,Birim Fiyat (TL),Ara Toplam (TL),Kargo (TL),Kargo Dahil Toplam (TL)
Ürün,Robotistan,1,SN74HC595D,CD74HC595M,CD74HC595M96 SOIC-16,2,https://example.com/alternative,20.00,40.00,,
Ürün,Robotistan,2,SN74HC595D,,SN74HC595D SOIC-16,3,https://example.com/reference,15.00,45.00,,
Mağaza Toplamı,Robotistan,,,,,,,,85.00,34.90,119.90
Genel Toplam,,,,,,,,,,,119.90
```

Ödeme tutarını okumak için **Genel Toplam** satırındaki **Kargo Dahil Toplam (TL)** alanını kullanın. Mağaza özeti ile ürün satırlarının ara toplamları aynı ürün bedellerini içerir. Dosyayı tablo yazılımına aktarırken UTF-8 kodlamasını ve virgül ayracını seçin. Başlıklar ve satır türleri arayüz diline göre Türkçe veya İngilizce olur. [Dışa aktarma testleri](development.md#frontend-bom-ve-sepet-csv-testleri)

## Teslim alınan siparişi envantere ekleme

1. **Sepeti Optimize Et** ile satın alma planını oluşturun. Mağazada siparişi verdikten sonra önerilen sepetin ilgili mağaza bölümüne **Mağaza sipariş numarası** girip **Siparişi kaydet** düğmesine tıklayın. Uygulama o mağazadan satın alınacak satırları ve adetleri kaydeder.
2. **Sipariş teslimatları** bölümünde gelen parçanın sipariş satırını bulun. Her satır sipariş edilen, teslim alınan ve kalan adedi gösterir. **İrsaliye veya paket numarası** ile o satırda **Gelen adet** değerini girip **Teslim aldım** düğmesine tıklayın. Yalnızca onaylanan adet stoğa eklenir.
3. Kalan adet beklemede kalır. Bir sonraki paket geldiğinde kendi referansıyla aynı satıra yeni teslimat girebilirsiniz. Örneğin 5 adet siparişin önce 2 adedi gelirse envantere 2 eklenir ve 3 bekler. Sonraki paketle 3 adet daha onaylandığında satır tamamlanır. Sipariş, tüm satırları tamamlandığında teslim alınmış olarak gösterilir.

Aynı mağaza ve sipariş numarası için ilk sipariş kaydı korunur. Aynı irsaliye veya paket numarası bir sipariş satırına bir kez işlenir. Bir paket birden fazla sipariş satırını içeriyorsa aynı referansı bu satırların her birinde kullanabilirsiniz. Gelen adet pozitif tam sayı olmalı ve satırda bekleyen adedi aşmamalıdır.

Teslimat kaydı ve stok artışı tarayıcıda birlikte saklanır. Sayfa yenilemesi veya eşzamanlı onay stoğu ikinci kez artırmaz. Önceki sürümde topluca teslim alınan siparişler tamamlanmış olarak kalır. Teslimat işlemleri HTTPS veya localhost üzerinde Web Locks destekleyen bir tarayıcı gerektirir.

## Sipariş satırını iptal etme veya iade kaydetme

**Sipariş teslimatları** bölümünde ilgili satırın **İşlem** menüsünü kullanın. Uygulama, mağazada yapılan iptal veya iadeyi yerel sipariş ve envanter kayıtlarına işler.

- **Bekleyen adedi iptal et** seçeneğinde iptal referansını ve adedini girin. Yalnızca henüz teslim alınmamış ve iptal edilmemiş adetler iptal edilebilir. Kayıtlı envanter değişmez.
- **İade kaydet** seçeneğinde iade referansını ve adedini girin. İade, satırda teslim alınmış ve daha önce iade edilmemiş adetle sınırlıdır. İşlemi kaydetmek için envanterde aynı parçadan yeterli adet bulunmalıdır. Onaylanan adet stoğu azaltır. İade, siparişin bekleyen adedini artırmaz.

Örneğin 5 adetlik bir satırda 3 adet teslim aldıysanız kalan 2 adedi iptal edebilirsiniz. Teslim alınmış 3 adetten 1’ini iade ettiğinizde envanter bir azalır ve bekleyen adet sıfır kalır. Her işlem için mağazanın verdiği referansı veya kendi benzersiz kayıt numaranızı kullanın. Aynı işlem türü ve referans aynı sipariş satırında ikinci kez uygulanmaz. İptal ve iade kayıtları satır geçmişinde görünür.

## Envanter hareket geçmişini inceleme

**Sepet Optimizasyonu → Parça envanteri → Envanter hareket geçmişi** bölümünü açın. **Parça** listesinden bir ürün seçerek o parçanın kayıtlarını en yeniden en eskiye doğru inceleyin. Stoku sıfırlanan parçalar da geçmişte bulunabilir.

| İşlem | Referans | Adet değişimi |
| --- | --- | --- |
| Teslimat | İrsaliye veya paket numarası ve ilgili mağaza siparişi | Onaylanan teslim adedi kadar artar. |
| İade | İade referansı ve ilgili mağaza siparişi | Onaylanan iade adedi kadar azalır. |
| Manuel stok değişikliği | Uygulamanın oluşturduğu `M-` ile başlayan referans | Kaydedilen yeni adet esas alınır. Parça envanterden çıkarılırsa yeni adet sıfırdır. |

Her kayıtta işlem tarihi, önceki adet ve yeni adet bulunur. Stok hareketi ve envanter adedi birlikte kaydedilir. Tekrar eden, reddedilen veya adedi değiştirmeyen işlemler yeni hareket oluşturmaz. İptaller stok değişimine yol açmadığı için sipariş satırı geçmişinde görünür.

### Filtrelenen hareketleri CSV indirme

**Parça**, **Başlangıç tarihi** ve **Bitiş tarihi** alanları hem tabloyu hem CSV çıktısını filtreler. Tarihler tarayıcının saat diliminde değerlendirilir ve seçilen iki gün de aralığa dahildir. Bir tarih alanını boş bırakarak o yöndeki sınırı kaldırabilirsiniz.

**Hareketleri CSV indir**, ekranda henüz gösterilmeyenler dahil filtrelere uyan tüm satırları indirir. Geçersiz bir tarih aralığında veya eşleşen hareket yoksa indirme düğmesi devre dışıdır. Dosyada UTC işlem zamanı, parça, işlem türü, referans, varsa mağaza ve sipariş numarası, önceki adet ve yeni adet bulunur. Dosya UTF-8 kodlanır ve sütunlar virgülle ayrılır.

Hareket kaydı bu özellik devreye girdikten sonra başlar. Daha eski envanter ve sipariş kayıtları korunur. Geçmiş, envanterle birlikte tarayıcı profilinde saklanır.

## Teklif takibi ve bildirimler

1. Parça arama sonuçlarında **Teklifi takip et** zilini seçin. Teklif mağazası ve ürün bağlantısıyla kaydedilir.
2. **Takip Listesi** ekranında dilerseniz TL cinsinden bir **Hedef fiyat** kaydedin. Alanı boş bırakarak fiyat bildirimini kapatabilirsiniz. Stok dönüşü takip edilen tüm teklifler için izlenir.
3. **Fiyat ve stok geçmişi** son değişimleri gösterir. Fiyat hedefin üzerinden hedefe veya altına her geçişinde ve stok yoktan vara döndüğünde uygulama içi **Bildirimler** bölümüne birer kayıt gelir. Bildirimi okundu olarak işaretleyebilirsiniz.

İlk doğrulanmış gözlem başlangıç noktasıdır. Fiyat hedefin altında veya stok durumu aynı kaldığı sürece aynı bildirim tekrar oluşmaz. Mağaza yanıt vermezse veya arama sonuçları kaydedilen bağlantıyı içermiyorsa son doğrulanmış değer korunur. Takipten çıkarmak teklifin geçmişini ve bildirimlerini siler.

REST API çalıştığı sürece tarayıcı kapalıyken de kontroller sürer. Web arayüzü açıkken okunmamış bildirimleri gösterir. Takip listesi tarayıcı profilinde saklanan erişim anahtarına bağlıdır. Kontrol aralığı ve SQLite dosyasının konumu sunucudan ayarlanabilir. [Sunucu ayarları](configuration.md#saved-offers-and-notifications)

Örneğin 100 TL hedef için 110 → 100 → 95 TL dizisi tek bir fiyat bildirimi üretir. Fiyat daha sonra 105 TL’ye çıkıp tekrar 100 TL’ye inerse yeni bir bildirim oluşur. İlk gözlem 95 TL ise başlangıç değeri olarak kaydedilir. Takip listesi 50 teklif alır. Arayüz son 100 gözlemi ve son 100 bildirimi listeler. [Takip API’si](api.md#saved-offers-and-notifications)

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

BOM, inventory and delivery records stay in the browser profile. Offer history and watchlist notifications live on the API server.

![BOM to purchasing and inventory](diagrams/bom-workflow.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["BOM import<br/>CSV / TSV / KiCad XML"]
    N1["Available inventory<br/>allocate counts across BOM lines"]
    N0 -->|"SUBTRACT"| N1
    N2["Purchase lines<br/>POST /api/v1/optimize"]
    N1 -->|"OPTIMIZE"| N2
    N3["Store purchase plan<br/>quantity + shipping + CSV"]
    N2 -->|"EXPORT"| N3
    N4["Local inventory update<br/>confirmed delivery / return"]
    N3 -->|"RECEIVE"| N4
```

</details>

[Bağımsız HTML diyagramı](diagrams/bom-workflow.html)
<!-- explanatory-diagram:end -->
