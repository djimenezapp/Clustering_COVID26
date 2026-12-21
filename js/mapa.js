// Mapa municipal en canvas, sin librerías ni mosaicos externos.
const Mapa = (() => {
  let G = null;
  const cos = Math.cos(23.5 * Math.PI / 180);
  function preparar() {
    if (G) return G;
    const leer = polis => {
      const p = new Path2D(), c = [Infinity, Infinity, -Infinity, -Infinity];
      polis.forEach(an => an.forEach(a => {
        let x = 0, y = 0;
        for (let i = 0; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; const X = x / 1000 * cos, Y = -y / 1000; i ? p.lineTo(X, Y) : p.moveTo(X, Y); c[0] = Math.min(c[0], X); c[1] = Math.min(c[1], Y); c[2] = Math.max(c[2], X); c[3] = Math.max(c[3], Y); }
        p.closePath();
      }));
      return { p, c };
    };
    G = { mun: GEO.mun.map(leer), est: GEO.est.map(leer) };
    G.caja = [-117.3 * cos, -32.8, -86.6 * cos, -14.5];
    return G;
  }
  function crear(caja, { color, tip, alto = .62 }) {
    preparar();
    caja.classList.add("mapa");
    caja.innerHTML = '<canvas role="img" aria-label="Mapa de los municipios de México"></canvas><div class="tip"></div><div class="zoom"><button aria-label="Acercar">+</button><button aria-label="Alejar">−</button><button aria-label="Ver todo el país">⌂</button></div>';
    const cv = caja.firstChild, tp = caja.children[1], bot = caja.querySelectorAll("button"), cx = cv.getContext("2d");
    let W = 0, H = 0, k = 1, tx = 0, ty = 0, k0 = 1, pend = 0, marca = -1, vista = null;
    const encuadrar = b => { k = Math.min(W / (b[2] - b[0]), H / (b[3] - b[1])) * .96; tx = W / 2 - k * (b[0] + b[2]) / 2; ty = H / 2 - k * (b[1] + b[3]) / 2; };
    const pinta = () => {
      pend = 0; if (!W) return;
      const r = devicePixelRatio || 1, q = getComputedStyle(document.documentElement);
      cx.setTransform(r, 0, 0, r, 0, 0); cx.clearRect(0, 0, W, H); cx.setTransform(r * k, 0, 0, r * k, r * tx, r * ty);
      const osc = matchMedia("(prefers-color-scheme:dark)").matches && document.documentElement.dataset.theme !== "light" || document.documentElement.dataset.theme === "dark";
      G.mun.forEach((m, i) => { if (m.c[2] * k + tx < 0 || m.c[0] * k + tx > W || m.c[3] * k + ty < 0 || m.c[1] * k + ty > H) return; const f = color(i) || (osc ? "#25394a" : "#e1e6ea"); cx.fillStyle = f; cx.fill(m.p, "evenodd"); cx.lineWidth = .35 / k; cx.strokeStyle = k > k0 * 2.5 ? "rgba(255,255,255,.8)" : f; cx.stroke(m.p); });
      cx.lineWidth = .9 / k; cx.strokeStyle = osc ? "#cfe0ec" : "#12293d"; G.est.forEach(e => cx.stroke(e.p));
      if (marca >= 0) { cx.lineWidth = 3 / k; cx.strokeStyle = "#0f7a44"; cx.stroke(G.mun[marca].p); }
    };
    const pide = () => { if (!pend) pend = requestAnimationFrame(pinta); };
    const medir = () => { const w = caja.clientWidth; if (!w || w === W) return; const antes = W; W = w; H = Math.max(260, w * alto); cv.style.height = H + "px"; const r = devicePixelRatio || 1; cv.width = W * r; cv.height = H * r; if (!antes || k <= k0 * 1.01) { encuadrar(G.caja); k0 = k; if (!antes && vista) irA(...vista); } pide(); };
    const ro = new ResizeObserver(medir); ro.observe(caja);
    const acercar = (f, x = W / 2, y = H / 2) => { const n = Math.min(k0 * 60, Math.max(k0, k * f)); f = n / k; tx = x - (x - tx) * f; ty = y - (y - ty) * f; k = n; if (k === k0) encuadrar(G.caja); pide(); };
    bot[0].onclick = () => acercar(1.7); bot[1].onclick = () => acercar(1 / 1.7); bot[2].onclick = () => { marca = -1; vista = null; tp.style.display = "none"; encuadrar(G.caja); pide(); };
    const busca = (x, y) => { const X = (x - tx) / k, Y = (y - ty) / k; cx.setTransform(1, 0, 0, 1, 0, 0); return G.mun.findIndex(m => X >= m.c[0] && X <= m.c[2] && Y >= m.c[1] && Y <= m.c[3] && cx.isPointInPath(m.p, X, Y, "evenodd")); };
    const muestra = (i, x, y) => { if (i < 0) { tp.style.display = "none"; return; } tp.replaceChildren(...tip(i).map((t, j) => { const e = document.createElement(j ? "div" : "b"); e.textContent = t; return e; })); tp.style.display = "block"; tp.style.left = Math.max(0, Math.min(x + 14, W - tp.offsetWidth - 4)) + "px"; tp.style.top = Math.max(0, y + 14 + tp.offsetHeight > H ? y - tp.offsetHeight - 10 : y + 14) + "px"; };
    const dedos = new Map(); let dist = 0;
    const pos = e => { const b = cv.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
    cv.onpointerdown = e => { cv.setPointerCapture(e.pointerId); dedos.set(e.pointerId, pos(e)); dist = 0; };
    cv.onpointermove = e => {
      const p = pos(e), a = dedos.get(e.pointerId);
      if (!a) { muestra(busca(...p), ...p); return; }
      if (dedos.size === 1) { tx += p[0] - a[0]; ty += p[1] - a[1]; if (Math.hypot(p[0] - a[0], p[1] - a[1]) > 2) muestra(-1); }
      dedos.set(e.pointerId, p);
      if (dedos.size === 2) { const [u, v] = [...dedos.values()], d = Math.hypot(u[0] - v[0], u[1] - v[1]); if (dist) acercar(d / dist, (u[0] + v[0]) / 2, (u[1] + v[1]) / 2); dist = d; }
      pide();
    };
    cv.onpointerup = cv.onpointercancel = e => { const p = pos(e); dedos.delete(e.pointerId); dist = 0; if (e.pointerType !== "mouse") muestra(busca(...p), ...p); };
    cv.onpointerleave = () => { if (!dedos.size) muestra(-1); };
    cv.addEventListener("wheel", e => { if (!e.ctrlKey && k === k0 && e.deltaY > 0) return; e.preventDefault(); acercar(e.deltaY < 0 ? 1.2 : 1 / 1.2, ...pos(e)); }, { passive: false });
    const mo = new MutationObserver(pide); mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    const irA = (b, i) => { vista = [b, i]; if (!W) return; marca = i; const m = Math.max((b[2] - b[0]) * .1, .05); encuadrar([b[0] - m, b[1] - m, b[2] + m, b[3] + m]); if (i >= 0) { k = Math.min(k, k0 * 14); tx = W / 2 - k * (b[0] + b[2]) / 2; ty = H / 2 - k * (b[1] + b[3]) / 2; muestra(i, W / 2, H / 2); } pide(); };
    return { pintar: pide, municipio: i => irA(G.mun[i].c, i), estado: e => { const b = [Infinity, Infinity, -Infinity, -Infinity]; MUN.ent.forEach((v, i) => { if (v !== e) return; const c = G.mun[i].c; b[0] = Math.min(b[0], c[0]); b[1] = Math.min(b[1], c[1]); b[2] = Math.max(b[2], c[2]); b[3] = Math.max(b[3], c[3]); }); irA(b, -1); }, todo: () => bot[2].onclick() };
  }
  return { crear };
})();
