document.querySelectorAll('.lang a[hreflang="it"], .lang a[hreflang="en"]').forEach((link) => {
  link.addEventListener("click", () => {
    try {
      localStorage.setItem("donlucio_lang", link.getAttribute("hreflang"));
    } catch {}
  });
});

const header = document.querySelector(".site-header");
const nav = document.querySelector(".nav");
const menuToggle = document.querySelector(".menu-toggle");
const orderPanel = document.querySelector("#preordine");
const orderForm = document.querySelector("#preorder-form");
const orderError = document.querySelector("#order-error");
const orderStatus = document.querySelector("#order-status");
const orderTotal = document.querySelector("#order-total");
const copyButton = document.querySelector("#order-copy");
const sendLink = document.querySelector("#order-send");
const webviewNote = document.querySelector("#order-webview-note");
const WHATSAPP_PHONE = "393476203127";
const IN_APP_WEBVIEW = /Twitter|FBAN|FBAV|Instagram|TikTok|LinkedInApp|Line\//i.test(navigator.userAgent);

const prices = { riserva: 28, selezione: 19, latta: 69 };
const qtyInputs = {
  riserva: document.querySelector("#qty-riserva"),
  selezione: document.querySelector("#qty-selezione"),
  latta: document.querySelector("#qty-latta"),
};

let lastFocus = null;
let pageScrollBeforeOrder = 0;

menuToggle?.addEventListener("click", () => {
  const open = nav.classList.toggle("is-open");
  menuToggle.setAttribute("aria-expanded", String(open));
});

nav?.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => {
    nav.classList.remove("is-open");
    menuToggle?.setAttribute("aria-expanded", "false");
  });
});

const onScroll = () => {
  header?.classList.toggle("is-solid", window.scrollY > 24);
};
onScroll();
window.addEventListener("scroll", onScroll, { passive: true });

function releaseHeroFromHeader() {
  if (location.hash) return;
  const limit = (header?.getBoundingClientRect().height || 76) + 16;
  if (window.scrollY > 0 && window.scrollY <= limit) {
    window.scrollTo(0, 0);
    onScroll();
  }
}

window.addEventListener("pageshow", () => {
  releaseHeroFromHeader();
  requestAnimationFrame(releaseHeroFromHeader);
});
window.addEventListener("load", releaseHeroFromHeader);

const observer = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.16 }
);

document.querySelectorAll(".reveal").forEach((node) => observer.observe(node));

function isEnglish() {
  return document.documentElement.lang === "en";
}

function clampQty(value) {
  const number = Number.parseInt(value, 10);
  if (Number.isNaN(number)) return 0;
  return Math.min(24, Math.max(0, number));
}

function quantities() {
  return {
    riserva: clampQty(qtyInputs.riserva?.value),
    selezione: clampQty(qtyInputs.selezione?.value),
    latta: clampQty(qtyInputs.latta?.value),
  };
}

function formatEuro(amount) {
  return `€${amount}`;
}

function updateTotal() {
  const qty = quantities();
  const total = qty.riserva * prices.riserva + qty.selezione * prices.selezione + qty.latta * prices.latta;
  if (orderTotal) orderTotal.textContent = formatEuro(total);
  return total;
}

function orderSummary() {
  const qty = quantities();
  const name = document.querySelector("#order-name")?.value.trim() || "";
  const place = document.querySelector("#order-place")?.value.trim() || "";
  const notes = document.querySelector("#order-notes")?.value.trim() || "";
  const total = updateTotal();
  const lines = [];

  if (isEnglish()) {
    lines.push("Pre-order for Tenuta Don Lucio");
    if (qty.riserva) lines.push(`Riserva di Contrada 500 ml × ${qty.riserva} — €${qty.riserva * prices.riserva}`);
    if (qty.selezione) lines.push(`Selezione Valle d'Itria 750 ml × ${qty.selezione} — €${qty.selezione * prices.selezione}`);
    if (qty.latta) lines.push(`Bag-in-Box 5 L × ${qty.latta} — €${qty.latta * prices.latta}`);
    lines.push(`Total: €${total}`);
    lines.push(`Name: ${name}`);
    lines.push(`City and country: ${place}`);
    if (notes) lines.push(`Notes: ${notes}`);
  } else {
    lines.push("Pre-ordine Tenuta Don Lucio");
    if (qty.riserva) lines.push(`Riserva di Contrada 500 ml × ${qty.riserva} — €${qty.riserva * prices.riserva}`);
    if (qty.selezione) lines.push(`Selezione Valle d'Itria 750 ml × ${qty.selezione} — €${qty.selezione * prices.selezione}`);
    if (qty.latta) lines.push(`Bag-in-Box 5 L × ${qty.latta} — €${qty.latta * prices.latta}`);
    lines.push(`Totale: €${total}`);
    lines.push(`Nome: ${name}`);
    lines.push(`Città e paese: ${place}`);
    if (notes) lines.push(`Note: ${notes}`);
  }

  return lines.join("\n");
}

function whatsappUrl(includeText) {
  const base = `https://api.whatsapp.com/send?phone=${WHATSAPP_PHONE}`;
  if (!includeText) return base;
  return `${base}&text=${encodeURIComponent(orderSummary())}`;
}

function updateWhatsAppLinks() {
  const url = whatsappUrl(true);
  if (sendLink) sendLink.href = url;
}

function goToWhatsApp(event) {
  updateWhatsAppLinks();
  if (!validateOrder()) {
    event?.preventDefault();
    return false;
  }
  return true;
}

