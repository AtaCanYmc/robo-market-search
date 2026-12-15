const repository = "https://github.com/AtaCanYmc/robo-market-search";
export const releaseAPI = "https://api.github.com/repos/AtaCanYmc/robo-market-search/releases/latest";
const labels = { macos: "macOS", windows: "Windows", linux: "Linux" };
const architectureLabels = { arm64: "ARM64 / Apple Silicon", x64: "x64 / Intel–AMD", x86: "32 bit", universal: "Universal" };

export function selectStableApplication(releases) {
  return releases.filter(release => release && !release.draft && !release.prerelease && /^v\d+\.\d+\.\d+$/.test(release.tag_name))
    .sort((a, b) => (b.published_at || "").localeCompare(a.published_at || ""))[0] || null;
}

export function detectDevice(info = {}) {
  const ua = info.userAgent ?? "";
  const platform = info.userAgentData?.platform || info.platform || ua;
  if (/Android|iPhone|iPad|iPod|CrOS/i.test(ua) || (/Mac/i.test(platform) && info.maxTouchPoints > 1)) return { platform: null, arch: null };
  const os = /Mac/i.test(platform) ? "macos" : /Win/i.test(platform) ? "windows" : /Linux/i.test(platform) ? "linux" : null;
  let arch = /aarch64|arm64/i.test(ua) ? "arm64" : /x86_64|Win64|WOW64|amd64|x64/i.test(ua) ? "x64" : /i[3-6]86/i.test(ua) ? "x86" : null;
  // Safari on Apple Silicon also reports Intel Mac; do not infer Intel from it.
  if (os === "macos" && !/aarch64|arm64/i.test(ua)) arch = null;
  return { platform: os, arch };
}

export function detectArchitecture(hints) {
  if (hints?.bitness === "32" && hints?.architecture === "x86") return "x86";
  if (hints?.architecture === "arm" && hints?.bitness === "64") return "arm64";
  if (hints?.architecture === "x86" && hints?.bitness === "64") return "x64";
  return null;
}

function assetArchitecture(name) {
  if (/universal/i.test(name)) return "universal";
  if (/aarch64|arm64/i.test(name)) return "arm64";
  if (/x86_64|amd64|x64/i.test(name)) return "x64";
  if (/(?:[_-])(?:i[3-6]86|x86)(?:[_\-.])/i.test(name)) return "x86";
  return null;
}

export function desktopAssets(release) {
  if (!release || release.draft || release.prerelease || !Array.isArray(release.assets) || typeof release.tag_name !== "string") throw new Error("Invalid stable release");
  return release.assets.flatMap(asset => {
    const name = asset.name;
    // CLI binaries and updater archives are not desktop installers.
    if (typeof name !== "string" || /[/\\]/.test(name) || !/^(?:RoboMarketSearch|robo-market-search)[_-]/i.test(name)) return [];
    const format = name.match(/\.(dmg|msi|exe|appimage|deb|rpm)$/i)?.[1].toLowerCase();
    const os = format === "dmg" ? "macos" : ["msi", "exe"].includes(format) ? "windows" : ["appimage", "deb", "rpm"].includes(format) ? "linux" : null;
    if (!os) return [];
    try {
      const url = new URL(asset.browser_download_url);
      const expected = `/AtaCanYmc/robo-market-search/releases/download/${release.tag_name}/`;
      const path = decodeURIComponent(url.pathname);
      if (url.protocol !== "https:" || url.hostname !== "github.com" || url.username || url.password || url.port || !path.startsWith(expected) || path.slice(expected.length) !== name) return [];
      const arch = assetArchitecture(name);
      const cpu = arch ? (os === "macos" ? architectureLabels[arch] : architectureLabels[arch].replace(" / Apple Silicon", "")) : "Mimari belirtilmemiş";
      return [{ name, platform: os, arch, format, url: url.href, label: `${labels[os]} · ${cpu} · ${format === "appimage" ? "AppImage" : format.toUpperCase()}` }];
    } catch { return []; }
  }).sort((a, b) => a.label.localeCompare(b.label));
}

export function preferredDownload(assets, device) {
  if (!device.platform) return null;
  const formats = { macos: ["dmg"], windows: ["exe", "msi"], linux: ["appimage"] }[device.platform];
  const candidates = assets.filter(asset => asset.platform === device.platform && (asset.arch === "universal" || (device.arch && asset.arch === device.arch)));
  for (const type of formats) {
    const matching = candidates.filter(asset => asset.format === type);
    const universal = matching.find(asset => asset.arch === "universal");
    if (universal) return universal;
    if (matching.length === 1) return matching[0];
  }
  return null;
}

