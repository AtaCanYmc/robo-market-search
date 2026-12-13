import assert from "node:assert/strict";
import { test } from "node:test";
import { createRoboMarketClient } from "../dist/index.js";

test("plugin identifiers and deployment prefixes are encoded in actual Requests", async () => {
  const client = createRoboMarketClient({
    baseUrl: "https://local.example/proxy/",
    fetch: async request => {
      assert.equal(request.url, "https://local.example/proxy/api/v1/providers/community%2Fstore");
      assert.equal(request.method, "POST");
      assert.equal(request.headers.get("content-type"), "application/json");
      assert.deepEqual(await request.json(), { query: "LM358N", limit: 2 });
      return Response.json({ success: true, provider: "community/store", count: 0, products: [] });
    },
  });
  const { data, error } = await client.POST("/api/v1/providers/{provider}", {
    params: { path: { provider: "community/store" } }, body: { query: "LM358N", limit: 2 },
  });
  assert.equal(data.provider, "community/store");
  assert.equal(error, undefined);
});

test("BYOK and watch owner headers stay scoped to each request", async () => {
  const seen = [];
  const client = createRoboMarketClient({
    baseUrl: "https://local.example", headers: { "X-Client": "sdk-test" },
    fetch: async request => {
      seen.push(request);
      return Response.json({ success: true });
    },
  });
  await Promise.all(["first", "second"].map(key => client.POST("/api/v1/agent/analyze", {
    body: { prompt: "Fixture", provider: "mock" }, params: { header: { "X-API-Key": key } },
  })));
  await client.GET("/health");
  assert.deepEqual(seen.map(request => request.headers.get("X-API-Key")), ["first", "second", null]);
  assert.ok(seen.every(request => request.headers.get("X-Client") === "sdk-test"));
  await client.GET("/api/v1/watchlist/offers", { params: { header: { "X-Watch-Key": "private-owner" } } });
  await client.GET("/health");
  assert.equal(seen[3].headers.get("X-Watch-Key"), "private-owner");
  assert.equal(seen[4].headers.get("X-Watch-Key"), null);
});

test("API 422, 404 and 500 envelopes are returned with status without being thrown", async () => {
  for (const status of [422, 404, 500]) {
    const client = createRoboMarketClient({
      baseUrl: "https://local.example",
      fetch: async () => Response.json({ success: false, error: "FIXTURE_ERROR", message: "Fixture failure" }, { status }),
    });
    const { data, error, response } = await client.POST("/api/v1/search", { body: { query: "part" } });
    assert.equal(data, undefined);
    assert.equal(error.error, "FIXTURE_ERROR");
    assert.equal(response.status, status);
  }
});

test("204 endpoints are not parsed as JSON and preserve owner/path parameters", async () => {
  const client = createRoboMarketClient({
    baseUrl: "https://local.example",
    fetch: async request => {
      assert.equal(request.url, "https://local.example/api/v1/watchlist/offers/42");
      assert.equal(request.headers.get("X-Watch-Key"), "owner");
      assert.deepEqual(await request.json(), { target_price: null });
      return new Response(null, { status: 204 });
    },
  });
  const result = await client.PATCH("/api/v1/watchlist/offers/{offer_id}", {
    params: { path: { offer_id: 42 }, header: { "X-Watch-Key": "owner" } }, body: { target_price: null },
  });
  assert.equal(result.response.status, 204);
  assert.equal(result.data, undefined);
});

test("AbortSignal and network failures propagate without wrapping request credentials", async () => {
  const controller = new AbortController();
  controller.abort();
  const client = createRoboMarketClient({
    baseUrl: "https://local.example",
    fetch: async request => { request.signal.throwIfAborted(); throw new TypeError("offline"); },
  });
  await assert.rejects(client.GET("/health", { signal: controller.signal }), { name: "AbortError" });
  await assert.rejects(client.GET("/health"), { name: "TypeError", message: "offline" });
});

test("SSE stays a raw stream and preserves split UTF-8 and event boundaries", async () => {
  const bytes = new TextEncoder().encode('event: progress\ndata: {"message":"Örnek"}\n\nevent: complete\ndata: {}\n\n');
  const client = createRoboMarketClient({
    baseUrl: "https://local.example",
    fetch: async () => new Response(new ReadableStream({ start(controller) {
      for (const byte of bytes) controller.enqueue(Uint8Array.of(byte));
      controller.close();
    } }), { headers: { "Content-Type": "text/event-stream" } }),
  });
  const { data } = await client.POST("/api/v1/agent/bom/stream", {
    body: { prompt: "Fixture", provider: "mock" }, parseAs: "stream",
  });
  assert.ok(data instanceof ReadableStream);
  assert.equal(await new Response(data).text(), new TextDecoder().decode(bytes));
});
