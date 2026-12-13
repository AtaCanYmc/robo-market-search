import { createRoboMarketClient } from "../src/index.js";
import type { components, paths } from "../src/index.js";

const client = createRoboMarketClient({ baseUrl: "http://127.0.0.1:8000" });

// Compile-only contracts. This function is never invoked; invalid requests must
// remain compiler errors, and valid requests must not require server defaults.
async function contracts() {
  const search = await client.POST("/api/v1/search", { body: { query: "LM358N" } });
  if (search.data) {
    const amount: number | undefined = search.data.products?.[0]?.price;
    void amount;
  }
  if (search.error) {
    const message: string = search.error.message;
    void message;
  }
  await client.GET("/api/v1/providers/");
  await client.POST("/api/v1/providers/{provider}", {
    params: { path: { provider: "custom_plugin" } }, body: { query: "LM358N" },
  });
  await client.POST("/api/v1/optimize", { body: { items: [{ query: "LM358N", quantity: 2 }] } });
  await client.GET("/api/v1/watchlist/offers", { params: { header: { "X-Watch-Key": "owner-uuid" } } });
  const stream = await client.POST("/api/v1/agent/bom/stream", {
    body: { prompt: "Fixture project", provider: "mock" }, parseAs: "stream",
    params: { header: { "X-API-Key": "request-only" } },
  });
  const body: ReadableStream<Uint8Array> | null | undefined = stream.data;
  void body;

  // @ts-expect-error Unknown paths must not compile.
  await client.GET("/api/v1/not-an-endpoint");
  // @ts-expect-error Search is a POST endpoint.
  await client.GET("/api/v1/search");
  // @ts-expect-error A required request body is missing.
  await client.POST("/api/v1/search");
  // @ts-expect-error query must be a string.
  await client.POST("/api/v1/search", { body: { query: 42 } });
  // @ts-expect-error Use satisfies to check excess fields on request literals.
  const invalidBody = { query: "part", imaginary: true } satisfies components["schemas"]["SearchRequest"];
  void invalidBody;
  // @ts-expect-error A provider path parameter is required.
  await client.POST("/api/v1/providers/{provider}", { body: { query: "part" } });
  // @ts-expect-error Watchlist owner headers are required.
  await client.GET("/api/v1/watchlist/offers");
  // @ts-expect-error offer_id is an integer in the API contract.
  await client.DELETE("/api/v1/watchlist/offers/{offer_id}", { params: { path: { offer_id: "wrong" }, header: { "X-Watch-Key": "owner" } } });
  // @ts-expect-error User quantities are numeric.
  await client.POST("/api/v1/optimize", { body: { items: [{ query: "part", quantity: "2" }] } });
}

const stock: components["schemas"]["ProductModel"]["stock_status"] = "unknown";
// @ts-expect-error Stock status must preserve the API enum.
const invalidStock: components["schemas"]["ProductModel"]["stock_status"] = "probably_available";
type SearchBody = paths["/api/v1/search"]["post"]["requestBody"]["content"]["application/json"];
const minimal: SearchBody = { query: "part" };
void [contracts, stock, invalidStock, minimal];
