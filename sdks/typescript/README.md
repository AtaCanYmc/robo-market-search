# Robo Market Search TypeScript SDK

FastAPI OpenAPI sözleşmesinden üretilen TypeScript tipleri ve `fetch` tabanlı HTTP istemcisi. Standart API'nin 28 işlemini kapsar: arama, sağlayıcı/plugin metadata'sı, sepet, ajan, mühendislik, takip listesi ve sağlık. Python çekirdeğine JavaScript bağımlılığı eklemez.

Paket adı `@robo-market-search/sdk`, bu ilk yerel SDK paketinin bağımsız sürümü `0.1.0`'dır. Paket `private: true` durumundadır; npm registry'ye yayımlanmadı. Python sürümünü veya Release Please dosyalarını değiştirmez. Node.js 22+ ve modern tarayıcı/bundler ortamları hedeflenir; çıktı ESM JavaScript ve `.d.ts` dosyalarıdır. CommonJS çıktısı üretilmez.

## Yerel kurulum

Depo kökünde Python API geliştirme ortamı hazırken:

```sh
.venv/bin/python scripts/export_openapi.py
cd sdks/typescript
npm ci
npm run generate
npm test
npm pack --pack-destination /tmp
```

Başka bir JavaScript/TypeScript projesinde:

```sh
npm install /tmp/robo-market-search-sdk-0.1.0.tgz
```

Paket kullanılırken Python veya bir kod üreticisi gerekmez; çalışan REST API gerekir. Tarball, derlenmiş istemciyi, tipleri, OpenAPI snapshot'ını ve lisansı içerir. CORS ayarı tarayıcıdan erişime izin vermelidir. Sunucunun varsayılan sözleşmesi `/api/v1`'dir; farklı `API_V1_PREFIX` kullanılıyorsa o sözleşmeden yeniden tip üretilmelidir.

## Arama ve hata yönetimi

```ts
import { createRoboMarketClient } from "@robo-market-search/sdk";
import type { components } from "@robo-market-search/sdk";

const client = createRoboMarketClient({
  baseUrl: "http://127.0.0.1:8000",
});
const body = {
  query: "LM358N",
  limit: 5,
  use_cache: false,
} satisfies components["schemas"]["SearchRequest"];

const { data, error, response } = await client.POST("/api/v1/search", { body });
if (error) {
  console.error(response.status, error.message);
} else {
  console.log(data.products);
}
```

`baseUrl`, API sunucusunun kökü veya reverse proxy prefix'idir. Sonuna `/api/v1` eklemeyin; üretilen yollar bunu zaten içerir. Payload içindeki `base_url` ise LLM sağlayıcısının adresidir ve backend kurallarına tabidir; SDK'nın `baseUrl` seçeneğiyle farklı amaçlara hizmet eder.

4xx/5xx yanıtları `{ error, response }`, 2xx yanıtları `{ data, response }` olarak döner. Boş 204 yanıtı JSON olarak ayrıştırılmaz. Ağ hataları ve iptal, promise rejection üretir. HTTP 200 içindeki `success: false` ayrıca uygulama tarafından ele alınmalıdır. İstemci otomatik retry yapmaz.

JavaScript'te aynı import ve çağrılar kullanılabilir; tip açıklamaları zorunlu değildir. TypeScript'te yol, HTTP metodu, parametreler, alan tipleri ve yanıtlar şemadan çıkarılır. Ek literal alanlarını da denetlemek için yukarıdaki gibi `satisfies` kullanın. Sayısal limitler, UUID biçimi ve iş kuralları sunucuda doğrulanır; üretilen tipler runtime JSON doğrulaması yapmaz. OpenAPI'de serbest JSON olarak tanımlanan ajan verisi ve hata detayları `unknown` alanlar içerebilir.

## Pluginler ve sepet

```ts
const providers = await client.GET("/api/v1/providers/");
const plugin = await client.POST("/api/v1/providers/{provider}", {
  params: { path: { provider: "examplecomponents" } },
  body: { query: "LM358N", limit: 1 },
});
const cart = await client.POST("/api/v1/optimize", {
  body: { items: [{ query: "LM358N", quantity: 2 }] },
});
```

Sağlayıcılar sabit bir TypeScript enum'una kilitlenmez; backend'de etkin pluginler katalogdan alınır. SDK plugin kurmaz veya yüklemez. [Backend plugin kurulumu](../../docs/plugin-development.md)

## BYOK, takip anahtarı ve iptal

`requestKey` ve `ownerUuid`, uygulamanızın çağrıya sağladığı değerlerdir. Aynı takip listesine erişmek için aynı UUID'yi tekrar kullanın.

