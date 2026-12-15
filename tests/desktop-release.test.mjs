import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { resolveDesktopRelease } from "../scripts/resolve-desktop-release.mjs";

const app = { id: 123, tag_name: "v1.15.0", published_at: "2026-12-15T10:00:00Z", draft: false, prerelease: false };

test("manual default/latest selects the published stable release", async () => {
  for (const tag of ["", "latest", " latest "]) {
    assert.equal(await resolveDesktopRelease({ latest: async () => app }, { tag }), app);
  }
});
test("explicit and release-event tags stay pinned even when a newer release exists", async () => {
  for (const input of [{ tag: "v1.15.0" }, { eventTag: "v1.15.0" }]) {
    assert.equal(await resolveDesktopRelease({ byTag: async tag => { assert.equal(tag, "v1.15.0"); return app; }, latest: () => assert.fail("must not resolve latest") }, input), app);
  }
});
test("an SDK global latest is skipped along with drafts and prereleases", async () => {
  const sdk = { ...app, id: 456, tag_name: "sdk-ts-v0.2.0", published_at: "2026-12-15T12:00:00Z" };
  const selected = await resolveDesktopRelease({ latest: async () => sdk, list: async () => [sdk, { ...app, id: 1, draft: true }, { ...app, id: 2, prerelease: true }, { ...app, id: 3, published_at: "2026-12-01T00:00:00Z" }, app] });
  assert.equal(selected, app);
});
test("published prereleases can be built when explicitly selected", async () => {
  const beta = { ...app, tag_name: "v1.16.0-beta.1", prerelease: true };
  assert.equal(await resolveDesktopRelease({ byTag: async () => beta }, { tag: beta.tag_name }), beta);
});
test("drafts, SDK tags, missing releases and invalid IDs fail without creating a release", async () => {
  await assert.rejects(resolveDesktopRelease({}, { tag: "sdk-ts-v0.2.0" }), /application release tag/);
  await assert.rejects(resolveDesktopRelease({ byTag: async () => ({ ...app, draft: true }) }, { tag: app.tag_name }), /existing published/);
  await assert.rejects(resolveDesktopRelease({ byTag: async () => ({ ...app, id: null }) }, { tag: app.tag_name }), /existing published/);
  await assert.rejects(resolveDesktopRelease({ latest: async () => { throw Object.assign(new Error("missing"), { status: 404 }); }, list: async () => [] }), /No published stable/);
  await assert.rejects(resolveDesktopRelease({ latest: async () => { throw Object.assign(new Error("forbidden"), { status: 403 }); } }), /forbidden/);
});
test("release-please-config.json uses TaggedTOMLParser .value filter for Cargo.lock without creating a desktop tag", () => {
  const config = JSON.parse(readFileSync(new URL("../release-please-config.json", import.meta.url), "utf8"));
  assert.equal(config.packages["."]["include-component-in-tag"], false);
  for (const [pkgPath, pkg] of Object.entries(config.packages)) {
    assert.notEqual(pkg["package-name"], "robo-market-search-desktop", `unexpected package at ${pkgPath}`);
    assert.notEqual(pkg.component, "robo-market-search-desktop", `unexpected component at ${pkgPath}`);
  }
  const cargoLock = config.packages["."]["extra-files"].find(entry => entry && typeof entry === "object" && entry.path === "app/frontend/src-tauri/Cargo.lock");
  assert.deepEqual(cargoLock, {
    type: "toml",
    path: "app/frontend/src-tauri/Cargo.lock",
    jsonpath: "$.package[?(@.name.value=='robo-market-search-desktop')].version",
  });
});
test("desktop-release.yml keeps tauri-action build-only and uploads via gh release upload --clobber", () => {
  const workflow = readFileSync(new URL("../.github/workflows/desktop-release.yml", import.meta.url), "utf8");
  const tauriStart = workflow.indexOf("uses: tauri-apps/tauri-action@v1");
  const uploadStart = workflow.indexOf("- name: Upload Desktop Assets to Existing Release");
  assert.ok(tauriStart > 0 && uploadStart > tauriStart);
  const tauriStep = workflow.slice(tauriStart, uploadStart);
  const uploadStep = workflow.slice(uploadStart);
  assert.doesNotMatch(tauriStep, /^\s+(?:tagName|releaseName|releaseId):/m);
  assert.match(uploadStep, /RELEASE_TAG:\s+\$\{\{\s*needs\.resolve-release\.outputs\.tag\s*\}\}/);
  assert.match(uploadStep, /"release",\s*"upload",.*"--clobber"/);
});
