# Store plugin SDK

Harici sağlayıcılar ayrı Python paketleri olarak dağıtılabilir. SDK, kurulu paketlerin `robo_market_search.stores` entry point'lerini keşfeder ve yalnızca açıkça seçilen adları yükler. Çekirdeği değiştirmek veya mağaza sınıfını çekirdek depoya eklemek gerekmez. Ek framework/AI bağımlılığı yoktur.

## Yerleşik mağazalar ve ortak sözleşme

Robolink, Robotistan, Robo90, Direnç.net, Özdisan ve Motorobit çekirdek paketle birlikte gelir; ek kurulum veya `ROBO_STORE_PLUGINS` seçimi gerekmez. Mevcut sınıf importları, adlar ve dekoratör kaydı korunur. Bu mağazalar ayrı dağıtımlara bölünmez.

Yerleşik dekoratör kaydı, özel `StoreRegistry` ve harici entry-point yüklemesi aynı `validate_store_class` kontrolünü kullanır. API sürümü, kurucu/arama imzası, kimlik, yetenekler ve kargo metadata'sı her yolda doğrulanır. Desteklenen sürüm `robo_market_search.providers.PROVIDER_API_VERSION` ile tanımlanır; `BaseStore` bu sürümü varsayılan olarak sağlar.

```python
from robo_market_search import RobolinkClient, validate_store_class

validate_store_class(RobolinkClient)  # Instance oluşturmaz veya kayıt yapmaz.
```

Doğrudan/dekoratör kayıt hatası `ValueError`, harici yükleme hatası ise nedenini koruyan `StorePluginError` üretir. Geçersiz bir sürüm artık doğrudan kayıtta da reddedilir.

## Çalışan örnek paket

[examples/store-plugin](../examples/store-plugin), gerçek bir Python dağıtımı ve paket verisi içeren çevrimdışı bir örnektir. Ürünler ve kargo tutarları fixture verisidir; örnek herhangi bir mağazaya bağlanmaz.

Bu geliştirmeyi içeren çekirdek sürümünü ve örnek paketi aynı ortama kurun:

```sh
uv pip install --python .venv/bin/python -e .
uv pip install --python .venv/bin/python --no-deps ./examples/store-plugin
```

Keşif modülü içe aktarmaz; yükleme seçilen eklenti modülünü çalıştırır:

```python
from robo_market_search import Client, StoreRegistry, discover_store_plugins, load_store_plugins

for plugin in discover_store_plugins():
    print(plugin.name, plugin.distribution, plugin.version, plugin.value)

registry = StoreRegistry()
load_store_plugins(["examplecomponents"], registry=registry)
client = Client(use_cache=False, registry=registry)
products = client.search("LM358N", limit_per_store=1)
assert products[0].store == "ExampleComponents"
cart = client.cart_search(["LM358N"], quantities=[2])
assert cart.best_overall()[1] == 35.0  # Örnek ürünler 25 TL + örnek kargo 10 TL.
```

Özel registry yalnızca eklediğiniz sınıfları içerir; bu örnekte yerleşik altı mağaza aranmaz. Sınıfı yüklemeden önce oluşturulmuş istemciler de sonraki aramada registry güncellemesini görür. `search_async` aynı sözleşmeyi kullanır.

## Yeni sağlayıcı yazma

SDK protokol sürümü **1**. Normal bir `BaseStore` alt sınıfı dışa aktarın. Entry point üzerinden kullanılacak sınıfta `@register_store` kullanmayın; modül yüklenirken registry'yi değiştirmeyin.

```python
from robo_market_search import BaseStore, Product, ShippingInfo, StoreCapability


class MyStore(BaseStore):
    name = "MyStore"
    provider_api_version = 1
    display_name = "Mağazam"
    website = "https://example.com"
    shipping = ShippingInfo(flat_rate=10, free_shipping_min=100)
    capabilities = {StoreCapability.SEARCH, StoreCapability.STOCK_STATUS}

    def search(self, query: str, limit: int = 10) -> list[Product]:
        # Kendi HTTP/parsing kodunuzu burada çağırın. Bu örnek canlı mağaza değildir.
        if limit <= 0 or not query.strip():
            return []
        return [Product(
            name=query,
            price=10.0,
            currency="TL",
            url="https://example.com/fixture-part",
            store=self.name,
            in_stock=True,
            stock_quantity=5,
            stock_confirmed=True,
            stock_status="in_stock",
        )][:limit]
```

Paketinizin `pyproject.toml` dosyasında entry point tanımlayın:

```toml
[project]
name = "my-robo-store"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["robo-market-search"]

[project.entry-points."robo_market_search.stores"]
mystore = "my_store_package:MyStore"
```

