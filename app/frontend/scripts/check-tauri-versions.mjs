// Check the committed dependency graphs without requiring a Rust installation.
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const pairs = [
  { npm: '@tauri-apps/api', cargo: 'tauri', exact: false },
  { npm: '@tauri-apps/plugin-shell', cargo: 'tauri-plugin-shell', exact: true },
];

function crateVersion(lock, name) {
  // Cargo generates one [[package]] table per package; dependency strings and
  // nested tables are not package declarations. Only read name/version fields.
  const found = lock.split(/^\[\[package\]\]\s*$/m).slice(1).flatMap(table => {
    const packageName = table.match(/^name\s*=\s*"([^"]+)"\s*$/m)?.[1];
    const version = table.match(/^version\s*=\s*"([^"]+)"\s*$/m)?.[1];
    return packageName === name && version ? [version] : [];
  });
  if (found.length !== 1) throw new Error(`Expected one locked ${name} crate; found ${found.length}`);
  return found[0];
}

function cargoPackageMeta(cargoManifest) {
  const section = cargoManifest.split(/^\[package\]\s*$/m)[1]?.split(/^\[/m)[0] ?? '';
  const name = section.match(/^name\s*=\s*"([^"]+)"\s*$/m)?.[1];
  const version = section.match(/^version\s*=\s*"([^"]+)"\s*$/m)?.[1];
  if (!name || !version) throw new Error('Expected [package] name and version in Cargo.toml');
  return { name, version };
}

export function tauriVersionErrors(manifest, npmLock, cargoLock, installed = {}, cargoManifest = null) {
  const errors = [];
  for (const pair of pairs) {
    const npm = npmLock.packages?.[`node_modules/${pair.npm}`]?.version;
    const cargo = crateVersion(cargoLock, pair.cargo);
    if (!/^\d+\.\d+\.\d+$/.test(npm ?? '')) {
      errors.push(`Missing or unsupported locked version for ${pair.npm}`);
      continue;
    }
    const compatible = pair.exact ? npm === cargo : npm.split('.').slice(0, 2).join('.') === cargo.split('.').slice(0, 2).join('.');
    if (!compatible) errors.push(`${pair.npm} ${npm} does not match ${pair.cargo} ${cargo} (${pair.exact ? 'exact version' : 'major/minor'} required)`);
  }
  for (const name of [...pairs.map(pair => pair.npm), '@tauri-apps/cli']) {
    const declared = manifest.devDependencies?.[name];
    const lockedDeclaration = npmLock.packages?.['']?.devDependencies?.[name];
    if (!declared || declared !== lockedDeclaration) errors.push(`${name}: package.json and package-lock.json declarations differ`);
    const locked = npmLock.packages?.[`node_modules/${name}`]?.version;
    if (installed[name] && installed[name] !== locked) errors.push(`${name}: installed ${installed[name]} differs from lockfile ${locked}; run npm ci`);
  }
  if (cargoManifest !== null) {
    const pkg = cargoPackageMeta(cargoManifest);
    const locked = crateVersion(cargoLock, pkg.name);
    if (pkg.version !== locked) {
      errors.push(`Cargo.toml package ${pkg.name} ${pkg.version} differs from Cargo.lock ${locked}; update Cargo.lock for --locked builds`);
    }
  }
  return errors;
}

function main() {
  const root = fileURLToPath(new URL('../', import.meta.url));
  const readJSON = relative => JSON.parse(readFileSync(resolve(root, relative), 'utf8'));
  const installed = {};
  for (const name of [...pairs.map(pair => pair.npm), '@tauri-apps/cli']) {
    const path = resolve(root, 'node_modules', name, 'package.json');
    if (existsSync(path)) installed[name] = JSON.parse(readFileSync(path, 'utf8')).version;
  }
  const errors = tauriVersionErrors(
    readJSON('package.json'),
    readJSON('package-lock.json'),
    readFileSync(resolve(root, 'src-tauri/Cargo.lock'), 'utf8'),
    installed,
    readFileSync(resolve(root, 'src-tauri/Cargo.toml'), 'utf8'),
  );
  if (errors.length) throw new Error(`Tauri dependency versions are inconsistent:\n${errors.join('\n')}\nUpdate npm and Cargo manifests/lockfiles together; do not bypass Tauri's version check.`);
  console.log('PASS: Tauri npm/Cargo lockfiles and installed packages are compatible');
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  try { main(); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
