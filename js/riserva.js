(function () {
  const filmRoot = document.querySelector(".film");
  const canvas = document.querySelector(".film-canvas");
  const poster = document.querySelector(".film-poster");
  const scenes = [...document.querySelectorAll(".film-copy .scene")];
  const shop = document.querySelector(".film-shop");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const phoneQuery = window.matchMedia("(max-width: 820px), (orientation: portrait)");

  const KEYS = [
    [0.0, 0],
    [0.6, 8],
    [1.8, 120],
    [2.3, 126],
    [3.5, 241],
    [4.0, 250],
    [5.0, 362],
    [5.9, 362],
  ];

  const WINDOWS = [
    { inn: -0.2, inTo: 0.0, outFrom: 0.92, outTo: 1.28 },
    { inn: 1.68, inTo: 1.96, outFrom: 2.38, outTo: 2.68 },
    { inn: 3.38, inTo: 3.66, outFrom: 4.08, outTo: 4.38 },
  ];

  const FOCUS = [
    [0.0, 0.78],
    [1.8, 0.78],
    [2.3, 0.68],
    [3.5, 0.68],
    [4.0, 0.7],
    [5.0, 0.7],
    [5.9, 0.5],
  ];

  let lenis = null;
  let film = null;
  let s = 0;
  let lastTime = 0;
  let wall = { r: 231, g: 211, b: 174 };
  const sample = document.createElement("canvas");
  sample.width = 32;
  sample.height = 2;
  const sampleCtx = sample.getContext("2d", { willReadFrequently: true });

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
    if (value <= 5) return 0;
    if (value >= 5.9) return 1;
    return easeInOut((value - 5) / 0.9);
  }

  function isPhone() {
    return phoneQuery.matches;
  }

  function clipUrls() {
    const root = document.documentElement.dataset.assetRoot || "../assets/riserva/";
    if (isPhone()) {
      return [root + "clip-1-mobile.mp4", root + "clip-2-mobile.mp4", root + "clip-3-mobile.mp4"];
    }
    return [root + "clip-1.mp4", root + "clip-2.mp4", root + "clip-3.mp4"];
  }

  function filmRect(viewW, viewH, focus) {
    const srcW = film?.width || 1280;
    const srcH = film?.height || 720;
    if (!isPhone()) {
      const scale = Math.max(viewW / srcW, viewH / srcH);
      const w = srcW * scale;
      const h = srcH * scale;
      return { x: (viewW - w) / 2, y: (viewH - h) / 2, w, h };
    }
    const w = viewW;
    const h = viewW * (srcH / srcW);
    const y = viewH - h;
    return { x: 0, y, w, h, bandTop: y };
  }

  function sampleWall(bitmap) {
    if (!bitmap) return;
    sampleCtx.drawImage(bitmap, 0, 0, bitmap.width, 10, 0, 0, 32, 2);
    const data = sampleCtx.getImageData(0, 0, 32, 2).data;
    let r = 0;
    let g = 0;
    let b = 0;
    const count = data.length / 4;
    for (let i = 0; i < data.length; i += 4) {
      r += data[i];
      g += data[i + 1];
      b += data[i + 2];
    }
    wall = { r: Math.round(r / count), g: Math.round(g / count), b: Math.round(b / count) };
  }

  function resizeCanvas() {
    if (!canvas) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const width = window.innerWidth;
    const height = window.innerHeight;
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    canvas.style.width = width + "px";
    canvas.style.height = height + "px";
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function paint(value) {
    if (!canvas || !film || !film.length) return;
    const ctx = canvas.getContext("2d");
    const viewW = window.innerWidth;
    const viewH = window.innerHeight;
    const frame = lerpTable(KEYS, value);
    const focus = lerpTable(FOCUS, value);
    const dissolve = dissolveAmount(value);
    const rect = filmRect(viewW, viewH, focus);

    ctx.setTransform(Math.min(window.devicePixelRatio || 1, 2), 0, 0, Math.min(window.devicePixelRatio || 1, 2), 0, 0);
    ctx.clearRect(0, 0, viewW, viewH);

    if (isPhone()) {
      ctx.fillStyle = "rgb(" + wall.r + "," + wall.g + "," + wall.b + ")";
      ctx.fillRect(0, 0, viewW, viewH);
    } else {
      ctx.fillStyle = "#1b1814";
      ctx.fillRect(0, 0, viewW, viewH);
    }

    ctx.save();
    if (dissolve > 0) {
      ctx.filter = "blur(" + (dissolve * 16).toFixed(2) + "px)";
      ctx.globalAlpha = 1 - dissolve * 0.92;
    }
    const drew = film.draw(ctx, frame, rect);
    ctx.restore();

    const bitmap = film.currentBitmap();
    if (bitmap) {
      try { sampleWall(bitmap); } catch (error) { /* closed frame, keep last wall colour */ }
    }

    if (isPhone()) {
      const fadeTop = Math.max(0, (rect.bandTop || viewH * 0.4) - 72);
      const gradient = ctx.createLinearGradient(0, fadeTop, 0, (rect.bandTop || viewH * 0.4) + 36);
      gradient.addColorStop(0, "rgba(" + wall.r + "," + wall.g + "," + wall.b + ",1)");
      gradient.addColorStop(1, "rgba(" + wall.r + "," + wall.g + "," + wall.b + ",0)");
      ctx.fillStyle = gradient;
      ctx.fillRect(0, fadeTop, viewW, (rect.bandTop || viewH * 0.4) + 36 - fadeTop);
    }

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
  }

  function scrollScreens() {
    const y = lenis ? lenis.scroll : window.scrollY;
    return y / Math.max(window.innerHeight, 1);
  }

  function tick(time) {
    const dt = lastTime ? time - lastTime : 16;
    lastTime = time;
    try {
      if (lenis) lenis.raf(time);
      const goal = scrollScreens();
      if (reduceMotion) s = goal;
      else s += (goal - s) * (1 - Math.exp(-dt / 120));
      if (Math.abs(goal - s) < 0.0004) s = goal;
      paint(s);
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
    const top = window.innerHeight * 5.55;
    if (lenis) lenis.scrollTo(top, { duration: 1.25 });
    else window.scrollTo({ top, behavior: "smooth" });
  }

  document.querySelectorAll("[data-scroll-shop]").forEach((node) => {
    node.addEventListener("click", scrollToShop);
  });

  if (reduceMotion) {
    document.documentElement.classList.add("reduced-motion");
    return;
  }

  resizeCanvas();
  window.addEventListener("resize", resizeCanvas);

  if (window.Lenis) {
    lenis = new window.Lenis({ duration: 1.25, smoothWheel: true });
  }

  film = new window.ScrubFilm();
  film
    .load(clipUrls(), (index) => {
      if (index === 0) film.bitmap(0);
    })
    .then(() => {
      document.documentElement.classList.add("film-ready");
    })
    .catch((error) => {
      console.error(error);
      document.documentElement.classList.add("reduced-motion");
    });

  requestAnimationFrame(tick);
})();
