import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { createRoboMarketClient } from "../dist/index.js";

const client = createRoboMarketClient({ baseUrl: process.env.SDK_TEST_API_URL });
assert.equal((await client.GET("/health")).data.status, "ok");
const providers = await client.GET("/api/v1/providers/");
assert.ok(providers.data.providers.some(provider => provider.name === "sdkfixture"));
const search = await client.POST("/api/v1/providers/{provider}", {
  params: { path: { provider: "sdkfixture" } }, body: { query: "LM358N", limit: 1 },
});
assert.equal(search.data.products[0].mpn, "LM358N");
assert.equal(search.data.products[0].price, 12.5);
const cart = await client.POST("/api/v1/optimize", { body: { items: [{ query: "LM358N", quantity: 2 }] } });
assert.equal(cart.data.total_cost, 35);
assert.equal(cart.data.details.optimization_status, "optimal");
assert.equal((await client.GET("/api/v1/optimize/shipping")).data.sdkfixture.flat_rate, 10);

const owner = { params: { header: { "X-Watch-Key": randomUUID() } } };
const saved = await client.POST("/api/v1/watchlist/offers", {
  ...owner, body: { store: "sdkfixture", title: "Offline fixture", url: "https://sdk.example/part", query: "LM358N" },
});
assert.equal(saved.response.status, 201);
const id = saved.data.id;
assert.ok((await client.GET("/api/v1/watchlist/offers", owner)).data.some(offer => offer.id === id));
const parameters = { params: { ...owner.params, path: { offer_id: id } } };
assert.equal((await client.PATCH("/api/v1/watchlist/offers/{offer_id}", { ...parameters, body: { target_price: 10 } })).response.status, 204);
assert.equal((await client.DELETE("/api/v1/watchlist/offers/{offer_id}", parameters)).response.status, 204);
assert.equal((await client.PATCH("/api/v1/watchlist/offers/{offer_id}", { ...parameters, body: { target_price: null } })).response.status, 404);
assert.equal((await client.POST("/api/v1/search", { body: { query: "" } })).error.error, "VALIDATION_ERROR");
assert.equal((await client.GET("/api/v1/watchlist/offers")).error.error, "VALIDATION_ERROR");
const stream = await client.POST("/api/v1/agent/bom/stream", { body: { prompt: "Fixture project", provider: "mock" }, parseAs: "stream" });
assert.ok(stream.response.headers.get("content-type").startsWith("text/event-stream"));
assert.match(await new Response(stream.data).text(), /Çevrimdışı örnek/);
console.log("PASS: built TypeScript SDK + real FastAPI; plugin search, 35 TRY cart, owner-scoped watchlist, 204/404/422 and SSE");
