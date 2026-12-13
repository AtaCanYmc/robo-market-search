import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createApiServices } from '../src/services/api.ts';

function mockFetch(handler) {
  const calls = [];
  const fn = async (input, init) => {
    const req = input instanceof Request ? input : new Request(input, init);
    const bodyText = req.method === 'GET' || req.method === 'HEAD' ? '' : await req.clone().text();
    calls.push({ method: req.method, url: req.url, headers: Object.fromEntries(req.headers.entries()), bodyText });
    return handler(req, bodyText);
  };
  return { fn, calls };
}

test('SDK-backed api routes health, search, providers, and provider search to canonical OpenAPI paths', async () => {
  const { fn, calls } = mockFetch((req) => {
    const path = new URL(req.url).pathname;
    if (path === '/health') return Response.json({ status: 'ok', version: '1.15.0' });
    if (path === '/api/v1/providers/') return Response.json({ providers: [] });
    if (path === '/api/v1/search') return Response.json({ success: true, query: 'ESP32', count: 1, products: [] });
    if (path === '/api/v1/providers/robolink') return Response.json({ success: true, query: 'LM358N', count: 0, products: [] });
    return new Response(null, { status: 404 });
  });

  const { api } = createApiServices({ baseUrl: 'https://api.example', fetch: fn });
  assert.deepEqual(await api.checkHealth(), { status: 'ok', version: '1.15.0' });
  assert.deepEqual(await api.getProviders(), { providers: [] });
  assert.equal((await api.search('ESP32', 3, true, false)).query, 'ESP32');
  assert.equal((await api.searchProvider('robolink', 'LM358N', 2)).query, 'LM358N');

  assert.deepEqual(
    calls.map((c) => `${c.method} ${new URL(c.url).pathname}`),
    ['GET /health', 'GET /api/v1/providers/', 'POST /api/v1/search', 'POST /api/v1/providers/robolink'],
  );
});

test('SDK-backed api unwraps message and detail error envelopes into thrown Errors', async () => {
  const { fn } = mockFetch((req) => {
    const path = new URL(req.url).pathname;
    if (path === '/api/v1/search') {
      return Response.json({ message: 'Invalid query parameter' }, { status: 422 });
    }
    return Response.json({ detail: 'Backend unavailable' }, { status: 503 });
  });

  const { api } = createApiServices({ baseUrl: 'https://api.example', fetch: fn });
  await assert.rejects(() => api.search(''), /Invalid query parameter/);
  await assert.rejects(() => api.getProviders(), /Backend unavailable/);
});

test('SDK-backed watchApi skips network when no watch key exists, sends X-Watch-Key on save, and handles 204 on remove', async () => {
  let storedKey;
  const { fn, calls } = mockFetch((req) => {
    if (req.method === 'POST') return Response.json({ id: 7 }, { status: 201 });
    if (req.method === 'DELETE') return new Response(null, { status: 204 });
    return Response.json([]);
  });

  const { watchApi } = createApiServices({
    baseUrl: 'https://api.example',
    fetch: fn,
    getWatchKey: (create) => {
      if (!storedKey && create) storedKey = '11111111-2222-4333-8444-555555555555';
      return storedKey;
    },
  });

  assert.deepEqual(await watchApi.offers(), []);
  assert.deepEqual(await watchApi.notifications(), []);
  assert.equal(calls.length, 0);

  const saved = await watchApi.save({ store: 'Robolink', url: 'https://robolink.example/p1', title: 'ESP32' }, 'ESP32');
  assert.deepEqual(saved, { id: 7 });
  assert.equal(calls[0].headers['x-watch-key'], '11111111-2222-4333-8444-555555555555');
  assert.equal(JSON.parse(calls[0].bodyText).store, 'robolink');

  assert.equal(await watchApi.remove(7), undefined);
  assert.equal(calls[1].method, 'DELETE');
  assert.equal(new URL(calls[1].url).pathname, '/api/v1/watchlist/offers/7');
});
