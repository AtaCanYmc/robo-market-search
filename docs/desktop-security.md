# Tauri Linux dependency tracking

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
