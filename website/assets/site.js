"use strict";

// Local illustrations of price + shipping, never live marketplace data.
const samples = {
  "ESP32-S3 DevKitC": [
    { store: "Robo90", price: 348.5, shipping: 89 },
    { store: "Direnç.net", price: 379, shipping: 49 },
    { store: "Robotistan", price: 412.9, shipping: 59 },
  ],
  "MPU6050 IMU": [
    { store: "Motorobit", price: 64.9, shipping: 79 },
    { store: "Robolink", price: 72, shipping: 49 },
    { store: "Robotistan", price: 84.5, shipping: 59 },
  ],
  "NEMA 17 Step Motor": [
    { store: "Robolink", price: 285, shipping: 69 },
    { store: "Direnç.net", price: 298.4, shipping: 49 },
    { store: "Özdisan", price: 315, shipping: 79 },
  ],
};
const money = new Intl.NumberFormat("tr-TR", {
  style: "currency",
  currency: "TRY",
});
const results = document.getElementById("demo-results");
const query = document.getElementById("part-query");
const shipping = document.getElementById("include-shipping");

function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}
function showComparison() {
  const input = query.value.trim();
  const key = Object.keys(samples).find(
    (name) => name.toLocaleLowerCase("tr") === input.toLocaleLowerCase("tr")
  );
  // Remember row positions so a changed order can be shown as movement.
  const before = new Map(
    [...results.children].map((row) => [
      row.dataset.store,
      row.getBoundingClientRect().top,
    ])
  );
  results.replaceChildren();
  document.querySelectorAll("[data-query]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.query === key));
  });
  if (!key) {
    const empty = node("div", "demo-empty");
    empty.append(
      node(
        "h3",
        "",
        input
          ? "Bu parça için örnek veri bulunmuyor."
          : "Karşılaştırmak için bir örnek seç."
      )
    );
    empty.append(
      node(
        "p",
        "",
        "ESP32-S3, MPU6050 veya NEMA 17 düğmelerinden birini kullan. Diğer parçaları gerçek mağazalarda aramak için CLI veya masaüstü uygulamasını kur."
      )
    );
    results.append(empty);
    document.getElementById("demo-status").textContent =
      "Sonuç yok. Bu demo yalnızca üç hazır örnek içerir.";
    return;
  }
  const amount = (item, withShipping) =>
    item.price + (withShipping ? item.shipping : 0);
  const rank = (withShipping) =>
    [...samples[key]].sort(
      (a, b) => amount(a, withShipping) - amount(b, withShipping)
    );
  const sorted = rank(shipping.checked);
  // One scale for both states keeps bar lengths comparable when toggling.
  const longest = Math.max(...samples[key].map((item) => amount(item, true)));
  for (const item of sorted) {
    const row = node("article", "result");
    row.dataset.store = item.store;
    row.append(node("h3", "result-store", item.store));
    row.append(
      node(
        "p",
        "result-total",
        money.format(amount(item, shipping.checked))
      )
    );
    const bar = node("div", "result-bar");
    bar.setAttribute("aria-hidden", "true");
    const parts = [["bar-price", item.price]];
    if (shipping.checked) parts.push(["bar-shipping", item.shipping]);
    for (const [name, value] of parts) {
      const part = node("span", name);
      part.style.width = `${(value / longest) * 100}%`;
      bar.append(part);
    }
    row.append(bar);
    row.append(
      node(
        "p",
        "result-shipping",
        shipping.checked
          ? `${money.format(item.price)} ürün + ${money.format(
              item.shipping
            )} kargo`
          : "Kargo dahil değil"
      )
    );
    results.append(row);
  }
  if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    for (const row of results.children) {
      const offset =
        (before.get(row.dataset.store) ?? NaN) -
        row.getBoundingClientRect().top;
      if (offset)
        row.animate(
          [{ transform: `translateY(${offset}px)` }, { transform: "none" }],
          { duration: 280, easing: "ease-out" }
        );
    }
  }
  document.getElementById(
    "demo-status"
  ).textContent = `Yalnızca ürün fiyatında en düşük: ${
    rank(false)[0].store
  }. Kargo dahil en düşük: ${rank(true)[0].store}.`;
}
document.getElementById("demo-form").addEventListener("submit", (event) => {
  event.preventDefault();
  showComparison();
});
shipping.addEventListener("change", showComparison);
document.querySelectorAll("[data-query]").forEach((button) => {
  button.addEventListener("click", () => {
    query.value = button.dataset.query;
    showComparison();
  });
});
document.getElementById("demo-controls").hidden = false;
document.getElementById("quick-queries").hidden = false;
document.getElementById("shipping-control").hidden = false;
showComparison();

const menuButton = document.querySelector(".menu-toggle");
const navigation = document.getElementById("navigation");
const mobile = window.matchMedia("(max-width: 860px)");
function closeMenu(returnFocus = false) {
  menuButton.setAttribute("aria-expanded", "false");
  navigation.hidden = mobile.matches;
  if (returnFocus) menuButton.focus();
}
function syncMenu() {
  menuButton.hidden = !mobile.matches;
  closeMenu();
}
menuButton.addEventListener("click", () => {
  const opening = menuButton.getAttribute("aria-expanded") !== "true";
  menuButton.setAttribute("aria-expanded", String(opening));
  navigation.hidden = !opening;
});
navigation.addEventListener("click", (event) => {
  const link = event.target.closest("a");
  if (!link) return;
  closeMenu();
  // Move focus to an in-page destination after the mobile navigation collapses.
  if (mobile.matches && link.hash && link.origin === location.origin) {
    const destination = document.getElementById(link.hash.slice(1));
    if (destination) {
      destination.tabIndex = -1;
      destination.focus({ preventScroll: true });
    }
  }
});
document.addEventListener("keydown", (event) => {
  if (
    event.key === "Escape" &&
    menuButton.getAttribute("aria-expanded") === "true"
  )
    closeMenu(true);
});
mobile.addEventListener("change", syncMenu);
syncMenu();