export async function initializeDownloads(doc, info, fetcher = globalThis.fetch) {
  const primary = doc.getElementById("desktop-download");
  if (!primary) return;
  const hero = doc.getElementById("hero-desktop-download");
  const picker = doc.getElementById("download-picker");
  const select = doc.getElementById("download-platform");
  const options = doc.getElementById("download-options");
  const status = doc.getElementById("download-status");
  const retry = doc.getElementById("download-retry");
  const allReleases = doc.getElementById("download-all-releases");
  const device = detectDevice(info);
  let assets = [], version = "", state = "loading", controller;
  select.value = device.platform || "all";
  picker.hidden = false;

  function render() {
    const os = select.value === "all" ? null : select.value;
    const displayed = assets.filter(asset => !os || asset.platform === os);
    const preferred = preferredDownload(assets, { platform: os, arch: os === device.platform ? device.arch : null });
    options.replaceChildren();
    for (const asset of displayed) {
      const item = doc.createElement("li"), link = doc.createElement("a");
      const label = doc.createElement("span"), action = doc.createElement("span"), arrow = doc.createElement("span");
      link.href = asset.url;
      link.setAttribute("download", "");
      label.className = "download-option-label";
      label.textContent = asset.label;
      action.className = "download-option-action";
      action.textContent = "İndir ";
      arrow.className = "download-option-icon";
      arrow.setAttribute("aria-hidden", "true");
      arrow.textContent = "↓";
      action.append(arrow);
      link.append(label, action);
      item.append(link);
      options.append(item);
    }
    options.hidden = displayed.length === 0;
    primary.href = preferred?.url || (displayed.length ? "#download-options" : `${repository}/releases`);
    primary.textContent = preferred ? `${labels[os]} için indir · ${preferred.format === "appimage" ? "AppImage" : preferred.format.toUpperCase()}` : displayed.length ? (os ? `${labels[os]} paketini seç` : "İşletim sistemini seç") : "Yayımlanan sürümleri aç ↗";
    if (hero) {
      hero.href = preferred?.url || "#downloads";
      hero.textContent = preferred ? `${labels[os]} için indir` : os ? `${labels[os]} indirme seçenekleri` : "Masaüstü indirme seçenekleri";
    }
    allReleases.hidden = !displayed.length;
    retry.hidden = state !== "error";
    if (state === "loading") status.textContent = `${os ? labels[os] + " için " : ""}yayımlanan masaüstü paketleri kontrol ediliyor…`;
    else if (state === "error") status.textContent = "İndirme listesi alınamadı. Tekrar deneyin veya GitHub sürümlerini açın.";
    else if (!displayed.length) status.textContent = `${version}: ${os ? labels[os] + " için " : ""}masaüstü yükleyicisi henüz yayımlanmamış. CLI dosyaları masaüstü paketi olarak gösterilmez.`;
    else if (preferred) status.textContent = `${version} · ${preferred.label}. Başka bir sistem veya paket de seçebilirsiniz.`;
    else status.textContent = `${version} · İşletim sistemi ve işlemci mimarinize uygun paketi seçin. Tarayıcı mimariyi her zaman bildiremez.`;
  }

  async function refresh() {
    controller?.abort();
    const current = new AbortController();
    controller = current;
    state = "loading";
    render();
    const timeout = setTimeout(() => current.abort(), 8000);
    try {
      const response = await fetcher(releaseAPI, { signal: current.signal, credentials: "omit", referrerPolicy: "no-referrer", headers: { Accept: "application/vnd.github+json" } });
      if (!response.ok) throw new Error("Release unavailable");
      let release = await response.json();
      if (!selectStableApplication([release])) {
        // The independently versioned TypeScript SDK can be GitHub's global latest.
        let page = 1;
        release = null;
        while (!release) {
          const list = await fetcher(`${releaseAPI.replace(/\/latest$/, "")}?per_page=100&page=${page++}`, { signal: current.signal, credentials: "omit", referrerPolicy: "no-referrer", headers: { Accept: "application/vnd.github+json" } });
          if (!list.ok) throw new Error("Release list unavailable");
          const releases = await list.json();
          if (!Array.isArray(releases) || !releases.length) throw new Error("No stable application release");
          release = selectStableApplication(releases);
          if (!release && releases.length < 100) throw new Error("No stable application release");
        }
      }
      const found = desktopAssets(release);
      if (controller !== current) return;
      assets = found;
      version = release.tag_name;
      state = "ready";
    } catch {
      if (controller !== current) return;
      assets = [];
      state = "error";
    } finally {
      clearTimeout(timeout);
      if (controller === current) render();
    }
  }
  select.addEventListener("change", render);
  retry.addEventListener("click", refresh);
  if (device.platform && info.userAgentData?.getHighEntropyValues) {
    Promise.resolve().then(() => info.userAgentData.getHighEntropyValues(["architecture", "bitness"])).then(hints => {
      device.arch = detectArchitecture(hints) || device.arch;
      render();
    }).catch(() => {});
  }
  await refresh();
}

if (typeof document !== "undefined") void initializeDownloads(document, navigator);
