# Tauri Linux dependency tracking

## npm / Cargo compatibility

The JavaScript `@tauri-apps/api` and Rust `tauri` runtime must share a major/minor version; plugin npm and Rust versions must match exactly. [Tauri dependency update rules](https://v2.tauri.app/develop/updating-dependencies/)

The current core pair is npm API 2.12.5 / Rust 2.12.6; shell is 2.6.0 on both sides. npm API and Rust core ranges stay within 2.12, and shell versions are pinned together. The CLI is versioned independently. Update manifests and lockfiles in the same change when changing these pairs.

```sh
cd app/frontend
npm ci
npm run check:tauri
npm test
npm run build
```

`check:tauri` reads the committed npm/Cargo lockfiles and compares installed npm versions when present. This catches an incompatible lockfile even when an older local `node_modules` directory masks it. Frontend PR CI runs it; release CI runs it before building the Python sidecar or native app. Cargo release builds use `--locked`. Do not use `--ignore-version-mismatches` to hide incompatibility.

The v1.14.0 desktop run failed on all three platforms because npm API 2.13.0 was paired with locked Rust 2.12.6. Retrying that immutable tag alone still checks out its original manifests; a source fix must be included in a subsequent release. Existing release tags are not rewritten by this fix.

## Linux dependency graph

The Linux desktop build currently resolves Tauri 2.12.6, Wry 0.57.2, GTK 0.18.2 and `glib` 0.18.5. The latter is affected by [RUSTSEC-2024-0429](https://rustsec.org/advisories/RUSTSEC-2024-0429). The GTK3 bindings and WebKitGTK stack constrain the resolved GLib version. Follow the upstream migration in [Tauri runtime-wry #12561](https://github.com/tauri-apps/tauri/issues/12561) and [Tao #1104](https://github.com/tauri-apps/tao/pull/1104).

Dependabot proposes changes to the Tauri Cargo dependencies under `app/frontend/src-tauri`. When a GTK4-capable release is available, update the compatible Tauri and plugin versions together. Verify the Linux dependency graph from that directory.

```sh
cargo tree --locked --target x86_64-unknown-linux-gnu -i glib@0.18.5
cargo audit
```

If the old version is still present, inspect its reverse dependencies. Close the advisory after the Linux graph drops the affected version, the audit clears the advisory, and the Linux Tauri build and installer smoke test pass.

<!-- explanatory-diagram:start -->

## Explanatory diagram

The pinned Linux dependency graph constrains glib updates; an upstream version announcement alone does not prove remediation.

![Linux dependency verification](diagrams/desktop-security.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Inspect the locked graph<br/>Tauri -&gt; Wry -&gt; GTK -&gt; glib"]
    N1["Check affected dependencies<br/>cargo tree --locked"]
    N0 -->|"TRACE"| N1
    N2["Evaluate compatible updates<br/>cargo audit + upstream migration"]
    N1 -->|"AUDIT"| N2
    N3["Build and smoke-test Linux<br/>close advisory only after checks pass"]
    N2 -->|"VERIFY"| N3
```

</details>

[Standalone HTML diagram](diagrams/desktop-security.html)
<!-- explanatory-diagram:end -->
