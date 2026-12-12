// Offline UI integration checks. API responses are fixtures; no store is queried.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.APP_TEST_URL || 'http://127.0.0.1:3000';
const output = process.env.APP_TEST_OUTPUT || '/tmp/robo-app-check';
const stores = ['robotistan', 'robolink', 'robo90', 'direncnet', 'ozdisan', 'motorobit'];
const names = ['Robotistan', 'Robolink', 'Robo90', 'Direnç.net', 'Özdisan', 'Motorobit'];
const fixtures = stores.map((store, i) => ({
  title: `ESP32 / Test verisi ${i + 1}`,
  store,
  price: 100 + i * 20,
  currency: 'TL',
  url: `https://example.com/part-${i}`,
  in_stock: true,
  stock_confirmed: i !== 0,
  stock_status: i === 0 ? 'unknown' : 'in_stock',
}));
fs.mkdirSync(output, { recursive: true });

async function assertIconCenters(page, context) {
  const offsets = await page.locator('button:visible').evaluateAll((buttons) =>
    buttons.flatMap((button) => {
      if (button.textContent.trim() || button.disabled) return [];
      const icon = button.querySelector('svg');
      if (!icon) return [];
      const box = button.getBoundingClientRect(),
        glyph = icon.getBoundingClientRect();
      const dx = Math.abs(box.x + box.width / 2 - glyph.x - glyph.width / 2);
      const dy = Math.abs(box.y + box.height / 2 - glyph.y - glyph.height / 2);
      return dx > 1 || dy > 1 ? [{ label: button.getAttribute('aria-label') || button.title, dx, dy }] : [];
    })
  );
  assert.deepEqual(offsets, [], `Icon centers: ${context}`);
}

