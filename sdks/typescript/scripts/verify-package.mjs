// Install the actual npm tarball outside this checkout, then run JS and TS users.
import assert from "node:assert/strict";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { execFileSync } from "node:child_process";

const directory = mkdtempSync(join(tmpdir(), "robo-ts-package-"));
const npm = process.env.npm_execpath;
assert.ok(npm, "Run via npm run test:package");
try {
  const reports = JSON.parse(execFileSync(process.execPath, [npm, "pack", "--ignore-scripts", "--json", "--pack-destination", directory], { encoding: "utf8" }));
  const report = Array.isArray(reports) ? reports[0] : reports.files ? reports : Object.values(reports)[0];
  assert.ok(report?.files, "npm pack did not return package file details");
  const paths = report.files.map(file => file.path);
  for (const required of ["dist/index.js", "dist/index.d.ts", "dist/schema.d.ts", "openapi.json", "LICENSE", "README.md"]) {
    assert.ok(paths.includes(required), `Missing package file: ${required}`);
  }
  assert.ok(!paths.some(path => path.startsWith("src/") || path.startsWith("tests/")));
  writeFileSync(join(directory, "package.json"), JSON.stringify({ type: "module", private: true }));
  cpSync(resolve("node_modules"), join(directory, "node_modules"), { recursive: true });
  execFileSync(process.execPath, [npm, "install", "--offline", "--ignore-scripts", "--no-audit", "--no-fund", "--package-lock=false", join(directory, report.filename)], { cwd: directory, stdio: "pipe" });
  writeFileSync(join(directory, "consumer.mjs"), `
import assert from 'node:assert/strict';
import { createRoboMarketClient } from '@robo-market-search/sdk';
const client = createRoboMarketClient({ baseUrl: 'https://sdk.example', fetch: async () => Response.json({status: 'ok', version: 'fixture'}) });
assert.equal((await client.GET('/health')).data.status, 'ok');
`);
  execFileSync(process.execPath, [join(directory, "consumer.mjs")], { cwd: directory, stdio: "inherit" });
  writeFileSync(join(directory, "consumer.ts"), `
import { createRoboMarketClient } from '@robo-market-search/sdk';
import type { components } from '@robo-market-search/sdk/schema';
const request: components['schemas']['SearchRequest'] = { query: 'LM358N' };
const client = createRoboMarketClient({ baseUrl: 'https://sdk.example' });
client.POST('/api/v1/search', { body: request });
// @ts-expect-error Packed declarations must reject invalid query types.
client.POST('/api/v1/search', { body: { query: 42 } });
`);
  execFileSync(process.execPath, [resolve("node_modules/typescript/lib/tsc.js"), "--noEmit", "--strict", "--target", "ES2022", "--module", "NodeNext", "--moduleResolution", "NodeNext", join(directory, "consumer.ts")], { cwd: directory, stdio: "inherit" });
  assert.ok(JSON.parse(readFileSync(join(directory, "node_modules/@robo-market-search/sdk/openapi.json"))).paths["/api/v1/search"]);
  console.log("PASS: npm tarball installs offline outside checkout; ESM JavaScript, generated declarations and schema exports work");
} finally {
  rmSync(directory, { recursive: true, force: true });
}