```ts
await client.POST("/api/v1/agent/analyze", {
  params: { header: { "X-Provider": "openai", "X-API-Key": requestKey } },
  body: { prompt: "WiFi destekli sıcaklık ölçümü" },
});

const owner = { params: { header: { "X-Watch-Key": ownerUuid } } };
const offers = await client.GET("/api/v1/watchlist/offers", owner);

const controller = new AbortController();
const pending = client.POST("/api/v1/search", {
  body: { query: "LM358N" }, signal: controller.signal,
});
controller.abort();
try { await pending; } catch (error) { /* İptal veya ağ hatasını göster. */ }
```

SDK anahtar üretmez, ortamdan anahtar okumaz ve tarayıcı depolamasına yazmaz. Paylaşılan istemcilerde kullanıcıya özel başlıkları çağrı bazında verin. BYOK, tüm API'ye erişim kimlik doğrulaması değildir; takip listesi ayrı `X-Watch-Key` UUID'si kullanır. [REST başlık sözleşmesi](../../docs/api.md#byok-headers)

## SSE

```ts
const streamController = new AbortController();
const { data, error } = await client.POST("/api/v1/agent/bom/stream", {
  body: { prompt: "WiFi sıcaklık sensörü", provider: "mock" },
  parseAs: "stream",
  signal: streamController.signal,
});
if (error) throw new Error(error.message);
if (data) {
  const reader = data.getReader();
  const decoder = new TextDecoder();
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      console.log(decoder.decode(value, { stream: true }));
    }
  } finally {
    await reader.cancel();
    reader.releaseLock();
  }
}
```

SSE ham `ReadableStream` olarak döner. Ağ chunk'ları bir event veya JSON sınırı değildir; uygulama event ayrıştırması yapmalıdır. Akış başladıktan sonraki hata bir SSE event'i olabilir. Tipli SSE event payload kataloğu, parser ve otomatik yeniden bağlanma bu ilk paketin kapsamında değildir. `mock`, LLM çağrısını engeller; normal BOM akışının mağaza araması yapabileceğini unutmayın.

## Üretim ve doğrulama

Kaynak zinciri: FastAPI router/model'leri → `scripts/export_openapi.py` → `openapi.json` → `src/schema.ts` → `dist/`.

```sh
# Depo kökü, Python API bağımlılıkları kurulu:
.venv/bin/python scripts/export_openapi.py --check

# sdks/typescript içinde:
npm run generate:check
npm test
npm run test:package

# Depo kökü; gerçek FastAPI + offline fixture, yerel port açar:
.venv/bin/python scripts/verify_typescript_sdk.py
```

Exporter boş çalışma dizini, temiz ortam ve izole Python kullanır; kullanıcı `.env` dosyasını, plugin seçimini ve anahtarlarını snapshot'a taşımaz. API lifespan'ını başlatmaz. Release Please sürüm değişikliklerinin anlamsız tip farkı üretmemesi için yalnızca `info.version` alanı `schema-snapshot` olarak normalize edilir; sunucunun gerçek sürümü `/health` üzerinden alınır.

CI kod üretimi Python 3.11 ve `codegen-constraints.txt` içindeki FastAPI/Pydantic sürümlerini kullanır. Bunlar API deployment'ına eklenen runtime kısıtları değildir. Şema üretiminde başka sürümler farklı metadata üretebilir. Aynı sonucu üretmek için ayrı bir ortam kurabilirsiniz:

```sh
# Depo kökünde:
python3.11 -m venv /tmp/robo-sdk-codegen
/tmp/robo-sdk-codegen/bin/python -m pip install -c sdks/typescript/codegen-constraints.txt -e ".[api,dev]"
/tmp/robo-sdk-codegen/bin/python scripts/export_openapi.py
```

CI, Node.js 22/24 üzerinde schema/type drift, pozitif/negatif derleme sözleşmeleri, HTTP/SSE taşıma testleri, gerçek FastAPI entegrasyonu ve checkout dışından tarball kurulumunu doğrular. Tarball testi yalnızca fixture `fetch` kullanır. FastAPI smoke sunucusu yalnızca fixture sağlayıcısını arar; gerçek mağaza ve LLM çağrısı yapmaz.

Üretici: [openapi-typescript](https://openapi-ts.dev/introduction). HTTP taşıması ve middleware seçenekleri: [openapi-fetch](https://openapi-ts.dev/openapi-fetch/). Uygulamanın mevcut React API adaptörünün bu pakete taşınması ve npm yayını ayrı işlerdir.