function showError(message) {
  if (!orderError) return;
  orderError.hidden = !message;
  orderError.textContent = message || "";
}

function validateOrder() {
  const qty = quantities();
  if (!qty.riserva && !qty.selezione && !qty.latta) {
    showError(document.querySelector("#msg-items")?.textContent || "");
    document.querySelector("#preorder-form")?.scrollIntoView({ block: "nearest" });
    return false;
  }
  const name = document.querySelector("#order-name")?.value.trim();
  const place = document.querySelector("#order-place")?.value.trim();
  if (!name || !place) {
    showError(document.querySelector("#msg-details")?.textContent || "");
    document.querySelector("#order-name")?.focus();
    document.querySelector("#preorder-form")?.scrollIntoView({ block: "nearest" });
    return false;
  }
  showError("");
  return true;
}

function openOrder(product) {
  if (!orderPanel) return;
  lastFocus = document.activeElement;
  const qty = quantities();
  if (product && qtyInputs[product] && clampQty(qtyInputs[product].value) === 0) {
    qtyInputs[product].value = "1";
  }
  updateTotal();
  updateWhatsAppLinks();
  if (orderStatus) orderStatus.hidden = true;
  showError("");
  orderPanel.hidden = false;
  pageScrollBeforeOrder = window.scrollY;
  const scroller = document.querySelector(".preorder-body");
  if (scroller) scroller.scrollTop = 0;
  document.querySelector(".site-header")?.setAttribute("inert", "");
  document.querySelector("main")?.setAttribute("inert", "");
  document.querySelector(".site-footer")?.setAttribute("inert", "");
  const panel = document.querySelector(".preorder-panel");
  panel?.setAttribute("tabindex", "-1");
  panel?.focus();
}

function closeOrder() {
  if (!orderPanel) return;
  orderPanel.hidden = true;
  document.querySelector(".site-header")?.removeAttribute("inert");
  document.querySelector("main")?.removeAttribute("inert");
  document.querySelector(".site-footer")?.removeAttribute("inert");
  if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
}

document.querySelectorAll("[data-preorder]").forEach((control) => {
  control.addEventListener("click", (event) => {
    event.preventDefault();
    openOrder(control.getAttribute("data-preorder"));
  });
});

document.querySelectorAll("[data-close-order]").forEach((control) => {
  control.addEventListener("click", closeOrder);
});

document.querySelectorAll("[data-qty]").forEach((button) => {
  button.addEventListener("click", () => {
    const key = button.getAttribute("data-qty");
    const input = qtyInputs[key];
    if (!input) return;
    input.value = String(clampQty(Number(input.value) + Number(button.getAttribute("data-step"))));
    showError("");
    updateTotal();
    updateWhatsAppLinks();
  });
});

Object.values(qtyInputs).forEach((input) => {
  input?.addEventListener("input", () => {
    input.value = String(clampQty(input.value));
    showError("");
    updateTotal();
    updateWhatsAppLinks();
  });
});

sendLink?.addEventListener("click", (event) => {
  goToWhatsApp(event);
});

orderForm?.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!validateOrder()) return;
  window.location.href = whatsappUrl(true);
});

copyButton?.addEventListener("click", async () => {
  if (!validateOrder()) return;
  const text = orderSummary();
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
  if (orderStatus) orderStatus.hidden = false;
});

document.addEventListener("keydown", (event) => {
  if (!orderPanel || orderPanel.hidden) return;
  if (event.key === "Escape") {
    closeOrder();
    return;
  }
  if (event.key !== "Tab") return;
  const focusable = [...orderPanel.querySelectorAll("button, input, textarea, a")].filter(
    (node) => !node.hasAttribute("disabled") && node.getClientRects().length > 0
  );
  if (!focusable.length) return;
  const first = focusable[0];
  const last = focusable[focusable.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
});

function orderReady() {
  const qty = quantities();
  const name = document.querySelector("#order-name")?.value.trim();
  const place = document.querySelector("#order-place")?.value.trim();
  return Boolean((qty.riserva || qty.selezione || qty.latta) && name && place);
}

["#order-name", "#order-place", "#order-notes"].forEach((selector) => {
  document.querySelector(selector)?.addEventListener("input", () => {
    if (orderReady()) showError("");
    updateWhatsAppLinks();
  });
});

function settleModalScroll() {
  const scroller = document.querySelector(".preorder-body");
  if (!scroller || !orderPanel || orderPanel.hidden) return;
  const top = scroller.scrollTop;
  scroller.style.overflowY = "hidden";
  void scroller.offsetHeight;
  scroller.style.overflowY = "auto";
  scroller.scrollTop = top;
  if (Math.abs(window.scrollY - pageScrollBeforeOrder) > 1) {
    window.scrollTo(0, pageScrollBeforeOrder);
  }
}

document.addEventListener(
  "wheel",
  (event) => {
    if (!orderPanel || orderPanel.hidden) return;
    if (event.target.closest(".preorder-body")) return;
    event.preventDefault();
  },
  { passive: false }
);

orderPanel?.querySelectorAll("input, textarea").forEach((field) => {
  field.addEventListener("blur", () => {
    window.setTimeout(settleModalScroll, 50);
  });
});

window.visualViewport?.addEventListener("resize", () => {
  if (!orderPanel || orderPanel.hidden) return;
  settleModalScroll();
});

if (IN_APP_WEBVIEW && webviewNote) webviewNote.hidden = false;

updateTotal();
updateWhatsAppLinks();
