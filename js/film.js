(function () {
  const config = window.FILM_CONFIG || {};
  const stage = document.querySelector(".film-stage");
  const canvas = document.querySelector(".film-canvas");
  const poster = document.querySelector(".film-poster");
  const scenes = [...document.querySelectorAll(".film-copy .scene")];
  const shop = document.querySelector(".film-shop");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const phoneQuery = window.matchMedia("(max-width: 820px), (orientation: portrait)");

  const KEYS = config.keys || [
    [0.0, 0],
    [0.6, 2],
    [1.8, 29],
    [2.3, 31],
    [3.5, 59],
    [4.0, 62],
    [5.0, 89],
    [5.9, 89],
  ];

  const WINDOWS = config.windows || [
    { inn: -0.2, inTo: 0.0, outFrom: 0.92, outTo: 1.28 },
    { inn: 1.68, inTo: 1.96, outFrom: 2.38, outTo: 2.68 },
    { inn: 3.38, inTo: 3.66, outFrom: 4.08, outTo: 4.38 },
  ];

  const FOCUS = config.focus || [
    [0.0, 0.78],
    [1.8, 0.78],
    [2.3, 0.65],
    [3.5, 0.65],
    [4.0, 0.72],
    [5.0, 0.72],
    [5.9, 0.5],
  ];

  const DISSOLVE_FROM = config.dissolveFrom ?? 5;
  const DISSOLVE_TO = config.dissolveTo ?? 5.9;
  const SHOP_SCROLL = config.shopScroll ?? 5.55;

  let film = null;
  let s = 0;
  let currentFrame = 0;
  let lastTime = 0;

  function clamp(value, min, max) {
    return Math.min(max, Math.max(min, value));
  }

  function easeInOut(t) {
    return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  }

  function lerpTable(table, value) {
    if (value <= table[0][0]) return table[0][1];
    for (let i = 1; i < table.length; i += 1) {
      if (value <= table[i][0]) {
        const [s0, v0] = table[i - 1];
        const [s1, v1] = table[i];
        const t = easeInOut((value - s0) / (s1 - s0 || 1));
        return v0 + (v1 - v0) * t;
      }
    }
    return table[table.length - 1][1];
  }

  function windowOpacity(win, value) {
    if (value <= win.inn || value >= win.outTo) return 0;
    if (value < win.inTo) return easeInOut((value - win.inn) / (win.inTo - win.inn || 1));
    if (value > win.outFrom) return 1 - easeInOut((value - win.outFrom) / (win.outTo - win.outFrom || 1));
    return 1;
  }

  function dissolveAmount(value) {
    if (value <= DISSOLVE_FROM) return 0;
    if (value >= DISSOLVE_TO) return 1;
    return easeInOut((value - DISSOLVE_FROM) / (DISSOLVE_TO - DISSOLVE_FROM || 1));
  }

  function isPhone() {
    return phoneQuery.matches;
  }

  function viewSize() {
    const width = stage?.clientWidth || window.innerWidth;
    const height = stage?.clientHeight || window.innerHeight;
    return { width, height };
  }

  function filmRect(viewW, viewH, focus) {
    const srcW = film?.width || 1280;
    const srcH = film?.height || 720;
    const scale = Math.max(viewW / srcW, viewH / srcH);
    const w = srcW * scale;
    const h = srcH * scale;
    if (!isPhone()) {
      return { x: (viewW - w) / 2, y: (viewH - h) / 2, w, h };
    }
    const maxX = Math.max(0, w - viewW);
    const x = clamp(viewW / 2 - focus * w, -maxX, 0);
    const y = (viewH - h) / 2;
    return { x, y, w, h };
  }

  function resizeCanvas() {
    if (!canvas) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const { width, height } = viewSize();
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    canvas.style.width = width + "px";
    canvas.style.height = height + "px";
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function paint(value, frame) {
    if (!canvas || !film || !film.length) return;
    const ctx = canvas.getContext("2d");
    const { width: viewW, height: viewH } = viewSize();
    const focus = lerpTable(FOCUS, value);
    const dissolve = dissolveAmount(value);
    const rect = filmRect(viewW, viewH, focus);
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, viewW, viewH);
    ctx.fillStyle = "#1b1814";
    ctx.fillRect(0, 0, viewW, viewH);

    ctx.save();
    if (dissolve > 0) {
      ctx.filter = "blur(" + (dissolve * 16).toFixed(2) + "px)";
      ctx.globalAlpha = 1 - dissolve * 0.92;
    }
    const drew = film.draw(ctx, frame, rect);
    ctx.restore();

    if (poster && drew) poster.style.opacity = "0";
  }

  function paintUi(value) {
    scenes.forEach((scene, index) => {
      const opacity = windowOpacity(WINDOWS[index], value);
      scene.style.opacity = String(opacity);
      scene.classList.toggle("is-on", opacity > 0.55);
      scene.setAttribute("aria-hidden", opacity > 0.2 ? "false" : "true");
    });
    const dissolve = dissolveAmount(value);
    if (shop) {
      shop.style.opacity = String(dissolve);
      shop.style.background = "rgba(250, 247, 241," + (0.18 + dissolve * 0.82).toFixed(3) + ")";
      shop.classList.toggle("is-on", dissolve > 0.72);
      const cards = shop.querySelectorAll(".shop-card");
      cards.forEach((card, index) => {
        const local = clamp((dissolve - 0.08 - index * 0.04) / 0.38, 0, 1);
        card.style.opacity = String(local);
        card.style.filter = "blur(" + ((1 - local) * 10).toFixed(2) + "px)";
        card.style.transform = "translateY(" + ((1 - local) * 18).toFixed(2) + "px)";
      });
    }
    document.querySelector(".site-header")?.classList.toggle("is-paper", value > 0.04 || dissolve > 0.2);
    document.documentElement.style.setProperty("--film-focus", String(lerpTable(FOCUS, value)));
  }

  function scrollScreens() {
    const { height } = viewSize();
    return window.scrollY / Math.max(height, 1);
  }

  function tick(time) {
    const dt = lastTime ? time - lastTime : 16;
    lastTime = time;
    try {
      const goal = scrollScreens();
      if (reduceMotion) s = goal;
      else s += (goal - s) * (1 - Math.exp(-dt / 120));
      if (Math.abs(goal - s) < 0.0004) s = goal;
      const targetFrame = lerpTable(KEYS, s);
      currentFrame += (targetFrame - currentFrame) * 0.16;
      if (Math.abs(targetFrame - currentFrame) < 0.01) currentFrame = targetFrame;
      paint(s, currentFrame);
      paintUi(s);
    } catch (error) {
      console.error(error);
    }
    requestAnimationFrame(tick);
  }

  function scrollToShop(event) {
    event?.preventDefault();
    const fallback = document.documentElement.classList.contains("reduced-motion") || reduceMotion;
    if (fallback) {
      document.querySelector(".film-shop-static")?.scrollIntoView({ behavior: "auto", block: "start" });
      return;
    }
    const top = viewSize().height * SHOP_SCROLL;
    window.scrollTo({ top, behavior: "smooth" });
  }

  document.querySelectorAll("[data-scroll-shop]").forEach((node) => {
    node.addEventListener("click", scrollToShop);
  });

  if (poster && FOCUS[0]) {
    poster.style.objectPosition = (FOCUS[0][1] * 100).toFixed(1) + "% center";
  }

  if (reduceMotion) {
    document.documentElement.classList.add("reduced-motion");
    return;
  }

  resizeCanvas();
  window.addEventListener("resize", resizeCanvas);
  window.visualViewport?.addEventListener("resize", resizeCanvas);

  const root = document.documentElement.dataset.assetRoot || "../assets/riserva/";
  film = new window.ScrubFilm();
  film
    .load(root, isPhone(), () => {
      document.documentElement.classList.add("film-ready");
    })
    .catch((error) => {
      console.error(error);
      document.documentElement.classList.add("reduced-motion");
    });

  requestAnimationFrame(tick);
})();