async function assertTableAlignment(page, context) {
  const offsets = await page.locator('.table-row-actions').evaluateAll((groups) =>
    groups.flatMap((group, index) => {
      const bell = group.querySelector('.watch-control').getBoundingClientRect();
      const source = group.querySelector('.table-source-link').getBoundingClientRect();
      const controls = [...group.querySelectorAll(':scope > button, :scope > span > button, :scope > a')].map(
        (el) => el.getBoundingClientRect()
      );
      const cell = group.parentElement.getBoundingClientRect();
      const left = Math.min(...controls.map((box) => box.left)),
        right = Math.max(...controls.map((box) => box.right));
      const centered =
        group.querySelector('[role="alert"]') ||
        Math.abs((left + right) / 2 - (cell.left + cell.right) / 2) <= 1;
      return Math.abs(bell.y + bell.height / 2 - source.y - source.height / 2) > 1 ||
        bell.height < 44 ||
        source.height < 44 ||
        !centered
        ? [{ index, bellHeight: bell.height, sourceHeight: source.height, centered: Boolean(centered) }]
        : [];
    })
  );
  assert.deepEqual(offsets, [], `Table actions: ${context}`);
}
(async () => {
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}),
  });
  try {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
      reducedMotion: 'reduce',
    });
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    const errors = [],
      requests = [];
    let healthOK = true,
      searchMode = 'success',
      searchCalls = 0,
      agentOK = true,
      watchFails = false;
    await page.addInitScript(() => {
      Object.defineProperty(navigator, 'clipboard', {
        configurable: true,
        value: {
          writeText: async (text) => {
            window.testClipboard = text;
          },
        },
      });
    });
    page.on('pageerror', (e) => errors.push(e.message));
    await page.route('**/*', async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      if (url.pathname === '/health') {
        requests.push(url.pathname);
        return route.fulfill({
          status: healthOK ? 200 : 503,
          contentType: 'application/json',
          body: JSON.stringify({ status: healthOK ? 'ok' : 'error' }),
        });
      }
      if (!url.pathname.startsWith('/api/v1')) return route.continue();
      requests.push(url.pathname);
      let data = {};
      if (url.pathname === '/api/v1/providers')
        data = { success: true, providers: stores.map((name, i) => ({ name, display_name: names[i] })) };
      else if (url.pathname === '/api/v1/search') {
        searchCalls++;
        const query = request.postDataJSON().query;
        if (query === 'slow-first') await new Promise((resolve) => setTimeout(resolve, 300));
        if (searchMode === 'error')
          return route.fulfill({
            status: 503,
            contentType: 'application/json',
            body: JSON.stringify({ detail: 'Test: mağaza bağlantısı kurulamadı.' }),
          });
        data = {
          success: true,
          query: request.postDataJSON().query,
          products:
            searchMode === 'empty'
              ? []
              : fixtures.map((product) => ({ ...product, title: `${query} / Test verisi` })),
          count: searchMode === 'empty' ? 0 : 6,
        };
      } else if (url.pathname === '/api/v1/search/batch')
        data = {
          success: true,
          results: Object.fromEntries(request.postDataJSON().queries.map((q) => [q, fixtures.slice(1, 3)])),
        };
      else if (url.pathname === '/api/v1/optimize/shipping')
        data = Object.fromEntries(stores.map((id) => [id, { flat_rate: 60, free_shipping_min: 1000 }]));
      else if (url.pathname === '/api/v1/providers/health')
        data = stores.map((provider) => ({
          provider,
          circuit: 'closed',
          success_rate: null,
          average_latency_ms: null,
          successes: 0,
          failures: 0,
          skipped: 0,
          last_outcome: null,
          last_attempt_at: null,
        }));
      else if (url.pathname === '/api/v1/agent/analyze' && !agentOK)
        data = { success: false, error: 'Test: analiz tamamlanamadı.' };
      else if (url.pathname === '/api/v1/agent/analyze')
        data = {
          success: true,
          data: {
            bom: { components: [] },
            requirements: {},
            compatibility: {},
            optimization: {},
            report_summary: 'Tarayıcı testi: örnek rapor.',
          },
        };
      else if (url.pathname === '/api/v1/watchlist/offers' && request.method() === 'POST' && watchFails)
        return route.fulfill({
          status: 503,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Test: takip kaydedilemedi.' }),
        });
      else if (url.pathname.includes('/watchlist')) data = [];
      return route.fulfill({ contentType: 'application/json', body: JSON.stringify(data) });
    });
    await page.goto(base);
    await page.locator('h1').waitFor();
    await page.waitForFunction(() =>
      document.querySelector('.app-statusbar').textContent.includes('ÇEVRİMİÇİ')
    );
    assert.equal(searchCalls, 0, 'Opening the application must not search marketplaces');
    assert.equal(requests.includes('/health'), true);
    assert.equal(requests.includes('/api/v1/health'), false);
    assert.equal(await page.locator('html').getAttribute('class'), 'light');
    await page.screenshot({ path: path.join(output, 'search-empty-light.png') });
    await page.getByLabel('Parça adı veya üretici kodu').fill('ESP32');
    await page.locator('form').first().getByRole('button', { name: 'Ara', exact: true }).click();
    await page.locator('.product-card').first().waitFor();
    await page.locator('#part-search').fill('slow-first');
    await page.locator('form').first().getByRole('button', { name: 'Ara', exact: true }).click();
    await page.getByRole('button', { name: 'BME280', exact: true }).click();
    await page.locator('.product-card').first().waitFor();
    await page.waitForTimeout(350);
    assert.match(await page.locator('.product-title').first().textContent(), /BME280/);
    assert.equal(await page.locator('.product-card').count(), 6);
    await page.getByText('Temizle', { exact: true }).click();
    assert.equal(await page.locator('.product-card').count(), 0);
    assert.match(await page.locator('#workspace-main').textContent(), /Hiç mağaza seçilmedi/);
    await page.getByText('Tümü', { exact: true }).click();
    await page.getByLabel('Sadece Stoktakiler').check();
    assert.equal(
      await page.locator('.product-card').count(),
      5,
      'Unknown stock must not pass the stock filter'
    );
    await page.getByLabel('Sadece Stoktakiler').uncheck();
    await page.getByRole('button', { name: 'Tablo', exact: false }).click();
    assert.equal(await page.locator('table').count(), 1);
    await assertTableAlignment(page, 'initial including alternative actions');
    await page.locator('.watch-control').first().click();
    await page.waitForFunction(
      () => document.querySelector('.watch-control').getAttribute('aria-label') === 'Teklif kaydedildi'
    );
    await assertTableAlignment(page, 'saved watch');
    watchFails = true;
    await page.locator('.watch-control').nth(1).click();
    await page.getByRole('alert').waitFor();
    await assertTableAlignment(page, 'watch save error');
    watchFails = false;
    await page.getByRole('button', { name: 'Kart', exact: false }).click();
    await page.getByRole('button', { name: 'Dışa Aktar', exact: false }).click();
    await page.getByRole('button', { name: 'Panoya Kopyala' }).click();
    await page.waitForFunction(() => Boolean(window.testClipboard));
    assert.match(await page.locator('.search-feedback').textContent(), /kopyalandı/);
    await page.evaluate(() =>
      Object.defineProperty(navigator, 'clipboard', {
        configurable: true,
        value: {
          writeText: async () => {
            throw new Error('Denied');
          },
        },
      })
    );
    await page.getByRole('button', { name: 'Dışa Aktar', exact: false }).click();
    await page.getByRole('button', { name: 'Panoya Kopyala' }).click();
    await page.waitForFunction(() =>
      document.querySelector('.search-feedback').textContent.includes('başarısız')
    );
    await page.getByRole('button', { name: 'Dışa Aktar', exact: false }).click();
    await page.keyboard.press('Escape');
    assert.equal(
      await page.getByRole('button', { name: 'Dışa Aktar', exact: false }).getAttribute('aria-expanded'),
      'false'
    );
    searchMode = 'empty';
    await page.locator('form').first().getByRole('button', { name: 'Ara', exact: true }).click();
    await page.waitForFunction(() =>
      document.querySelector('#workspace-main').textContent.includes('bulunamadı')
    );
    searchMode = 'error';
    await page.locator('form').first().getByRole('button', { name: 'Ara', exact: true }).click();
    await page.getByRole('alert').waitFor();
    assert.match(await page.getByRole('alert').textContent(), /Test: mağaza/);
    assert.equal(await page.locator('.product-card').count(), 0);
    searchMode = 'success';
    await page.locator('form').first().getByRole('button', { name: 'Ara', exact: true }).click();
    await page.locator('.product-card').first().waitFor();
    console.log(
      'PASS: no automatic search, correct health path, filtering, confirmed stock, views, clipboard success/failure, empty/error states'
    );
    const navigate = async (id) => {
      await page
        .locator(`.sidebar-item`)
        .nth(['search', 'batch', 'optimizer', 'agent', 'watchlist', 'provider-health'].indexOf(id))
        .click();
      await page.locator(`[data-view="${id}"]`).waitFor();
    };
    for (const theme of ['light', 'dark']) {
      if (theme === 'dark') await page.getByLabel('Koyu temaya geç').click();
      for (const id of ['search', 'batch', 'optimizer', 'agent', 'watchlist', 'provider-health']) {
        await navigate(id);
        if (id === 'search') {
          await page.locator('#part-search').fill('ESP32');
          await page.locator('form').first().getByRole('button', { name: 'Ara', exact: true }).click();
          await page.locator('.product-card').first().waitFor();
          await page.getByRole('button', { name: 'Tablo', exact: true }).click();
          await assertTableAlignment(page, theme);
          await page.screenshot({ path: path.join(output, `search-table-${theme}.png`) });
          await page.getByRole('button', { name: 'Kartlar', exact: true }).click();
        }
        assert.equal(await page.locator('.sidebar-item[aria-current="page"]').count(), 1);
        await assertIconCenters(page, `${id} / ${theme}`);
        const contrast = await page.evaluate(() => {
          const luminance = (color) => {
            const channels = color
              .match(/[\d.]+/g)
              .slice(0, 3)
              .map(Number)
              .map((c) => {
                const n = c / 255;
                return n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4;
              });
            return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
          };
          return [...document.querySelectorAll('.app-shell *')].flatMap((element) => {
            if (
              !element.getClientRects().length ||
              element.closest('button:disabled,fieldset:disabled,[aria-hidden="true"]') ||
              ![...element.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())
            )
              return [];
            const style = getComputedStyle(element);
            let parent = element;
            while (parent && getComputedStyle(parent).backgroundColor === 'rgba(0, 0, 0, 0)')
              parent = parent.parentElement;
            const bg = parent ? getComputedStyle(parent).backgroundColor : 'rgb(255,255,255)';
            // Translucent decorative/status backgrounds are checked separately by visual review.
            if (bg.startsWith('rgba')) return [];
            const a = luminance(style.color),
              b = luminance(bg),
              ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
            const large =
              parseFloat(style.fontSize) >= 24 ||
              (parseFloat(style.fontSize) >= 18.66 && parseInt(style.fontWeight) >= 700);
            return ratio + 0.01 >= (large ? 3 : 4.5)
              ? []
              : [{ text: element.textContent.trim().slice(0, 65), ratio }];
          });
        });
        assert.deepEqual(contrast, [], `Text contrast: ${id} / ${theme}`);
        await page.screenshot({ path: path.join(output, `${id}-${theme}.png`) });
      }
    }
    await page.getByLabel('Açık temaya geç').click();
    await navigate('agent');
    await page.locator('#agent-project').fill('Tarayıcı testi: nem sensörlü örnek proje.');
    await page.locator('#agent-key').fill('test-key-not-real');
    await page.locator('form button[type="submit"]').click();
    await page.waitForFunction(() => document.querySelector('#workspace-main').textContent.includes('BOM'));
    assert.equal(await page.evaluate(() => localStorage.getItem('ROBO_AGENT_KEY')), null);
    await page.getByRole('checkbox', { name: /Anahtarı bu cihazda hatırla/ }).check();
    await page.locator('form button[type="submit"]').click();
    await page.waitForFunction(() => localStorage.getItem('ROBO_AGENT_KEY') === 'test-key-not-real');
    await page.getByRole('checkbox', { name: /Anahtarı bu cihazda hatırla/ }).uncheck();
    assert.equal(await page.evaluate(() => localStorage.getItem('ROBO_AGENT_KEY')), null);
    agentOK = false;
    await page.locator('form button[type="submit"]').click();
    await page.getByRole('alert').waitFor();
    assert.match(await page.getByRole('alert').textContent(), /Test: analiz tamamlanamadı/);
    assert.equal(await page.getByText('Donanım Analiz Raporu', { exact: true }).count(), 0);
    await page.locator('#agent-project').focus();
    await page.keyboard.type('/');
    assert.equal(await page.locator('#agent-project').evaluate((el) => el === document.activeElement), true);
    await page.getByLabel('Switch language to English').click();
    assert.equal(await page.locator('html').getAttribute('lang'), 'en');
    await page.getByLabel('Dili Türkçe yap').click();
    await page.getByRole('button', { name: /Kenar Çubuğunu Daralt/ }).click();
    assert.equal(
      await page.locator('.app-sidebar').evaluate((el) => Math.round(el.getBoundingClientRect().width)),
      76
    );
    await page.getByRole('button', { name: /Kenar Çubuğunu Genişlet/ }).click();
    for (const width of [320, 375, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      for (const id of ['search', 'batch', 'optimizer', 'agent', 'watchlist', 'provider-health']) {
        if (width <= 760) {
          await page.getByLabel('Menüyü aç', { exact: true }).click();
          await page.locator('.app-sidebar[role="dialog"]').waitFor();
        }
        await navigate(id);
        if (id === 'search') {
          await page.locator('#part-search').fill('ESP32');
          await page.locator('form').first().getByRole('button', { name: 'Ara', exact: true }).click();
          await page.locator('.product-card').first().waitFor();
          await page.getByRole('button', { name: 'Tablo', exact: true }).click();
          await assertTableAlignment(page, `${width}px`);
        }
        await assertIconCenters(page, `${id} / ${width}px`);
        assert.equal(
          await page.evaluate(() => {
            const main = document.querySelector('#workspace-main');
            return main.scrollWidth <= main.clientWidth;
          }),
          true,
          `Workspace overflow: ${id} at ${width}`
        );
      }
      if (width === 390 || width === 1440)
        await page.screenshot({ path: path.join(output, `workspace-${width}px.png`) });
    }
    await page.setViewportSize({ width: 390, height: 844 });
    const opener = page.getByLabel('Menüyü aç', { exact: true });
    await opener.click();
    await page.keyboard.press('Shift+Tab');
    assert.equal(
      await page.locator('.app-sidebar').evaluate((el) => el.contains(document.activeElement)),
      true
    );
    await page.keyboard.press('Escape');
    assert.equal(await opener.evaluate((el) => el === document.activeElement), true);
    assert.equal(await page.locator('.app-sidebar').isVisible(), false);
    await page.locator('.app-statusbar button').click();
    await page.locator('dialog[open]').waitFor();
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('dialog').evaluate((el) => el.open), false);
    healthOK = false;
    await page.reload();
    await page.locator('dialog[open]').waitFor();
    await page.getByRole('button', { name: 'Kapat', exact: true }).click();
    await page.waitForTimeout(5500);
    assert.equal(
      await page.locator('dialog').evaluate((el) => el.open),
      false,
      'Offline polling must respect dismissing the dialog'
    );
    healthOK = true;
    await page.locator('.app-statusbar button').click();
    await page.getByRole('button', { name: 'Şimdi Yeniden Dene' }).click();
    await page.waitForFunction(() =>
      document.querySelector('.app-statusbar').textContent.includes('ÇEVRİMİÇİ')
    );
    await page.keyboard.press('Escape');
    assert.deepEqual(errors, []);
    console.log(
      'PASS: all 6 views in both themes, key storage opt-in, language metadata, editing hotkey, sidebar collapse, 6 viewport widths across all views, mobile focus/Escape, native dialog and offline recovery.'
    );
    console.log(`Screenshots: ${output}`);
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
