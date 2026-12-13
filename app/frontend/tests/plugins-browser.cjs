// Offline UI regression: enabled plugin metadata, search, cart and recovery.
const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.APP_TEST_URL || 'http://127.0.0.1:3000';
const plugin = { name: 'examplecomponents', display_name: 'Example Components', base_url: 'https://plugin.example', status: 'active' };
const noShipping = { name: 'catalogonly', display_name: 'Catalog Only', base_url: 'https://catalog.example', status: 'active' };
const rule = { flat_rate: 15, free_shipping_min: 150 };
const product = { title: 'LM358N plugin fixture', price: 12.5, currency: 'TL', store: plugin.name, url: 'https://plugin.example/catalog/lm358', image_url: '/part.png', in_stock: true, stock_confirmed: true, stock_status: 'in_stock' };
const health = name => ({ provider: name, circuit: 'closed', successes: 1, failures: 0, skipped: 0, success_rate: 1, average_latency_ms: 10, last_outcome: 'success', last_attempt_at: null });

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.setDefaultTimeout(10000);
    let catalogFails = true, shippingFails = false, enabled = true, optimized;
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.addInitScript(() => {
      localStorage.setItem('ROBO_LANG', 'en');
      localStorage.setItem('ROBO_CART_SHIPPING_OVERRIDES', JSON.stringify({ examplecomponents: { flat_rate: 3, free_shipping_min: 30 }, removed: { flat_rate: 1, free_shipping_min: 1 } }));
    });
    await page.route('**/*', async route => {
      const request = route.request(), url = new URL(request.url());
      if (url.hostname === 'plugin.example') return route.fulfill({ status: 200, contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>' });
      if (url.pathname === '/health') return route.fulfill({ json: { status: 'ok', version: 'test' } });
      if (!url.pathname.startsWith('/api/v1')) return route.continue();
      if (url.pathname === '/api/v1/providers' && catalogFails) return route.fulfill({ status: 503, json: { detail: 'offline fixture' } });
      if (url.pathname === '/api/v1/optimize/shipping' && shippingFails) return route.fulfill({ status: 503, json: { detail: 'shipping fixture unavailable' } });
      let data = [];
      if (url.pathname === '/api/v1/providers') data = { success: true, count: enabled ? 2 : 1, providers: enabled ? [plugin, noShipping] : [noShipping] };
      if (url.pathname === '/api/v1/providers/health') data = [health(plugin.name), health(noShipping.name)];
      if (url.pathname === '/api/v1/search') data = { success: true, count: 1, products: [product], query: 'LM358' };
      if (url.pathname === '/api/v1/optimize/shipping') data = enabled ? { [plugin.name]: rule } : {};
      if (url.pathname === '/api/v1/optimize') {
        optimized = request.postDataJSON();
        data = { success: false, message: 'Offline fixture: no plan', total_cost: null, recommended: null, details: { queries: [], store_summaries: [], cheapest_store: null, best_split: null, unassigned_line_indices: [0] } };
      }
      return route.fulfill({ json: data });
    });
    await page.goto(base);
    const nav = async id => {
      await page.locator('.sidebar-item').nth(['search', 'batch', 'optimizer', 'agent', 'watchlist', 'provider-health'].indexOf(id)).click();
    };
    await page.getByRole('button', { name: 'Retry', exact: true }).waitFor();
    await page.locator('input').filter({ visible: true }).first().fill('LM358');
    await page.locator('form').first().evaluate(form => form.requestSubmit());
    await page.locator('.product-card').waitFor();
    assert.equal(await page.locator('.product-card').count(), 1, 'Catalog failure must not hide plugin search results');
    catalogFails = false;
    await page.getByRole('button', { name: 'Retry', exact: true }).click();
    await page.getByRole('button', { name: /^Example Components/ }).first().waitFor();
    assert.equal(await page.locator('.product-vendor').first().textContent().then(text => text.includes('Example Components')), true);
    assert.equal(await page.locator('.product-image img').getAttribute('src'), 'https://plugin.example/part.png');
    await page.getByRole('button', { name: /^Example Components/ }).first().click();
    assert.equal(await page.locator('.product-card').count(), 0, 'Explicitly excluded plugin remains filtered out');
    await Promise.all([
      page.waitForResponse(response => response.url().endsWith('/api/v1/providers')),
      page.evaluate(() => window.dispatchEvent(new Event('focus'))),
    ]);
    assert.equal(await page.locator('.product-card').count(), 0, 'Catalog refresh preserves explicit store selection');
    await page.getByRole('button', { name: /^Example Components/ }).first().click();
    await page.locator('.product-card').waitFor();
    shippingFails = true;
    await nav('optimizer');
    await page.getByRole('button', { name: 'Retry shipping rules' }).waitFor();
    assert.equal(await page.getByRole('button', { name: /optimi[sz]/i }).last().isDisabled(), true);
    shippingFails = false;
    await page.getByRole('button', { name: 'Retry shipping rules' }).click();
    // Shipping controls come from /optimize/shipping, not a fixed store list.
    await page.getByRole('button', { name: /edit/i }).first().click();
    const shipping = page.getByRole('group', { name: plugin.display_name, exact: true });
    await shipping.waitFor();
    const fee = shipping.getByRole('spinbutton', { name: /shipping fee/i });
    assert.equal(await fee.inputValue(), '3', 'Saved plugin override survives loading');
    await fee.fill('7');
    assert.equal(JSON.parse(await page.evaluate(() => localStorage.getItem('ROBO_CART_SHIPPING_OVERRIDES'))).examplecomponents.flat_rate, 7);
    assert.equal(await page.locator('legend', { hasText: noShipping.display_name }).count(), 0, 'Missing shipping metadata must not become free shipping');
    await Promise.all([
      page.waitForResponse(response => response.url().endsWith('/api/v1/optimize')),
      page.getByRole('button', { name: /optimi[sz]/i }).last().click(),
    ]);
    assert.deepEqual(optimized.shipping_overrides, { examplecomponents: { flat_rate: 7, free_shipping_min: 30 } });
    await nav('provider-health');
    await page.getByRole('heading', { name: plugin.display_name, exact: true }).waitFor();
    catalogFails = true;
    await page.getByRole('button', { name: 'Refresh store list' }).click();
    await page.getByText('The store list could not be refreshed.', { exact: true }).waitFor();
    catalogFails = false;
    enabled = false;
    await page.getByRole('button', { name: 'Refresh store list' }).click();
    await page.waitForFunction(() => !document.body.textContent.includes('The store list could not be refreshed.'));
    await nav('search');
    assert.equal(await page.getByRole('button', { name: /^Example Components/ }).count(), 0, 'Removed plugins disappear after catalog refresh');
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: process.env.APP_PLUGIN_SCREENSHOT || '/tmp/robo-app-plugins-mobile.png', fullPage: true });
    assert.deepEqual(errors, []);
    console.log('PASS: plugin search/filter/image, shipping persistence, removed overrides, health labels and catalog recovery');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
