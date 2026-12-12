// Capture the real React UI against deterministic, explicitly labelled demo data.
// No marketplace, AI provider, credential or remote image is used.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.APP_TEST_URL || 'http://127.0.0.1:3000';
const root = path.resolve(__dirname, '../../..');
const output = process.env.DEMO_OUTPUT || '/tmp/robo-app-demos';
const publish = process.argv.includes('--publish');
const stores = ['robotistan', 'robolink', 'robo90', 'direncnet', 'ozdisan', 'motorobit'];
const names = ['Robotistan', 'Robolink', 'Robo90', 'Direnç.net', 'Özdisan', 'Motorobit'];
const products = stores.map((store, index) => ({
  title: 'ESP32-S3 DevKitC / örnek ürün',
  price: [340, 350, 365, 375, 389, 399][index],
  currency: 'TL',
  formatted_price: `${[340, 350, 365, 375, 389, 399][index]},00 TL`,
  url: `https://example.com/demo/${store}/esp32`,
  store,
  in_stock: index !== 4,
  stock_status: index === 4 ? 'unknown' : 'in_stock',
  stock_confirmed: index !== 4,
}));
const parts = [
  {
    category: 'Kontrolcü',
    name: 'ESP32-S3 DevKitC',
    specifications: 'Wi-Fi geliştirme kartı / örnek',
    quantity: 1,
  },
  {
    category: 'Sensör',
    name: 'BME280 sensör modülü',
    specifications: 'I²C arayüzü / varyantı doğrulanmalı',
    quantity: 1,
  },
  {
    category: 'Prototipleme',
    name: 'Breadboard',
    specifications: 'Lehimsiz prototipleme / örnek',
    quantity: 1,
  },
  {
    category: 'Bağlantı',
    name: 'Jumper kablo seti',
    specifications: 'Bağlantı tipleri kontrol edilmeli',
    quantity: 1,
  },
  { category: 'Güç', name: 'USB kablo', specifications: 'Kartın konnektörüne göre seçilmeli', quantity: 1 },
];
const analysis = {
  success: true,
  message: 'Ekran kaydı için örnek yanıt; gerçek AI analizi yapılmadı.',
  data: {
    provider: 'mock / örnek veri',
    byok_active: false,
    requirements: {
      project_type: 'IoT / örnek ortam izleme projesi',
      description: 'Örnek proje: sıcaklık ve nem ölçümlerini Wi-Fi üzerinden yerel olarak izleyen prototip.',
      power_source: 'USB / örnek',
      wireless_protocol: 'Wi-Fi / örnek',
      key_features: ['Sıcaklık ve nem kaydı', 'Yerel izleme', 'Veri sayfası kontrolü'],
    },
    bom: {
      project_name: 'Wi-Fi ortam izleme / ÖRNEK',
      notes: 'Öneri listesi; mühendislik doğrulaması değildir.',
      components: parts,
    },
    compatibility: {
      is_compatible: false,
      issues: [
        {
          severity: 'ÖRNEK UYARI',
          affected_components: ['ESP32-S3', 'BME280 modülü'],
          description:
            'Bu kayıt donanım doğrulaması yapmaz. Modül varyantı, besleme ve pin bağlantıları kontrol edilmelidir.',
          suggested_fix:
            'Gerçek parçaların veri sayfalarını karşılaştırın; devreyi kurmadan önce besleme ve haberleşme seviyelerini doğrulayın.',
        },
      ],
    },
    optimization: {
      strategy: 'Örnek plan: ürünler 600 TL + kargo 100 TL',
      grand_total: 700,
      store_groups: [
        {
          store: 'Robotistan / örnek',
          total: 450,
          items: [
            { product_name: 'ESP32-S3 DevKitC', quantity: 1, total_price: 340 },
            { product_name: 'USB kablo', quantity: 1, total_price: 50 },
          ],
        },
        {
          store: 'Robolink / örnek',
          total: 250,
          items: [
            { product_name: 'BME280 sensör modülü', quantity: 1, total_price: 120 },
            { product_name: 'Breadboard', quantity: 1, total_price: 55 },
            { product_name: 'Jumper kablo seti', quantity: 1, total_price: 35 },
          ],
        },
      ],
    },
    report_summary:
      'Örnek rapor. Canlı mağaza sorgusu ve gerçek AI analizi yapılmadı. Parça, fiyat, stok ve kargo bilgileri satın alma önerisi değildir.',
  },
};
const mapping = {
  'web_demo_example.png': 'desktop_app.png',
  'agent_malzeme_listesi.png': 'agent_bom.png',
  'agent_example_cart.png': 'agent_cart.png',
};
fs.mkdirSync(output, { recursive: true });
(async () => {
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}),
  });
  try {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
      deviceScaleFactor: 1,
      reducedMotion: 'reduce',
      locale: 'tr-TR',
    });
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    const errors = [],
      unexpected = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await page.route('**/*', async (route) => {
      const request = route.request(),
        url = new URL(request.url());
      if (url.origin !== new URL(base).origin) {
        unexpected.push(request.url());
        return route.abort();
      }
      const json = (data) => route.fulfill({ contentType: 'application/json', body: JSON.stringify(data) });
      if (url.pathname === '/health') return json({ status: 'ok' });
      if (url.pathname === '/api/v1/providers')
        return json({
          success: true,
          providers: stores.map((name, i) => ({ name, display_name: names[i] })),
        });
      if (url.pathname === '/api/v1/search')
        return json({ success: true, query: request.postDataJSON().query, products, count: products.length });
      if (url.pathname === '/api/v1/agent/analyze') {
        assert.equal(request.postDataJSON().provider, 'mock');
        assert.ok(!request.postDataJSON().api_key);
        return json(analysis);
      }
      if (url.pathname.startsWith('/api/')) {
        unexpected.push(url.pathname);
        return route.abort();
      }
      return route.continue();
    });
    await page.goto(base);
    await page.waitForFunction(() =>
      document.querySelector('.app-statusbar')?.textContent.includes('ÇEVRİMİÇİ')
    );
    await page.evaluate(() => {
      const note = document.createElement('p');
      note.id = 'demo-disclosure';
      note.textContent =
        'DEMO · Örnek ürün, fiyat ve AI çıktıları. Canlı mağaza sorgusu veya AI çağrısı yapılmadı.';
      Object.assign(note.style, {
        height: '34px',
        margin: '0',
        padding: '8px 18px',
        background: '#a24225',
        color: '#fffaf5',
        font: '12px/18px Arial, sans-serif',
        overflow: 'hidden',
      });
      document.getElementById('root').prepend(note);
      document.querySelector('.app-shell').style.height = 'calc(100dvh - 34px)';
    });
    const capture = async (file) => {
      assert.equal(await page.locator('#demo-disclosure').isVisible(), true);
      assert.equal(await page.locator('dialog[open]').count(), 0);
      assert.equal(await page.evaluate(() => Boolean(localStorage.getItem('ROBO_AGENT_KEY'))), false);
      await page.screenshot({ path: path.join(output, file), animations: 'disabled' });
      if (publish) {
        fs.copyFileSync(path.join(output, file), path.join(root, '.github/screenshots', file));
        if (mapping[file])
          fs.copyFileSync(path.join(output, file), path.join(root, 'website/assets', mapping[file]));
      }
    };
    await page.locator('#part-search').fill('ESP32-S3 DevKitC');
    await page.locator('form').first().getByRole('button', { name: 'Ara', exact: true }).click();
    await page.locator('.product-card').first().waitFor();
    await page.getByRole('button', { name: 'Tablo', exact: true }).click();
    assert.equal(await page.locator('tbody tr').count(), 6);
    await page.locator('.search-workbench').evaluate((element) => element.scrollIntoView({ block: 'start' }));
    await capture('web_demo_example.png');
    await page.getByLabel('Koyu temaya geç').click();
    await capture('app_dark.png');
    await page.getByLabel('Açık temaya geç').click();
    await page.getByRole('button', { name: 'Donanım Ajanı', exact: true }).click();
    await page.getByRole('button', { name: /Test Modu/ }).click();
    await page
      .locator('#agent-project')
      .fill(
        'Örnek proje: sıcaklık ve nem ölçümlerini Wi-Fi üzerinden izleyen bir prototip hazırlamak istiyorum.'
      );
    await page.locator('form button[type="submit"]').click();
    const report = page.getByRole('heading', { name: 'Donanım Analiz Raporu', exact: true });
    await report.waitFor();
    const tabs = [
      ['Malzeme Listesi (BOM)', 'agent_malzeme_listesi.png'],
      ['Proje Kapsamı & İhtiyaçlar', 'agent_proje_ihtiyaclari.png'],
      ['Donanım Uyumluluğu', 'agent_donanim_uyumlulugu.png'],
      ['Sepet Dağılımı', 'agent_example_cart.png'],
    ];
    for (const [label, file] of tabs) {
      await page.getByRole('button', { name: label, exact: false }).click();
      await report.evaluate((element) => element.closest('.bg-white').scrollIntoView({ block: 'start' }));
      await capture(file);
    }
    // Check populated report layouts as well as the empty mobile workspace.
    for (const width of [320, 390]) {
      await page.setViewportSize({ width, height: 844 });
      await page.locator('.app-sidebar').waitFor({ state: 'hidden' });
      for (const [label] of tabs) {
        await page.getByRole('button', { name: label, exact: false }).click();
        assert.equal(
          await page
            .locator('#workspace-main')
            .evaluate((element) => element.scrollWidth <= element.clientWidth),
          true,
          `Report overflow: ${label} / ${width}px`
        );
      }
    }
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.locator('.app-sidebar').waitFor({ state: 'visible' });
    // The mobile view uses the actual responsive navigation and a useful initial state.
    await page.getByRole('button', { name: 'Parça Arama', exact: true }).click();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.locator('.app-sidebar').waitFor({ state: 'hidden' });
    await page.evaluate(() => {
      const note = document.getElementById('demo-disclosure');
      note.textContent = 'DEMO · Örnek veri; canlı sorgu yapılmadı.';
    });
    await capture('app_mobile.png');
    assert.deepEqual(errors, []);
    assert.deepEqual(unexpected, []);
    const manifest = {
      viewport: { desktop: [1440, 1000], mobile: [390, 844] },
      data: 'labelled offline fixtures',
      files: fs
        .readdirSync(output)
        .filter((name) => name.endsWith('.png'))
        .sort(),
    };
    fs.writeFileSync(path.join(output, 'capture.json'), JSON.stringify(manifest, null, 2) + '\n');
    console.log(
      `PASS: ${
        manifest.files.length
      } real UI captures, visible demo labels, no credentials, no remote requests. ${
        publish ? 'Docs and website images updated.' : 'Preview only.'
      }`
    );
    console.log(output);
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