Build backend ve `src` layout ayarları için [örnek pyproject](../examples/store-plugin/pyproject.toml) dosyasına bakın. Kendi dağıtımınızın test ettiği çekirdek sürüm aralığını bağımlılık bildiriminizde sabitleyin; SDK protokol sürümü dağıtımın sürüm numarasından ayrıdır. Paket metadata ve keşif mekanizması [PyPA entry-point standardını](https://packaging.python.org/en/latest/specifications/entry-points/) kullanır.

## Sağlayıcı sözleşmesi

| Alan | Gereksinim |
| :--- | :--- |
| `name` | ASCII harf/rakamla başlayan, yalnızca harf/rakam/alt çizgi/tire içeren benzersiz ad. `identifier()` bunun küçük harfli karşılığıdır. `get(name)` exact; `get_by_key(id)` normalize edilmiş anahtarı kullanır. |
| Entry-point adı | Sınıfın `identifier()` değeriyle aynı küçük harfli ad; örnekte `mystore`. |
| `provider_api_version` | Tamsayı `1`; desteklenmeyen sürüm hiçbir kayıt yolunda kabul edilmez. |
| Kurucu | Argümansız çağrılabilir. Kurucuda ağ çağrısı yapmayın; istemci registry'deki sağlayıcıları ilk aramada oluşturur. |
| `search(self, query, limit=10)` | Pozisyonel `query` ve `limit` kabul eder; `list[Product]` döndürür. Ürün `store` alanı sınıfın `name` değeri olmalıdır. Sonuç sayısı pozitif limiti aşmaz; boş sorgu veya sıfır/negatif limit arama isteği göndermeden `[]` döndürür. |
| `capabilities` | `StoreCapability` kümesi; `SEARCH` zorunlu. Yalnızca gerçekten uygulanan yetenekleri ekleyin. |
| `website` / `display_name` | String metadata. Gerçek mağazada canonical HTTPS storefront ve kullanıcıya gösterilecek ad kullanın. URL host'u teklif takibi doğrulamasında kullanılır. |
| `shipping` | `None` veya sonlu, negatif olmayan `ShippingInfo`. `None` aramayı engellemez, ancak sağlayıcı sepet planına alınmaz. Bilinmeyen kargo ücretini uydurmayın. |
| Stok | Bilinmeyen stok adedi `None`; doğrulanmamış, ön sipariş ve stok dışı durumları korunmalı. |
| Kimlik ve adet | Varsa MPN, üretici, paket, footprint, SI özellikleri, MOQ ve paket katı; eksik kimlik tahmin edilmemeli. |
| Hatalar | Terminal ağ/parsing hatalarını boş başarıya çevirmeyin. Hook ve sağlık telemetrisi için istisnayı yükseltin veya yutulan terminal hatayı `mark_search_failure(error)` ile bildirin. |

Kurucu/arama imzası, ad, yetenekler ve kargo metadata'sı kayıt öncesinde kontrol edilir. Bu kontrol ağ ayrıştırıcısının veya her ürün satırının doğru olduğunu kanıtlamaz. Parser ve ürün sözleşmesi testleri eklenti sahibinin sorumluluğundadır. `SchemaDriftError` değişen/eksik kapsayıcıları; `PartialResponseError` iyi satırlar korunurken sağlıksız yanıtı belirtmek için kullanılabilir.

## Açık yükleme ve hata davranışı

```python
from robo_market_search import StorePluginError, load_store_plugins

try:
    load_store_plugins(["mystore"])  # Varsayılan process-local registry'ye ekler.
except StorePluginError as error:
    print(error)
    raise
```

- Paketi kurmak veya çekirdeği import etmek tek başına eklentiyi çalıştırmaz. `discover_store_plugins()` metadata döndürür; eklenti modülünü import etmez.
- `load_store_plugins` açık bir ad listesi ister; string yerine liste/iterable verin. Boş liste keşif dahi yapmaz. İstenen adlar trim/küçük harf normalizasyonundan geçer.
- Eksik veya birden çok dağıtımda aynı adla tanımlanmış entry point varsa seçili modüller import edilmeden hata döner. Seçilmemiş bozuk eklenti yüklenmez.
- Modül importu, sınıf/sürüm sözleşmesi veya kayıt çakışması hatasında `StorePluginError` yükselir. Yükleyicinin kendi toplu kayıt işlemi atomiktir; kısmi sağlayıcı listesi bırakmaz.
- Aynı sınıfları tekrar yüklemek idempotent'tir. Farklı sınıf aynı ad/anahtarla mevcut sağlayıcıyı sessizce değiştiremez. Normal registry API'sindeki `register(cls, replace=True)` yalnızca bilinçli aynı-ad değişimi içindir; entry-point yükleyicisi bu seçeneği kullanmaz.
- Önceki `register(cls)` davranışındaki aynı-ad üzerine örtük yazma artık hata verir. Farklı harf büyüklüğüyle aynı anahtarı kaydetmek `replace=True` ile de reddedilir.
- Yükleme eklemelidir: ortam listesinden bir adı silmek çalışan process'ten sağlayıcıyı kaldırmaz. Yeniden başlatın veya `registry.unregister(Store.name)` kullanın. Sonraki istemci keşfi eski instance/alias'ı temizler; registry kümesi cache bağlamına dahildir.
- Python eklentileri güvenilen kod olarak çalışır; bu bir sandbox değildir. Import yan etkileri geri alınamaz. Eklentiler kendi kendine global kayıt yapmamalı; seçim, kurulum ve paket kaynağı uygulama sahibinin sorumluluğundadır.

## CLI, REST ve diğer tüketiciler

Varsayılan `Client` kurucusu süreç ortamındaki virgülle ayrılmış açık seçim listesini okur:

```sh
ROBO_STORE_PLUGINS=mystore,anotherstore robo-search search "LM358N"
```

Bu komut yerleşik sağlayıcıları da kullanır; izole çevrimdışı deneme için yukarıdaki özel registry örneğini kullanın. Özel registry verilen istemciler ortam listesini okumaz. `search_provider` mevcut registry'yi kullanır; tek başına keşif/yükleme yapmaz. Önce `load_store_plugins` çağırın veya varsayılan `Client` oluşturun.

`robo-api`, `ROBO_STORE_PLUGINS` ayarını uygulama fabrikasında yükler; süreç ortamı ve API'nin `.env` dosyası desteklenir. Değer JSON dizi değil, `mystore,anotherstore` biçiminde string'dir. Bozuk veya eksik seçili eklenti başlangıcı başarısız yapar. Kayıt sonrası REST sağlayıcı/sağlık/kargo listeleri, tek sağlayıcı araması, teklif URL doğrulaması ve web mağaza filtreleri aynı varsayılan registry'yi görür. API kurulu eklentileri uzaktan yükleten bir endpoint sunmaz.

`BaseStore`, modeller, registry ve yükleme yardımcıları çekirdek SDK'dadır. AI veya FastAPI gerektirmez. `STORE_NAMES` ve `SHIPPING_DEFAULTS` eski uyumluluk snapshot'larıdır; yeni dinamik entegrasyon için registry ve `shipping_defaults()` kullanın. Yeni CLI bayrağı üretimi, hot-install/reload, entry-point üzerinden factory/instance alma ve process izolasyonu bu sözleşmeye dahil değildir.

## Uygulama entegrasyonu

Tauri/React uygulaması etkin API kataloğunu arama, ürün kartları, mağaza sağlık ekranı ve kargo ayarları için ortak kullanır. Kargo kuralı olmayan sağlayıcılar kargo ayarlarında gösterilmez. Sağlık ekranından liste yenilenebilir; yeni Python paketleri backend yeniden başlatıldığında yüklenir. Dondurulmuş Tauri sidecar için plugin build sırasında `scripts/build_sidecar.py --store-plugin NAME` ile açıkça dahil edilmelidir; runtime seçimi ayrıca gereklidir. [Uygulama kurulumu ve sınırları](../app/README.md#mağaza-eklentileri)

## Test ve CI

Eklenti paketinizde başarılı, boş, bozuk ve kısmi yanıtlar için temizlenmiş HTML/JSON fixture testleri yazın. Ağ gerektirmeyen örnek: [paket verisi](../examples/store-plugin/src/robo_example_store/data/products.json).

```sh
make check
make test
```

[Yerleşik sözleşme testleri](../tests/test_store_contract.py), altı mağazanın aynı özel registry üzerinden sync/async aramasını, ürün/kargo metadata'sını ve boş sorgu/limit davranışını ortak çevrimdışı fixture'larla doğrular. Eski `search_component` metotları kendi uyumluluk davranışlarını korur.

[SDK regresyon testleri](../tests/test_store_plugins.py); keşif/yükleme ayrımını, seçimi, çakışmayı, atomik/eşzamanlı kaydı, SDK alan adlarıyla çakışmayı, sync/async/cache/sepet ve API metadata entegrasyonunu kapsar.

[CI](../.github/workflows/test.yml) ayrıca Python 3.10, 3.11 ve 3.12'de çekirdek ve örnek eklenti wheel'lerini üretir, yalnızca bu paketleri/çekirdek bağımlılıklarını yeni bir venv'e kurar ve checkout dışından [kurulu paket kontrolünü](../scripts/verify_store_plugin.py) çalıştırır. Kurulu çekirdekte altı yerleşik sağlayıcının harici yükleme olmadan bulunması ve aynı sözleşmeden geçmesi de denetlenir. Böylece yalnızca source-path monkeypatch testine dayanılmaz; gerçek entry point, JSON paket verisi ve temel bağımlılık sınırı doğrulanır. Smoke test ürün/AI servisine bağlanmaz. [Yerel wheel doğrulaması](../examples/store-plugin/README.md)

## Mevcut modül kaydı

Depo içi sağlayıcılar veya elle bootstrap edilen modüller için `@register_store` desteği devam eder. Bu yol modül importunda kayıt yapar; kurulu entry-point keşfinden ayrıdır. [Yerleşik sağlayıcılar](providers.md)
