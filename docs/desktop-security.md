# Tauri Linux dependency tracking

The Linux desktop build currently resolves Tauri 2.12.6, Wry 0.57.2, GTK 0.18.2 and `glib` 0.18.5. The latter is affected by [RUSTSEC-2024-0429](https://rustsec.org/advisories/RUSTSEC-2024-0429). The GTK3 bindings and WebKitGTK stack constrain the resolved GLib version. Follow the upstream migration in [Tauri runtime-wry #12561](https://github.com/tauri-apps/tauri/issues/12561) and [Tao #1104](https://github.com/tauri-apps/tao/pull/1104).

Dependabot proposes changes to the Tauri Cargo dependencies under `app/frontend/src-tauri`. When a GTK4-capable release is available, update the compatible Tauri and plugin versions together. Verify the Linux dependency graph from that directory.

```sh
cargo tree --locked --target x86_64-unknown-linux-gnu -i glib@0.18.5
cargo audit
```

If the old version is still present, inspect its reverse dependencies. Close the advisory after the Linux graph drops the affected version, the audit clears the advisory, and the Linux Tauri build and installer smoke test pass.
