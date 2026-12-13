import assert from 'node:assert/strict';
import { test } from 'node:test';
import { tauriVersionErrors } from '../scripts/check-tauri-versions.mjs';

const manifest = { devDependencies: { '@tauri-apps/api': '~2.12.5', '@tauri-apps/cli': '^2.13.0', '@tauri-apps/plugin-shell': '2.6.0' } };
const lock = () => ({ packages: {
  '': structuredClone(manifest),
  'node_modules/@tauri-apps/api': { version: '2.12.5' },
  'node_modules/@tauri-apps/cli': { version: '2.13.0' },
  'node_modules/@tauri-apps/plugin-shell': { version: '2.6.0' },
} });
const cargo = `version = 4
[[package]]
name = "tauri"
version = "2.12.6"
dependencies = ["tauri-plugin-shell"]
[[package]]
name = "tauri-plugin-shell"
version = "2.6.0"
`;

test('core patch versions may differ and CLI has an independent release cadence', () => {
  assert.deepEqual(tauriVersionErrors(manifest, lock(), cargo), []);
});

test('all three release failures are caught from the committed lockfile, even with an older installed API', () => {
  const broken = lock();
  broken.packages['node_modules/@tauri-apps/api'].version = '2.13.0';
  const errors = tauriVersionErrors(manifest, broken, cargo, { '@tauri-apps/api': '2.12.5' });
  assert.ok(errors.some(error => error.includes('2.13.0 does not match tauri 2.12.6')));
  assert.ok(errors.some(error => error.includes('installed 2.12.5 differs from lockfile 2.13.0')));
});

test('plugin patch versions must match exactly', () => {
  const broken = lock();
  broken.packages['node_modules/@tauri-apps/plugin-shell'].version = '2.6.1';
  assert.ok(tauriVersionErrors(manifest, broken, cargo).some(error => error.includes('exact version')));
});

test('stale manifest declarations and missing npm packages are reported', () => {
  const broken = lock();
  broken.packages[''].devDependencies['@tauri-apps/api'] = '^2.13.0';
  delete broken.packages['node_modules/@tauri-apps/api'];
  const errors = tauriVersionErrors(manifest, broken, cargo);
  assert.ok(errors.some(error => error.includes('Missing or unsupported locked version')));
  assert.ok(errors.some(error => error.includes('declarations differ')));
});

test('ambiguous or missing Rust packages cannot silently pass', () => {
  assert.throws(() => tauriVersionErrors(manifest, lock(), ''), /Expected one locked tauri crate/);
  assert.throws(() => tauriVersionErrors(manifest, lock(), cargo + '\n[[package]]\nname = "tauri"\nversion = "2.13.0"\n'), /found 2/);
});
