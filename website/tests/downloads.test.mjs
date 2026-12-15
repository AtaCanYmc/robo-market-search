import assert from "node:assert/strict";
import { test } from "node:test";
import { detectDevice, detectArchitecture, desktopAssets, preferredDownload, selectStableApplication, initializeDownloads } from "../assets/downloads.mjs";

test("stable application selection excludes SDK, draft and prerelease releases", () => {
  const app = { tag_name: "v1.15.0", published_at: "2026-12-15" };
  assert.equal(selectStableApplication([{ tag_name: "sdk-ts-v1.0.0" }, { ...app, draft: true }, { ...app, prerelease: true }, { tag_name: "v1.14.0", published_at: "2026-12-14" }, app]), app);
  assert.equal(selectStableApplication([]), null);
});

function release(names) {
  return { tag_name: "v1.15.0", assets: names.map(name => ({ name, browser_download_url: `https://github.com/AtaCanYmc/robo-market-search/releases/download/v1.15.0/${name}` })) };
}
const names = ["RoboMarketSearch_1.15.0_aarch64.dmg", "RoboMarketSearch_1.15.0_x64.dmg", "RoboMarketSearch_1.15.0_x64-setup.exe", "RoboMarketSearch_1.15.0_x64_en-US.msi", "robo-market-search_1.15.0_amd64.AppImage", "robo-market-search_1.15.0_amd64.deb", "RoboMarketSearch-1.15.0-1.x86_64.rpm"];

test("desktop OS detection works without treating mobile or ChromeOS as desktop", () => {
  assert.deepEqual(detectDevice({ platform: "Win32", userAgent: "Windows NT 10.0; Win64; x64" }), { platform: "windows", arch: "x64" });
  assert.deepEqual(detectDevice({ platform: "Linux x86_64", userAgent: "X11; Linux x86_64" }), { platform: "linux", arch: "x64" });
  assert.deepEqual(detectDevice({ platform: "MacIntel", userAgent: "Intel Mac OS X" }), { platform: "macos", arch: null });
  for (const userAgent of ["Android Linux aarch64", "iPhone Mac OS X", "CrOS x86_64"]) assert.equal(detectDevice({ userAgent }).platform, null);
  assert.equal(detectDevice({ platform: "MacIntel", maxTouchPoints: 5 }).platform, null);
});

test("architecture hints handle Windows ARM, x64 and 32 bit without guessing", () => {
  assert.equal(detectArchitecture({ architecture: "arm", bitness: "64" }), "arm64");
  assert.equal(detectArchitecture({ architecture: "x86", bitness: "64" }), "x64");
  assert.equal(detectArchitecture({ architecture: "x86", bitness: "32" }), "x86");
  assert.equal(detectArchitecture({ architecture: "", bitness: "" }), null);
});

test("only desktop installers count; current CLI assets and updater files are excluded", () => {
  assert.equal(desktopAssets(release(names)).length, 7);
  assert.deepEqual(desktopAssets(release(["robo-search-windows-x64.exe", "robo-search-macos-arm64", "RoboMarketSearch.app.tar.gz", "RoboMarketSearch_1.15.0_x64-setup.exe.sig"])), []);
});

test("download URLs must point at the same repository, tag and asset name", () => {
  const valid = release([names[0]]);
  for (const url of ["javascript:alert(1)", "https://evil.example/app.dmg", valid.assets[0].browser_download_url.replace("v1.15.0", "v1.14.0"), valid.assets[0].browser_download_url + ".different"]) {
    assert.deepEqual(desktopAssets({ ...valid, assets: [{ ...valid.assets[0], browser_download_url: url }] }), []);
  }
  assert.throws(() => desktopAssets({ ...valid, prerelease: true }));
  assert.throws(() => desktopAssets({ ...valid, draft: true }));
  assert.throws(() => desktopAssets({ assets: [] }));
});

test("compatible architecture and portable installer are preferred", () => {
  const assets = desktopAssets(release(names));
  assert.equal(preferredDownload(assets, { platform: "windows", arch: "x64" }).format, "exe");
  assert.equal(preferredDownload(assets, { platform: "linux", arch: "x64" }).format, "appimage");
  assert.equal(preferredDownload(assets, { platform: "macos", arch: "arm64" }).name, names[0]);
  assert.equal(preferredDownload(assets, { platform: "windows", arch: "arm64" }), null);
  assert.equal(preferredDownload(assets, { platform: "macos", arch: null }), null);
  assert.equal(preferredDownload(assets, { platform: null, arch: null }), null);
  assert.equal(preferredDownload(desktopAssets(release([names[5]])), { platform: "linux", arch: "x64" }), null);
});

test("universal Mac packages work without architecture data", () => {
  const assets = desktopAssets(release([...names, "RoboMarketSearch_1.15.0_universal.dmg"]));
  assert.equal(preferredDownload(assets, { platform: "macos", arch: null }).arch, "universal");
});

test("download-options links render explicit download affordance and attributes", async () => {
  const makeEl = tag => ({
    tag,
    attrs: {},
    children: [],
    className: "",
    textContent: "",
    href: "",
    value: "",
    hidden: false,
    setAttribute(k, v) { this.attrs[k] = v; },
    addEventListener() {},
    append(...nodes) { this.children.push(...nodes); },
    replaceChildren(...nodes) { this.children = [...nodes]; },
  });
  const byId = Object.fromEntries(["desktop-download", "hero-desktop-download", "download-picker", "download-platform", "download-options", "download-status", "download-retry", "download-all-releases"].map(id => [id, makeEl(id)]));
  const doc = { getElementById: id => byId[id] ?? null, createElement: makeEl };
  await initializeDownloads(doc, { platform: "MacIntel", userAgent: "Intel Mac OS X" }, async () => ({ ok: true, json: async () => release([names[0]]) }));
  const link = byId["download-options"].children[0].children[0];
  assert.equal(link.href, release([names[0]]).assets[0].browser_download_url);
  assert.equal(link.attrs.download, "");
  assert.equal(link.children[0].className, "download-option-label");
  assert.equal(link.children[0].textContent, "macOS · ARM64 / Apple Silicon · DMG");
  assert.equal(link.children[1].className, "download-option-action");
  assert.equal(link.children[1].textContent, "İndir ");
  assert.equal(link.children[1].children[0].className, "download-option-icon");
  assert.equal(link.children[1].children[0].attrs["aria-hidden"], "true");
  assert.equal(link.children[1].children[0].textContent, "↓");
});
