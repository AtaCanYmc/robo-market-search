# @robo-market-search/sdk

[![npm version](https://img.shields.io/npm/v/@robo-market-search/sdk.svg)](https://www.npmjs.com/package/@robo-market-search/sdk)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://github.com/AtaCanYmc/robo-market-search/blob/main/LICENSE)
[![Node.js](https://img.shields.io/badge/node-%3E%3D22-brightgreen.svg)](https://nodejs.org/)
[![CI](https://github.com/AtaCanYmc/robo-market-search/actions/workflows/test.yml/badge.svg)](https://github.com/AtaCanYmc/robo-market-search/actions/workflows/test.yml)

[Robo Market Search](https://github.com/AtaCanYmc/robo-market-search) FastAPI OpenAPI sözleşmesinden üretilen TypeScript tipleri ve `openapi-fetch` tabanlı HTTP istemcisi.

Standart REST API'nin **28 işlemini** tam tip güvenliğiyle kapsar: 6 Türk elektronik/robotik mağazasında arama (Robolink, Robotistan, Robo90, Direnç.net, Özdisan, Motorobit), harici mağaza eklentileri, kargo dahil sepet optimizasyonu, BYOK donanım ajanı ve SSE akışı, teklif takip listesi (watchlist) ile deterministik mühendislik/belge doğrulama uç noktaları.

Paket yalnızca ESM JavaScript, `.d.ts` bildirimleri ve OpenAPI şema snapshot'ı içerir; kullanım için Python veya kod üreticisi gerekmez, çalışan bir Robo Market Search REST API sunucusu gerekir.

## İçindekiler

- [Kurulum ve Gereksinimler](#kurulum-ve-gereksinimler)
- [Hızlı Başlangıç](#hızlı-başlangıç)
- [Paket Dışa Aktarımları (Exports)](#paket-dışa-aktarımları-exports)
- [API Kapsamı (28 İşlem)](#api-kapsamı-28-i̇şlem)
- [Kullanım Örnekleri](#kullanım-örnekleri)
  - [Tekli ve toplu arama](#tekli-ve-toplu-arama)
  - [Hata yönetimi, iptal ve middleware](#hata-yönetimi-iptal-ve-middleware)
  - [Sağlayıcılar, harici eklentiler ve mağaza sağlığı](#sağlayıcılar-harici-eklentiler-ve-mağaza-sağlığı)
  - [Sepet optimizasyonu ve kargo kuralları](#sepet-optimizasyonu-ve-kargo-kuralları)
  - [Donanım ajanı, BYOK ve SSE akışı](#donanım-ajanı-byok-ve-sse-akışı)
  - [Teklif takip listesi (Watchlist)](#teklif-takip-listesi-watchlist)
  - [Mühendislik ve belge uç noktaları](#mühendislik-ve-belge-uç-noktaları)
- [Güvenlik, BYOK ve Tarayıcı Notları](#güvenlik-byok-ve-tarayıcı-notları)
- [Yerel Geliştirme, Şema Üretimi ve Doğrulama](#yerel-geliştirme-şema-üretimi-ve-doğrulama)
- [npm'e Yayınlama (Trusted Publishing)](#npme-yayınlama-trusted-publishing)
- [Lisans](#lisans)

## Kurulum ve Gereksinimler

```bash
npm install @robo-market-search/sdk
# veya
pnpm add @robo-market-search/sdk
yarn add @robo-market-search/sdk
bun add @robo-market-search/sdk
```

- **Çalışma zamanı**: Node.js `>=22` (yerleşik `fetch`) veya modern tarayıcı/bundler ortamı.
- **Modül biçimi**: Yalnızca ESM (`"type": "module"`). CommonJS (`require`) çıktısı üretilmez.
- **API sunucusu**: Çalışan bir `robo-api` örneği (ör. `http://127.0.0.1:8000` veya Docker Compose). Sunucunun varsayılan ön eki `/api/v1`'dir; farklı bir `API_V1_PREFIX` kullanıyorsanız şemayı o sunucudan yeniden üretmeniz gerekir.
- **Tarayıcı kullanımı**: API sunucusundaki `CORS_ORIGINS` ayarı tarayıcı origin'inize izin vermelidir.

## Hızlı Başlangıç

```ts
import { createRoboMarketClient } from "@robo-market-search/sdk";

const client = createRoboMarketClient({
  baseUrl: "http://127.0.0.1:8000",
});

// 1. Sunucu sağlık kontrolü
const health = await client.GET("/health");
console.log(health.data);

// 2. 6 mağazada paralel ürün arama
const { data, error, response } = await client.POST("/api/v1/search", {
  body: {
    query: "ESP32-WROOM",
    limit: 5,
    use_cache: true,
  },
});

if (error) {
  console.error(response.status, error.message);
} else {
  for (const product of data.products ?? []) {
    console.log(product.store, product.title, product.price);
  }
}
```

> `baseUrl`, API sunucusunun kökü veya reverse proxy ön ekidir. Sonuna `/api/v1` eklemeyin; üretilen yollar `/api/v1` ön ekini zaten içerir.

## Paket Dışa Aktarımları (Exports)

| Giriş noktası | İçerik |
| :--- | :--- |
| `@robo-market-search/sdk` | `createRoboMarketClient`, `RoboMarketClient`, `RoboMarketClientOptions`, `Middleware`, `paths`, `components`, `operations` |
| `@robo-market-search/sdk/schema` | Yalnızca OpenAPI'den üretilen TypeScript şema tipleri (`paths`, `components`, `operations`) |
| `@robo-market-search/sdk/openapi.json` | Bu paketin üretildiği normalize edilmiş OpenAPI 3.x JSON snapshot'ı |

## API Kapsamı (28 İşlem)

| Kategori | Uç noktalar |
| :--- | :--- |
| **Sağlık** | `GET /health`, `GET /api/v1/health` |
| **Arama** | `POST /api/v1/search`, `POST /api/v1/search/batch` |
| **Sağlayıcılar** | `GET /api/v1/providers/`, `GET /api/v1/providers/health`, `POST /api/v1/providers/{provider}` |
| **Sepet & Kargo** | `POST /api/v1/optimize`, `GET /api/v1/optimize/shipping` |
| **Donanım Ajanı** | `POST /api/v1/agent/analyze`, `POST /api/v1/agent/bom`, `POST /api/v1/agent/bom/stream`, `POST /api/v1/agent/search`, `POST /api/v1/agent/optimize` |
| **Takip Listesi (Watchlist)** | `GET /api/v1/watchlist/offers`, `POST /api/v1/watchlist/offers`, `PATCH /api/v1/watchlist/offers/{offer_id}`, `DELETE /api/v1/watchlist/offers/{offer_id}`, `GET /api/v1/watchlist/offers/{offer_id}/history`, `GET /api/v1/watchlist/notifications`, `POST /api/v1/watchlist/notifications/{notification_id}/read` |
| **Mühendislik & Belgeler** | `POST /api/v1/alternatives`, `POST /api/v1/compatibility/check`, `POST /api/v1/datasheets/extract`, `POST /api/v1/datasheets/extract/pdf`, `POST /api/v1/documents/ocr`, `POST /api/v1/schematics/extract`, `POST /api/v1/schematics/review` |

Tam REST API sözleşmesi için [API dokümantasyonuna](https://github.com/AtaCanYmc/robo-market-search/blob/main/docs/api.md) bakın.

## Kullanım Örnekleri

### Tekli ve toplu arama

İstek gövdesindeki fazladan (şema dışı) alanları derleme zamanında yakalamak için `satisfies` kullanın:

```ts
import { createRoboMarketClient } from "@robo-market-search/sdk";
import type { components } from "@robo-market-search/sdk";

const client = createRoboMarketClient({ baseUrl: "http://127.0.0.1:8000" });

const body = {
  query: "LM358N",
  limit: 5,
  use_cache: false,
} satisfies components["schemas"]["SearchRequest"];

const single = await client.POST("/api/v1/search", { body });

const batch = await client.POST("/api/v1/search/batch", {
  body: {
    queries: ["ESP32", "DHT22", "0.96 OLED"],
    limit: 3,
  },
});
```

### Hata yönetimi, iptal ve middleware

- `2xx` yanıtları `{ data, response }`, `4xx`/`5xx` yanıtları `{ error, response }` olarak döner.
- Boş `204` yanıtları JSON olarak ayrıştırılmaz.
- Ağ hataları ve iptal (`AbortController`), promise rejection fırlatır.
- HTTP `200` içinde dönen `success: false` durumları uygulama tarafından ayrıca kontrol edilmelidir.
- İstemci otomatik retry yapmaz.

```ts
import { createRoboMarketClient, type Middleware } from "@robo-market-search/sdk";

const client = createRoboMarketClient({ baseUrl: "http://127.0.0.1:8000" });

// İsteğe bağlı middleware (ör. istek süre ölçümü veya özel başlık)
const timingMiddleware: Middleware = {
  async onRequest({ request }) {
    return request;
  },
  async onResponse({ response }) {
    return response;
  },
};
client.use(timingMiddleware);

// AbortController ile zaman aşımı / iptal
const controller = new AbortController();
const pending = client.POST("/api/v1/search", {
  body: { query: "LM358N" },
  signal: controller.signal,
});
controller.abort();

try {
  await pending;
} catch (err) {
  console.warn("İstek iptal edildi veya ağ hatası oluştu:", err);
}
```

### Sağlayıcılar, harici eklentiler ve mağaza sağlığı

Sağlayıcı anahtarları sabit bir TypeScript enum'una kilitlenmez; backend'de etkin olan harici mağaza eklentileri de aynı uç noktadan sorgulanabilir:

```ts
const providers = await client.GET("/api/v1/providers/");
const health = await client.GET("/api/v1/providers/health");

const pluginSearch = await client.POST("/api/v1/providers/{provider}", {
  params: { path: { provider: "robolink" } },
  body: { query: "LM358N", limit: 3 },
});
```

Harici mağaza eklentisi kurulumu için [Eklenti Geliştirme Rehberi](https://github.com/AtaCanYmc/robo-market-search/blob/main/docs/plugin-development.md) sayfasına bakın.

### Sepet optimizasyonu ve kargo kuralları

```ts
const shippingRules = await client.GET("/api/v1/optimize/shipping");

const cart = await client.POST("/api/v1/optimize", {
  body: {
    items: [
      { query: "ESP32", quantity: 2 },
      { query: "DHT22", quantity: 1 },
    ],
  },
});
```

### Donanım ajanı, BYOK ve SSE akışı

LLM anahtarlarını çağrı bazında BYOK başlıklarıyla geçin:

```ts
await client.POST("/api/v1/agent/analyze", {
  params: {
    header: {
      "X-Provider": "openai",
      "X-API-Key": requestKey,
    },
  },
  body: { prompt: "WiFi destekli sıcaklık ölçümü" },
});
```

SSE akışı ham `ReadableStream<Uint8Array>` olarak döner. Ağ chunk'ları bir event veya JSON sınırı değildir; uygulama katmanı SSE event ayrıştırması yapmalıdır:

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

### Teklif takip listesi (Watchlist)

Takip listesi uç noktaları kullanıcıya özel `X-Watch-Key` UUID başlığı gerektirir; aynı takip listesine erişmek için aynı UUID'yi tekrar kullanın:

```ts
const owner = { params: { header: { "X-Watch-Key": ownerUuid } } };

const offers = await client.GET("/api/v1/watchlist/offers", owner);
const notifications = await client.GET("/api/v1/watchlist/notifications", owner);

await client.DELETE("/api/v1/watchlist/offers/{offer_id}", {
  params: {
    path: { offer_id: 1 },
    header: { "X-Watch-Key": ownerUuid },
  },
});
```

### Mühendislik ve belge uç noktaları

```ts
const alternatives = await client.POST("/api/v1/alternatives", {
  body: { part_number: "74HC595" },
});
```

## Güvenlik, BYOK ve Tarayıcı Notları

- **Sıfır gizli anahtar saklama**: SDK anahtar üretmez, ortam değişkenlerinden anahtar okumaz ve `localStorage`/`sessionStorage` kullanmaz.
- **Paylaşılan istemci güvenliği**: Birden fazla kullanıcıya hizmet veren bir sunucuda tek bir `client` örneği paylaşıyorsanız `X-API-Key` ve `X-Watch-Key` başlıklarını her zaman çağrı bazında (`params.header`) verin.
- **`baseUrl` vs `base_url`**: `createRoboMarketClient({ baseUrl })` Robo Market Search REST API sunucusunu gösterir; ajan payload'ındaki `base_url` ise LLM sağlayıcısının adresidir.
- **Runtime doğrulama**: Üretilen TypeScript tipleri derleme zamanı sözleşmesidir; sayısal sınırlar, UUID biçimi ve iş kuralları sunucuda doğrulanır. Ajan yanıtları ve serbest hata detayları `unknown` alanlar içerebilir.
- **BYOK başlık önceliği**: Ayrıntılar için [REST başlık sözleşmesine](https://github.com/AtaCanYmc/robo-market-search/blob/main/docs/api.md#byok-headers) bakın.

## Yerel Geliştirme, Şema Üretimi ve Doğrulama

Kaynak zinciri: FastAPI router/model'leri → `scripts/export_openapi.py` → `openapi.json` → `src/schema.ts` → `dist/`.

```bash
# Depo kökünde (Python API bağımlılıkları kurulu):
.venv/bin/python scripts/export_openapi.py --check

# sdks/typescript içinde:
npm ci
npm run generate:check
npm test
npm run test:package

# Depo kökünde (gerçek FastAPI + offline fixture):
.venv/bin/python scripts/verify_typescript_sdk.py
```

Yerel tarball oluşturup başka bir projede test etmek için:

```bash
cd sdks/typescript
npm pack --pack-destination /tmp
npm install /tmp/robo-market-search-sdk-0.1.0.tgz
```

CI kod üretimi Python 3.11 ve `codegen-constraints.txt` içindeki sabitlenmiş FastAPI/Pydantic sürümlerini kullanır. Aynı snapshot'ı üretmek için:

```bash
python3.11 -m venv /tmp/robo-sdk-codegen
/tmp/robo-sdk-codegen/bin/python -m pip install -c sdks/typescript/codegen-constraints.txt -e ".[api,dev]"
/tmp/robo-sdk-codegen/bin/python scripts/export_openapi.py
```

## npm'e Yayınlama (Trusted Publishing)

`@robo-market-search/sdk`, uzun ömürlü bir `NPM_TOKEN` sırrı tutmadan GitHub Actions OIDC npm Trusted Publishing ile yayımlanır. Sürüm yükseltme, `package.json`/`package-lock.json` güncelleme, `sdks/typescript/CHANGELOG.md` ve `sdk-ts-v*` etiketleri [Release Please](https://github.com/AtaCanYmc/robo-market-search/blob/main/.github/workflows/release-please.yml) tarafından otomatik yönetilir.

### Tek seferlik kurulum

1. GitHub depo ayarlarında (**Settings → Environments**) `npm` adında bir environment oluşturun.
2. npmjs.com üzerinde `@robo-market-search/sdk` paketinin **Settings → Trusted Publisher** bölümünden GitHub Actions kayıtlarını ekleyin:
   - **Otomatik yayın (Release Please)**: Owner `AtaCanYmc`, Repository `robo-market-search`, Workflow filename `release-please.yml`, Environment `npm`
   - **Elle / `dry_run` yayın**: Owner `AtaCanYmc`, Repository `robo-market-search`, Workflow filename `publish-typescript-sdk.yml`, Environment `npm`

### Sürüm yayımlama

`sdks/typescript/` altında Conventional Commits ile yapılan değişiklikler `main`'e birleştirildiğinde Release Please otomatik olarak sürüm PR'ı açar; PR birleştirildiğinde `sdk-ts-v<version>` etiketi kesilir ve `release-please.yml` paketi `--provenance --access public` ile npm'e yayımlar. Yayın öncesi kontrol veya kurtarma için Actions sekmesinden **Publish TypeScript SDK to npm** (`publish-typescript-sdk.yml`) iş akışını `dry_run: true` ile elle tetikleyebilirsiniz.

## Lisans

[Apache-2.0](https://github.com/AtaCanYmc/robo-market-search/blob/main/LICENSE)
