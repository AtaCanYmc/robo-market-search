// Device and release responses are fixtures. No installer is downloaded.
const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const base = process.env.SITE_URL || "http://127.0.0.1:8765";
const api = "https://api.github.com/repos/AtaCanYmc/robo-market-search/releases/latest";
const root = "https://github.com/AtaCanYmc/robo-market-search";
const names = ["RoboMarketSearch_1.15.0_aarch64.dmg", "RoboMarketSearch_1.15.0_x64.dmg", "RoboMarketSearch_1.15.0_x64-setup.exe", "robo-market-search_1.15.0_amd64.AppImage", "robo-market-search_1.15.0_amd64.deb"];
const release = { tag_name: "v1.15.0", assets: names.map(name => ({ name, browser_download_url: `${root}/releases/download/v1.15.0/${name}` })) };

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
  try {
    async function scenario(config, check) {
      const context = await browser.newContext({ viewport: { width: config.width || 1440, height: 1000 }, reducedMotion: "reduce" });
      await context.addInitScript(config => {
        for (const key of ["platform", "userAgent", "maxTouchPoints"]) Object.defineProperty(navigator, key, { configurable: true, value: config[key] ?? (key === "maxTouchPoints" ? 0 : "") });
        Object.defineProperty(navigator, "userAgentData", { configurable: true, value: {
          platform: config.hintPlatform || config.platform,
          getHighEntropyValues: async () => { if (!config.architecture) throw new Error("Unavailable"); return { architecture: config.architecture, bitness: "64" }; },
        } });
      }, config);
      const page = await context.newPage();
      const errors = [];
      page.on("pageerror", error => errors.push(error.message));
      let mode = config.mode || "ready";
      await page.route(api, route => mode === "error" ? route.fulfill({ status: 503, json: {} }) : route.fulfill({ json: mode === "sdk" ? { tag_name: "sdk-ts-v0.2.0", assets: [] } : mode === "cli" ? { tag_name: "v1.15.0", assets: [{ name: "robo-search-windows-x64.exe", browser_download_url: `${root}/releases/download/v1.15.0/robo-search-windows-x64.exe` }] } : release }));
      await page.route("**/robo-market-search/releases?*", route => route.fulfill({ json: [{ tag_name: "sdk-ts-v0.2.0", assets: [] }, release] }));
      await page.goto(base);
      await page.waitForFunction(() => /v1\.15\.0|alınamadı/.test(document.getElementById("download-status").textContent));
      await check(page, value => { mode = value; });
      assert.deepEqual(errors, []);
      await context.close();
    }

    await scenario({ platform: "Win32", hintPlatform: "Windows", userAgent: "Windows NT 10.0; Win64; x64", architecture: "x86" }, async page => {
      assert.match(await page.locator("#desktop-download").textContent(), /Windows için indir/);
      assert.equal(await page.locator("#desktop-download").getAttribute("href"), release.assets[2].browser_download_url);
      assert.equal(await page.locator("#hero-desktop-download").getAttribute("href"), release.assets[2].browser_download_url);
      await page.locator("#desktop-download").evaluate(link => link.addEventListener("click", event => { event.preventDefault(); window.activatedDownload = link.href; }, { once: true }));
      await page.locator("#desktop-download").focus();
      await page.keyboard.press("Enter");
      assert.equal(await page.evaluate(() => window.activatedDownload), release.assets[2].browser_download_url);
      await page.getByLabel("İşletim sistemi", { exact: true }).selectOption("macos");
      assert.match(await page.locator("#desktop-download").textContent(), /macOS paketini seç/);
      assert.equal(await page.locator("#download-options a").count(), 2);
      assert.equal(await page.locator("#download-options a[href$='.exe']").count(), 0);
    });

    await scenario({ platform: "MacIntel", hintPlatform: "macOS", userAgent: "Intel Mac OS X", architecture: "arm" }, async page => {
      await page.waitForFunction(() => document.getElementById("desktop-download").href.endsWith("aarch64.dmg"));
      assert.match(await page.locator("#download-status").textContent(), /Apple Silicon/);
    });
    await scenario({ platform: "Win32", hintPlatform: "Windows", userAgent: "Win64 x64", mode: "sdk" }, async page => {
      assert.equal(await page.locator("#desktop-download").getAttribute("href"), release.assets[2].browser_download_url);
      assert.match(await page.locator("#download-status").textContent(), /v1.15.0/);
      await page.locator("#downloads").screenshot({ path: "/tmp/robo-downloads-desktop.png" });
    });
    await scenario({ platform: "MacIntel", hintPlatform: "macOS", userAgent: "Intel Mac OS X" }, async page => {
      assert.equal(await page.locator("#desktop-download").getAttribute("href"), "#download-options");
      await page.locator("#desktop-download").click();
      assert.equal(await page.locator("#download-options a").count(), 2);
      assert.match(await page.locator("#download-status").textContent(), /Tarayıcı mimariyi her zaman bildiremez/);
    });
    await scenario({ platform: "Linux x86_64", hintPlatform: "Linux", userAgent: "X11; Linux x86_64", mode: "error" }, async (page, setMode) => {
      assert.match(await page.locator("#download-status").textContent(), /alınamadı/);
      assert.equal(await page.locator("#desktop-download").getAttribute("href"), `${root}/releases`);
      setMode("ready");
      await page.getByRole("button", { name: "Tekrar dene", exact: true }).click();
      await page.waitForFunction(() => document.getElementById("desktop-download").href.endsWith(".AppImage"));
      assert.equal(await page.locator("#download-retry").isVisible(), false);
    });
    await scenario({ platform: "Win32", hintPlatform: "Windows", userAgent: "Win64 x64", mode: "cli" }, async page => {
      assert.match(await page.locator("#download-status").textContent(), /henüz yayımlanmamış/);
      assert.equal(await page.locator("#download-options").isVisible(), false);
      assert.equal(await page.locator("#desktop-download").getAttribute("href"), `${root}/releases`);
    });
    await scenario({ platform: "MacIntel", hintPlatform: "macOS", userAgent: "Macintosh", maxTouchPoints: 5, width: 390 }, async page => {
      assert.equal(await page.locator("#download-platform").inputValue(), "all");
      assert.equal(await page.locator("#download-options a").count(), 5);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.locator("#downloads").screenshot({ path: "/tmp/robo-downloads-mobile.png" });
    });
    console.log("PASS: Windows/Mac/Linux, ARM/unknown architecture, keyboard download, manual OS choice, API retry, CLI-only release and iPad fallback");
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
