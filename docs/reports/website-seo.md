# Web SEO güncellemesi

13 Aralık 2026. Kapsam: `website/` tanıtım sitesi; React/Tauri çalışma alanı değil.

## Doğrulanan yayın adresi

GitHub Pages'in salt okunur `GET /repos/AtaCanYmc/robo-market-search/pages` yanıtındaki `html_url` değeri:

**https://atacanymc.com.tr/robo-market-search/**

Adreste HTTPS `200` yanıtı doğrulandı. Alan adı kökündeki `https://atacanymc.com.tr/robots.txt` şu anda `User-agent: *` ve `Allow: /` içeriyor. Proje, bu alan adının bir alt dizininde çalışıyor.

## Yapılanlar

- Başlık “Elektronik Parça Fiyat Karşılaştırma | Robo Market Search” olarak netleştirildi. Türkçe meta açıklaması, açılış kategori metni ve ilk paragraf aynı arama niyetini doğal biçimde açıklıyor. Ana görsel tasarım ve H1 korunuyor.
- HTML kaynağına doğrulanmış adresle tek bir self-canonical eklendi. `og:url`, yapılandırılmış veri URL'leri ve site haritası aynı adresi kullanıyor. Bu tutarlılık [Google'ın canonical yönergeleriyle](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) uyumludur; canonical bir tercih sinyalidir.
- `sitemap.xml` yalnızca mevcut canonical ana sayfayı içeriyor. Bölüm fragment'leri ayrı sayfa gibi eklenmedi; uydurma `lastmod`, öncelik veya değişim sıklığı yazılmadı. [Google site haritası yönergeleri](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap) mutlak URL kullanımını açıklar.
- Open Graph site adı, adres, görsel, gerçek PNG boyutları ve alternatif metin eklendi. Twitter büyük görsel kartı aynı görseli kullanıyor. Görsel artık güncel React tasarımından alınan, görünür örnek veri etiketli 1440 × 1000 ekran kaydıdır. Metaveriler [Open Graph protokolüyle](https://ogp.me/) karşılaştırıldı. [Kayıt rehberi](../demos/README.md#uygulama-ekran-görüntüleri).
- Bağlantılı `WebSite`, `WebPage` ve `SoftwareSourceCode` JSON-LD grafiği eklendi. Repo adresi, Python gereksinimi ve Apache 2.0 lisansı mevcut kaynaklara dayanıyor. [SoftwareSourceCode şeması](https://schema.org/SoftwareSourceCode), yazılım kaynak kodu/repo kimliğini tanımlamak için kullanıldı. Bu, Google yazılım rich result uygunluğu veya gösterim garantisi değildir.
- Kurgusal demo fiyatları `Product`/`Offer` olarak işaretlenmedi; değerlendirme, puan, müşteri veya satış verisi eklenmedi. SSS için SERP özelliği vaadiyle yeni şema eklenmedi.
- `index, follow, max-image-preview:large` tarayıcı yönergesi eklendi. Bu yönerge indekslenme veya sıralama garantisi değildir.
- Yedi çevrimdışı SEO regresyon testi Pages iş akışına eklendi. Yayın paketi hazırlanırken testler ve iç Markdown belgeleri dışarıda bırakılıyor; CSS, JS, görseller, sitemap ve `.nojekyll` korunuyor.
- Mevcut marka ikonunun ICO, 96 px PNG ve 180 px Apple touch sürümleri web varlıklarına eklendi. Küçük SVG seçeneği korundu; tüm yollar proje alt dizinine göre çözülür. Tarayıcı testinde dört ikon bağlantısı HTTP üzerinden doğrulanır.

## robots.txt kapsamı

`/robo-market-search/robots.txt` taramayı yönetmez. robots.txt alan adı kökünde olmalıdır; bu, [Google'ın robots.txt konum kurallarında](https://developers.google.com/crawling/docs/robots-txt/create-robots-txt) açıklanır. Bu nedenle repo içine etkisiz bir alt dizin robots dosyası eklenmedi.

Mevcut kök dosyanın taramaya izin verdiği doğrulandı. Alan adı kökü bu repodan yayımlanmadığı için uzaktaki dosya değiştirilmedi. Yayın sonrası kök dosyanın sahibi mevcut kuralları koruyarak şu satırı ekleyebilir:

```text
Sitemap: https://atacanymc.com.tr/robo-market-search/sitemap.xml
```

Alternatif olarak site haritası Search Console üzerinden doğrudan gönderilebilir. HTML'deki `rel="sitemap"` bağlantısı Search Console gönderimi yapılmış sayılmaz.

## Testler

```sh
.venv/bin/python website/tests/test_seo.py
```

**7 test başarılı:** canonical/proje yolu tutarlılığı, Türkçe belge ve paylaşım başlıkları, PNG'nin gerçek boyutları, sitemap içeriği, bağlantılı JSON-LD, JS olmadan sunulan içerik/varlıklar ve favicon dosyaları/yolları.

Ek doğrulamalar:

- SEO test dosyası Ruff lint ve format kontrolünden geçti.
- Pages YAML dosyası parse edildi; workflow'daki gerçek hazırlama kodu geçici klasörde çalıştırılarak gerekli dosyaların korunduğu ve iç belgelerin dışlandığı doğrulandı.
- Mevcut Chrome regresyon paketi çalıştırıldı: 320–1440 px altı genişlik, demo, görsel/kurulum seçimi, mobil menü, klavye, hata durumları, azaltılmış hareket ve JS kapalı görünüm.
- `git diff --check` başarılı.

Yerel JSON ayrıştırması ve tutarlılık kontrolü, uzaktaki Schema Markup Validator veya Google Search Console doğrulamasının yerine geçmez. Lighthouse/CrUX puanı, arama sıralaması, organik trafik veya Google indeks durumu ölçülmedi.

## Yayın sonrası yapılacaklar

1. Pages yayını tamamlanınca ana sayfa, `sitemap.xml` ve paylaşım görselinin doğru URL'de `200` döndüğünü kontrol et. Yönlendirme varsa son URL canonical ile aynı olmalı.
2. Search Console'da ilgili URL-prefix/domain mülkünü kullanarak site haritasını gönder. Ana sayfayı URL Denetimi ile kontrol et; Google'ın seçtiği canonical ve tarama durumunu incele.
3. JSON-LD'yi Schema Markup Validator'da doğrula. Paylaşım önizlemesinde önbellek nedeniyle eski başlık/görsel kalıp kalmadığını kontrol et.
4. Lighthouse ve gerçek kullanıcı verisiyle performansı ayrı ölç. SEO değişikliği için ölçülmemiş bir puan veya sıralama artışı bildirme.
5. Search Console verisi geldikten sonra elektronik parça karşılaştırma, BOM/malzeme listesi ve kargo/sepet sorgularını incele. Gösterim, tıklama, CTR ve sorgu niyetine göre gerçek içerik ihtiyacı varsa yeni rehber sayfaları planla. Bu çalışmada arama hacmi veya rakip sıralaması ölçülmedi.

Alan adı veya proje yolu değişirse canonical, OG/Twitter görsel URL'leri, JSON-LD, sitemap ve testteki `PUBLISHED_URL` birlikte güncellenmeli. Yeni sayfalar yalnızca gerçek içerik ve erişilebilir URL'leri hazır olduğunda site haritasına eklenmeli.
