// Run against a local HTTP server. See ../README.md for setup.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const baseURL = process.env.SITE_URL || "http://127.0.0.1:8765";
const output = process.env.WEBSITE_TEST_OUTPUT || "/tmp/robo-website-check";
fs.mkdirSync(output, { recursive: true });

(async () => {
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.CHROME_PATH
      ? { executablePath: process.env.CHROME_PATH }
      : {}),
  });
  try {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
      reducedMotion: "reduce",
    });
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    // Exercise both clipboard branches without touching the host clipboard.
    await page.addInitScript(() => {
      window.testClipboard = "";
      Object.defineProperty(navigator, "clipboard", {
        configurable: true,
        value: {
          writeText: async (text) => {
            window.testClipboard = text;
          },
        },
      });
    });
    const errors = [];
    const failures = [];
    await page.route("https://api.github.com/repos/AtaCanYmc/robo-market-search/releases/latest", route => route.fulfill({ json: { tag_name: "v0.0.0", assets: [] } }));
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("response", (response) => {
      if (response.status() >= 400) failures.push(response.url());
    });
    await page.goto(baseURL);
    const icons = await page
      .locator('link[rel="icon"], link[rel="apple-touch-icon"]')
      .evaluateAll((links) => links.map((link) => link.href));
    assert.equal(icons.length, 4);
    for (const href of icons) {
      const response = await page.request.get(href);
      assert.equal(response.status(), 200, `Favicon must load: ${href}`);
    }
    await page.locator(".result").first().waitFor();
    assert.equal(await page.locator("h1").count(), 1);
    assert.equal(
      await page.locator(".result-store").first().textContent(),
      "Direnç.net"
    );
    await page.locator("#include-shipping").uncheck();
    assert.equal(
      await page.locator(".result-store").first().textContent(),
      "Robo90"
    );
    assert.match(
      await page.locator(".result-total").first().textContent(),
      /348,50/
    );
    await page.locator("#include-shipping").check();
    for (const name of [
      "ESP32-S3 DevKitC",
      "MPU6050 IMU",
      "NEMA 17 Step Motor",
    ]) {
      await page.locator(`[data-query="${name}"]`).click();
      assert.equal(await page.locator(".result").count(), 3);
      assert.equal(
        await page
          .locator(`[data-query="${name}"]`)
          .getAttribute("aria-pressed"),
        "true"
      );
    }
    for (const query of [
      "",
      "olmayan parça",
      '<img src=x onerror="window.injected=true">',
    ]) {
      await page.locator("#part-query").fill(query);
      await page.locator("#part-query").press("Enter");
      assert.equal(await page.locator(".result").count(), 0);
      assert.equal(await page.locator("#demo-results img").count(), 0);
      assert.equal(await page.evaluate(() => window.injected), undefined);
    }
    await page.locator('[data-query="ESP32-S3 DevKitC"]').click();
    console.log("PASS: example prices, sorting and safe input handling");
    for (const screen of ["bom", "cart", "cli", "desktop"]) {
      await page.locator(`[data-screen="${screen}"]`).click();
      await page.locator("#product-image").evaluate((image) => image.decode());
      assert.equal(
        await page
          .locator(`[data-screen="${screen}"]`)
          .getAttribute("aria-pressed"),
        "true"
      );
      assert.match(
        await page.locator("#product-caption").textContent(),
        screen === "cli" ? /Arşiv kaydı/ : /örnek/i
      );
    }
    await page.route("**/agent_cart.png*", (route) => route.abort());
    await page.locator('[data-screen="cart"]').click();
    // Force a new request even when the earlier showcase test decoded this image.
    await page.locator("#product-image").evaluate(image => { image.src = "assets/agent_cart.png?fixture-failure=1"; });
    await page.waitForFunction(() =>
      document
        .getElementById("image-status")
        .textContent.includes("yüklenemedi")
    );
    await page.unroute("**/agent_cart.png*");
    await page.locator('[data-screen="cart"]').click();
    await page.locator("#product-image").evaluate((image) => image.decode());
    await page.waitForFunction(
      () => document.getElementById("image-status").textContent === ""
    );
    await page.locator('[data-screen="desktop"]').click();
    for (const method of ["sdk", "docker", "brew", "cli"]) {
      console.log(`Checking installation: ${method}`);
      await page.locator(`[data-install="${method}"]`).click();
      assert.equal(
        await page.locator('[data-install][aria-pressed="true"]').count(),
        1
      );
      assert.ok(
        (await page.locator("#install-code").textContent()).length > 30
      );
      if (method === "docker") {
        assert.match(await page.locator("#install-code").textContent(), /docker run.*-v robo-data:\/data ghcr\.io\/atacanymc\/robo-market-search:latest/);
        assert.doesNotMatch(await page.locator("#install-code").textContent(), /git clone/);
        assert.match(await page.locator("#install-note").textContent(), /web arayüzünü içermez/);
      }
      await page.locator("#copy-command").click();
      await page.waitForFunction(() =>
        document
          .getElementById("copy-status")
          .textContent.includes("kopyalandı")
      );
      assert.match(
        await page.locator("#copy-status").textContent(),
        /kopyalandı/
      );
      assert.equal(
        await page.evaluate(() => window.testClipboard),
        await page.locator("#install-code").textContent()
      );
    }
    await page.evaluate(() =>
      Object.defineProperty(navigator, "clipboard", {
        configurable: true,
        value: { writeText: () => Promise.reject(new Error("Denied")) },
      })
    );
    await page.locator("#copy-command").click();
    await page.waitForFunction(() =>
      document
        .getElementById("copy-status")
        .textContent.includes("elle kopyalayabilirsiniz")
    );
    assert.match(
      await page.locator("#copy-status").textContent(),
      /elle kopyalayabilirsiniz/
    );
    for (const summary of await page.locator("summary").all()) {
      await summary.click();
      assert.equal(
        await summary.evaluate((element) => element.parentElement.open),
        true
      );
      await summary.press("Enter");
      assert.equal(
        await summary.evaluate((element) => element.parentElement.open),
        false
      );
    }
    const plugins = page.locator("#plugins");
    assert.match(await plugins.textContent(), /Altı mağaza hazır gelir/);
    assert.match(await plugins.locator("pre").textContent(), /ROBO_STORE_PLUGINS=examplecomponents/);
    assert.equal(await plugins.locator('a[href*="docs/plugin-development.md"]').count(), 1);
    assert.equal(await plugins.locator('a[href*="examples/store-plugin"]').count(), 1);
    for (const link of await plugins.locator("a").all()) {
      const disclosure = link.locator("xpath=ancestor::details");
      if (await disclosure.count()) await disclosure.locator("summary").click();
      await link.focus();
      assert.equal(await link.evaluate(element => element === document.activeElement), true);
      // Verify keyboard activation and exact destination without visiting GitHub.
      await link.evaluate(element => element.addEventListener("click", event => {
        event.preventDefault();
        window.pluginDestination = element.href;
      }, { once: true }));
      await link.press("Enter");
      assert.equal(await page.evaluate(() => window.pluginDestination), await link.getAttribute("href"));
      if (await disclosure.count()) await disclosure.locator("summary").click();
    }
    const sectionScreenshotStyle = ".site-header, .skip-link { visibility: hidden !important; }";
    await plugins.screenshot({ path: path.join(output, "plugins-desktop.png"), style: sectionScreenshotStyle });
    const links = await page
      .locator("a")
      .evaluateAll((items) => items.map((a) => a.getAttribute("href")));
    for (const href of links.filter((href) => href.startsWith("#"))) {
      assert.equal(
        await page.locator(href).count(),
        1,
        `Missing destination: ${href}`
      );
    }
    for (const href of new Set(links.filter((href) => href.startsWith("#")))) {
      const link = page
        .locator(`a[href="${href}"]:not(.skip-link)`)
        .filter({ visible: true })
        .first();
      await link.click();
      assert.equal(await page.evaluate(() => location.hash), href);
    }
    for (const width of [320, 375, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.goto(baseURL);
      await page.locator(".result").first().waitFor();
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.emulateMedia({ reducedMotion: "reduce" });
      if (width === 390) {
        await page.locator("#plugins").screenshot({ path: path.join(output, "plugins-mobile.png"), style: sectionScreenshotStyle });
      }
      assert.equal(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth
        ),
        true,
        `Overflow at ${width}px`
      );
      await page.screenshot({
        path: path.join(output, `${width}px.png`),
        fullPage: true,
        animations: "disabled",
      });
      if (width === 1440 || width === 390) {
        await page.screenshot({
          path: path.join(output, `${width}px-hero.png`),
          animations: "disabled",
        });
      }
    }
    await page.setViewportSize({ width: 390, height: 844 });
    const menu = page.locator(".menu-toggle");
    await page.locator("#navigation").waitFor({ state: "hidden" });
    assert.equal(await page.locator("#navigation").isVisible(), false);
    await menu.click();
    assert.equal(await menu.getAttribute("aria-expanded"), "true");
    await page.keyboard.press("Escape");
    assert.equal(
      await menu.evaluate((element) => element === document.activeElement),
      true
    );
    assert.equal(await page.locator("#navigation").isVisible(), false);
    await menu.press("Enter");
    await page.locator('#navigation a[href="#showcase"]').click();
    assert.equal(await page.locator("#navigation").isVisible(), false);
    assert.equal(
      await page.evaluate(() => document.activeElement.id),
      "showcase"
    );
    await menu.click();
    await page.locator('#navigation a[href="#plugins"]').click();
    assert.equal(await page.locator("#navigation").isVisible(), false);
    assert.equal(await page.evaluate(() => document.activeElement.id), "plugins");
    const pluginTitleBox = await page.locator("#plugins-title").boundingBox();
    const headerBox = await page.locator(".site-header").boundingBox();
    assert.ok(pluginTitleBox.y >= headerBox.y + headerBox.height, "Plugin heading must clear the sticky mobile header");
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.locator("#navigation").waitFor({ state: "visible" });
    assert.equal(await page.locator("#navigation").isVisible(), true);
    await page.goto(baseURL);
    await page.keyboard.press("Tab");
    assert.equal(
      await page
        .locator(".skip-link")
        .evaluate((element) => element === document.activeElement),
      true
    );
    await page.keyboard.press("Enter");
    assert.equal(await page.evaluate(() => location.hash), "#main");
    assert.equal(await page.evaluate(() => document.activeElement.id), "main");
    const contrastFailures = await page.evaluate(() => {
      function rgb(color) {
        return color
          .match(/[\d.]+/g)
          .slice(0, 3)
          .map(Number);
      }
      function luminance(color) {
        const linear = rgb(color).map((c) => {
          const n = c / 255;
          return n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4;
        });
        return linear[0] * 0.2126 + linear[1] * 0.7152 + linear[2] * 0.0722;
      }
      return [...document.body.querySelectorAll("*")].flatMap((element) => {
        if (
          !element.getClientRects().length ||
          ![...element.childNodes].some(
            (n) => n.nodeType === 3 && n.textContent.trim()
          )
        )
          return [];
        const style = getComputedStyle(element);
        let parent = element;
        while (
          parent &&
          getComputedStyle(parent).backgroundColor === "rgba(0, 0, 0, 0)"
        )
          parent = parent.parentElement;
        const background = parent
          ? getComputedStyle(parent).backgroundColor
          : "rgb(255,255,255)";
        const a = luminance(style.color),
          b = luminance(background);
        const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
        const large =
          parseFloat(style.fontSize) >= 24 ||
          (parseFloat(style.fontSize) >= 18.66 &&
            parseInt(style.fontWeight) >= 700);
        return ratio + 0.01 >= (large ? 3 : 4.5)
          ? []
          : [{ text: element.textContent.slice(0, 70), ratio }];
      });
    });
    assert.deepEqual(
      contrastFailures,
      [],
      "Text contrast must meet AA thresholds"
    );
    assert.equal(
      await page.evaluate(
        () => getComputedStyle(document.documentElement).scrollBehavior
      ),
      "auto"
    );
    const noJS = await browser.newContext({
      javaScriptEnabled: false,
      viewport: { width: 375, height: 844 },
    });
    const fallback = await noJS.newPage();
    await fallback.goto(baseURL);
    assert.equal(await fallback.locator("#navigation").isVisible(), true);
    assert.equal(await fallback.locator("h1").isVisible(), true);
    assert.equal(await fallback.locator("#install-code").isVisible(), true);
    assert.equal(await fallback.locator("noscript").isVisible(), true);
    assert.equal(await fallback.locator(".menu-toggle").isVisible(), false);
    assert.equal(
      await fallback.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth
      ),
      true
    );
    await noJS.close();
    assert.deepEqual(errors, []);
    assert.deepEqual(failures, []);
    console.log(
      "PASS: sample sorting, all examples, empty/unknown/XSS input, 4 screenshots, image failure/retry, 4 install modes, clipboard success/failure, all FAQ, anchor destinations, 6 viewport sizes, mobile menu/Escape/focus, keyboard skip link, default text contrast, reduced motion, no-JS fallback."
    );
    console.log(
      `No browser errors or failed local resources. Screenshots: ${output}`
    );
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