const screens = {
  desktop: {
    file: "desktop_app.png",
    alt: "Güncel uygulamada örnek ürün araması ve altı mağaza filtresi",
    caption:
      "Güncel uygulamada ürün arama ve karşılaştırma. Ürünler, fiyatlar ve stoklar örnek veridir; canlı mağaza sorgusu yapılmadı.",
  },
  bom: {
    file: "agent_bom.png",
    alt: "Güncel AI ajanı arayüzünde örnek projeye ait beş bileşenli malzeme listesi",
    caption:
      "Güncel arayüzde örnek malzeme listesi. AI yanıtı demo verisidir; gerçek sağlayıcı çağrısı yapılmadı. Sonuçları veri sayfalarıyla doğrula.",
  },
  cart: {
    file: "agent_cart.png",
    alt: "Güncel uygulamada örnek sepetin ürün ve kargo maliyetleriyle iki mağazaya dağılımı",
    caption:
      "Güncel arayüzde örnek mağaza dağılımı. Tüm tutarlar kurgusaldır; satın alma önerisi değildir.",
  },
  cli: {
    file: "cli_example.png",
    alt: "Terminalde Robo Market Search komut satırı arama çıktısı",
    caption:
      "Terminalden ürün araması. Arşiv kaydı; fiyatlar güncel olmayabilir.",
  },
};
document.querySelector(".showcase-tabs").hidden = false;
const productImage = document.getElementById("product-image");
const imageStatus = document.getElementById("image-status");
productImage.addEventListener("load", () => {
  imageStatus.textContent = "";
});
productImage.addEventListener("error", () => {
  imageStatus.textContent =
    "Görsel yüklenemedi. Başka bir ekran seçebilir veya aynı düğmeyle yeniden deneyebilirsin.";
});
document.querySelectorAll("[data-screen]").forEach((button) => {
  button.addEventListener("click", () => {
    const screen = screens[button.dataset.screen];
    const image = document.getElementById("product-image");
    image.src = `assets/${screen.file}`;
    imageStatus.textContent =
      image.complete && image.naturalWidth
        ? ""
        : "Uygulama görüntüsü yükleniyor…";
    image.alt = screen.alt;
    document.getElementById("product-caption").textContent = screen.caption;
    document
      .querySelectorAll("[data-screen]")
      .forEach((item) =>
        item.setAttribute("aria-pressed", String(item === button))
      );
  });
});
const installation = {
  cli: {
    label: "Terminal, pip ile",
    code: 'pip install "robo-market-search[cli]"\nrobo-search "ESP32" --limit 3',
    note: "Komut satırından altı mağazada arama yap.",
  },
  sdk: {
    label: "Python SDK",
    code: 'pip install robo-market-search\n\n# Python dosyanızda:\nfrom robo_market_search import Client\n\nclient = Client()\nresults = client.search("ESP32")\nprint(results)',
    note: "Çekirdek SDK için AI sağlayıcısı veya web framework gerekmez.",
  },
  docker: {
    label: "Docker, GHCR imajı ile",
    code: "docker run -d --name robo-market-api -p 8000:8000 -v robo-data:/data ghcr.io/atacanymc/robo-market-search:latest",
    note: "Docker yeterli; depoyu klonlamak veya Python kurmak gerekmez. API: http://localhost:8000/docs. Veriler robo-data volume’ünde saklanır. Bu imaj web arayüzünü içermez.",
  },
  brew: {
    label: "Homebrew, macOS ve Linux",
    code: 'brew install atacanymc/tap/robo-market-search\nrobo-search "ESP32" --limit 3',
    note: "Homebrew kurulu macOS ve Linux sistemleri için CLI kurulumu.",
  },
};
document.querySelector(".install-choices").hidden = false;
document.querySelectorAll("[data-install]").forEach((button) => {
  button.addEventListener("click", () => {
    const method = installation[button.dataset.install];
    document.getElementById("install-code").textContent = method.code;
    document.getElementById("install-label").textContent = method.label;
    document.getElementById("install-note").textContent = method.note;
    document.getElementById("copy-status").textContent = "";
    document
      .querySelectorAll("[data-install]")
      .forEach((item) =>
        item.setAttribute("aria-pressed", String(item === button))
      );
  });
});
const copyButton = document.getElementById("copy-command");
copyButton.hidden = false;
copyButton.addEventListener("click", async () => {
  const status = document.getElementById("copy-status");
  try {
    await navigator.clipboard.writeText(
      document.getElementById("install-code").textContent
    );
    status.textContent = "Kod panoya kopyalandı.";
  } catch {
    status.textContent =
      "Panoya erişilemedi. Kodu seçip elle kopyalayabilirsiniz.";
  }
});
