[Ana depo](../../README.md) · [CLI rehberi](../cli.md) · [Geliştirme](../development.md)

# VHS demo kayıtları

Bu dizindeki `.tape` dosyaları terminal etkileşimlerini VHS ile GIF olarak kaydeder. Komutları depo kökünden çalıştırın. `Source`, `.venv` ve `Output` yolları depo köküne göre yazılmıştır.

## Senaryolar

| Kaynak | İçerik | Ağ | Çıktı |
| :--- | :--- | :--- | :--- |
| [overview.tape](overview.tape) | Sürüm, arama yardımı ve sepet seçenekleri | Gerekmez | `docs/demos/overview.gif` |
| [search.tape](search.tape) | ESP32 tablosu, stok/mağaza filtresi ve Markdown | Canlı mağazalar; sonuçlar önbellekten gelebilir | `docs/demos/search.gif` |
| [cart.tape](cart.tape) | Üç parçalık sepet ve özel Robotistan kargo kuralları | Canlı mağazalar; sonuçlar önbellekten gelebilir | `docs/demos/cart.gif` |
| [agent.tape](agent.tape) | Mock LLM ile BOM, uyumluluk ve alışveriş raporu | Mağaza aramaları canlıdır | `docs/demos/agent.gif` |
| [common.tape](common.tape) | Ortak terminal, ortam ve prompt ayarları | Senaryoya bağlı | Tek başına çalıştırılmaz |

`overview` arayüz tanıtımıdır. Diğer kayıtlar mağaza yanıtlarına bağlıdır; boş sonuç, hata veya değişen fiyat görülebilir. Mock LLM çıktıları örnek veridir. Mock seçimi tüm ajanı çevrimdışı yapmaz.

## Üretilmiş örnek

Ağ gerektirmeyen sürüm ve yardım kaydı:

![VHS ile CLI sürüm ve yardım tanıtımı](overview.gif)

## Kurulum

Python 3.10 veya üzeri, Bash, VHS ve FFmpeg gerekir. Dosyalar yerel VHS 2.0.0 ayrıştırıcısıyla doğrulanmıştır. `agent.tape` terminal geçmişinde gezinmek için `ScrollUp` ve `ScrollDown` kullanır; daha eski VHS sürümlerinde bu komutların desteğini kontrol edin. [VHS komut ve kurulum başvurusu](https://github.com/charmbracelet/vhs#readme)

macOS veya Homebrew kullanılan Linux ortamında:

```bash
brew install vhs ffmpeg
```

Depo kökünde uygulama ortamını hazırlayın:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[cli,agent]"
```

Yalnızca `overview`, `search` ve `cart` için `[cli]` yeterlidir. Shell kurulum betikleri veya kişisel profiliniz ek terminal çıktısı üretiyorsa kayıttan önce bunu kontrol edin.

## Doğrulama ve kayıt

Önce dört senaryonun sözdizimini doğrulayın. Bu adım terminal komutlarını çalıştırmaz, mağazalara bağlanmaz ve GIF üretmez.

```bash
vhs validate docs/demos/overview.tape docs/demos/search.tape docs/demos/cart.tape docs/demos/agent.tape
```

Önce ağ gerektirmeyen kaydı alın:

```bash
vhs docs/demos/overview.tape
```

Canlı mağaza kayıtlarını ayrı ayrı çalıştırın:

```bash
vhs docs/demos/search.tape
vhs docs/demos/cart.tape
vhs docs/demos/agent.tape
```

Her `Output` yolu yeniden kayıt sırasında aynı GIF'in üzerine yazar. `vhs --publish` kullanmayın; bu dosyalar için yerel çıktı yeterlidir. Mevcut [assets/demo.tape](../../assets/demo.tape) ve `assets/demo.gif` bu senaryolardan bağımsızdır.

## Sahne ve bekleme ayarları

[common.tape](common.tape), 1200 × 760 terminali, 18 px yazıyı, 15 FPS ve 35 ms yazma aralığını tanımlar. Ortak dosyayı değiştirmek bütün senaryoların görünümünü değiştirir.

| Komut | Amaç |
| :--- | :--- |
| `Hide` / `Show` | Ortam hazırlığını kayıt dışında tutar |
| `Wait+Line@180s /^robo-demo> *$/` | Son satırda prompt dönene kadar en fazla 180 saniye bekler |
| `Sleep 4s` | Sonuç tamamlandıktan sonra okunması için süre bırakır |
| `Ctrl+L` | Yeni sahne öncesinde ekranı temizler |
| `ScrollUp` / `ScrollDown` | Uzun ajan raporunun terminal geçmişinde gezinir |

Arama sahnelerinde 180, sepet sahnelerinde 300 ve ajan çalışmasında 600 saniyelik üst sınır vardır. Bu süreler GIF'in zorunlu uzunluğu değildir; prompt erken dönerse sonraki adıma geçilir. Yavaş sorgular kayıt boyutunu büyütür. Tekrarları ve aday sayısını düşük tutun.

Prompt'un dönmesi komutun başarıyla tamamlandığını kanıtlamaz. Kaydı paylaşmadan önce hata mesajlarını ve eksik sonuçları kontrol edin. `--store` CLI çıktısını filtreler; tek mağazaya ağ isteği garantisi vermez.

## Gizlilik ve çıktı kontrolü

Ortak dosya sağlayıcı anahtarlarını boşaltır ve Bash geçmiş dosyasını kapatır. Ajan senaryosu açıkça `--provider mock` kullanır; kayıtlı kimlik bilgilerini gösteren veya değiştiren bir komut içermez. Kaydı özel bir terminal ortamında alın; shell profilinizin yazdırdığı metinler de görüntüye girebilir.

GIF'i yayımlamadan önce tam oynatımda inceleyin: terminal taşması, okunabilirlik, görünen yerel yollar, gerçek anahtarlar ve hata mesajları. Görünen fiyatları kayıt tarihindeki gözlem olarak değerlendirin. Sepet planı, bulunan adaylar üzerinden hesaplanır ve küresel optimum garantisi vermez.

GIF çıktıları Git tarafından otomatik olarak dışlanmaz. Yalnızca gözden geçirilen dosyaları ekleyin; pre-commit büyük dosya sınırı 1000 KB'dır. Büyük bir kayıtta önce sahne sayısını, bekleme süresini, FPS'i veya terminal boyutunu azaltın.

## Sorun giderme

- `robo-demo>` prompt'u gelmiyorsa depo kökünde olduğunuzu ve `.venv/bin/activate` dosyasını kontrol edin.
- `command not found` görüyorsanız ilgili Python ekinin aynı `.venv` içinde kurulu olduğunu doğrulayın.
- `Wait` zaman aşımında kaydı başarı gibi paylaşmayın. Komutu terminalde ayrıca çalıştırıp nedenini inceleyin.
- Font cache yazma hatası oluşursa VHS'in işletim sistemi önbellek dizinine yazabildiği bir ortamda kayıt alın. `vhs validate` bu render gereksinimini denetlemez.
- Mağaza engeli veya boş sonuç için [sorun giderme](../troubleshooting.md) ve [sağlık paneli](../provider-health.md) rehberlerini kullanın.
