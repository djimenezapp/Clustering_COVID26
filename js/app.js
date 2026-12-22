{
const $ = id => document.getElementById(id), fmt = (v, d = 0) => v == null || !isFinite(v) ? "–" : v.toLocaleString("es-MX", { minimumFractionDigits: d, maximumFractionDigits: d });
const esc = t => String(t).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const VARS = ["Edad media", "Comorbilidades", "Severidad", "Alta severidad", "Defunción"];
const C9 = ["#fbe08f", "#fbc065", "#f79a50", "#ec7450", "#d5505a", "#b13768", "#862a70", "#5a1f69", "#2c1150"];
const colP = (p, k) => p ? C9[k < 2 ? 0 : Math.round((p - 1) * 8 / (k - 1))] : null;
const AZ = ["#d3e6f0", "#9ecae1", "#5da5cf", "#2874ad", "#0e3f73"];
const leer = (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } }, guardar = (k, v) => { try { localStorage.setItem(k, v); return true; } catch { return false; } };
const barras = (el, filas, { log, dec = 0, suf = "", col } = {}) => { const M = Math.max(...filas.map(f => f[1])), t = v => v <= 0 ? 0 : log ? Math.log10(v + 1) / Math.log10(M + 1) : v / M; $(el).innerHTML = filas.map(f => `<div class="bar"><span>${esc(f[0])}</span><div><i style="width:${(t(f[1]) * 70).toFixed(1)}%${f[3] || col ? ";background:" + (f[3] || col) : ""}"></i><em>${fmt(f[1], dec)}${suf}</em></div>${f[2] ? `<small>${esc(f[2])}</small>` : ""}</div>`).join(""); };
const segm = (id, ops, fn) => { $(id).innerHTML = ops.map((o, i) => `<button aria-pressed="${!i}" data-v="${o[0]}">${o[1]}</button>`).join(""); $(id).onclick = e => { const b = e.target.closest("button"); if (!b) return; [...$(id).children].forEach(x => x.setAttribute("aria-pressed", x === b)); fn(b.dataset.v); }; };
const calor = (cargas, cols, max = .9) => `<table class="calor"><tr><th></th>${cols.map(c => `<th>${c}</th>`).join("")}</tr>${cargas.map((r, i) => `<tr><th>PC${i + 1}</th>${r.map(v => { const a = Math.min(1, Math.abs(v) / max); return `<td style="background:${Math.abs(v) < .005 ? "#eef1f3" : v > 0 ? `rgb(${255 - 30 * a | 0},${250 - 130 * a | 0},${225 - 150 * a | 0})` : `rgb(${235 - 125 * a | 0},${244 - 70 * a | 0},${250 - 20 * a | 0})`}">${Math.abs(v) < .005 ? "0.00" : v.toFixed(2)}</td>`; }).join("")}</tr>`).join("")}</table>`;
const copiar = (t, el) => navigator.clipboard.writeText(t).then(() => { $(el).textContent = "Copiado"; }, () => { $(el).textContent = "El navegador no permitió copiar"; }).then(() => setTimeout(() => { $(el).textContent = ""; }, 3000));

// ---------- análisis del artículo ----------
const leyenda = (tabla, k) => tabla.map(t => `<button class="lg" aria-pressed="false"><i class="pt" style="background:${colP(t.p, k)}"></i>P${t.p}: ${fmt(t.mun)} mun.</button>`).join("");
const nombre = i => `${MUN.nom[i]}, ${MUN.ents[MUN.ent[i]]}`;
const tablaPerfiles = (el, T, k) => { $(el).innerHTML = `<thead><tr><th>Perfil</th><th>Municipios</th><th>Casos</th><th>Edad media</th><th>Comorbilidades</th><th>Severidad</th><th>Alta severidad (%)</th><th>Letalidad (%)</th></tr></thead><tbody>${T.map(t => `<tr><td><i class="pt" style="background:${colP(t.p, k)}"></i>P${t.p}</td><td>${fmt(t.mun)}</td><td>${fmt(t.casos)}</td><td>${fmt(t.medias[0], 1)}</td><td>${fmt(t.medias[1], 2)}</td><td>${fmt(t.medias[2], 2)}</td><td>${fmt(100 * t.medias[3], 1)}</td><td>${fmt(t.def, 1)}</td></tr>`).join("")}</tbody>`; };

// Clic en la leyenda: deja solo ese color en los mapas enlazados
const enlazar = (cajas, ver) => cajas.forEach(id => { $(id).addEventListener("click", e => { const b = e.target.closest(".lg"); if (!b) return; const on = b.getAttribute("aria-pressed") !== "true", c = b.firstElementChild.getAttribute("style").slice(11); cajas.forEach(q => [...$(q).children].forEach(x => x.setAttribute("aria-pressed", on && x.firstElementChild.getAttribute("style").slice(11) === c))); ver().forEach(m => m.filtrar(on ? c : null)); }); });
// ---------- dispersión ----------
const vigias = [];
function dispersion(id) {
  const cv = $(id); let D = null;
  const pinta = () => {
    const W = cv.clientWidth; if (!W || !D) return; const H = Math.min(460, W * .78), r = devicePixelRatio || 1, c = cv.getContext("2d"), q = getComputedStyle(document.body);
    cv.style.height = H + "px"; cv.width = W * r; cv.height = H * r; c.setTransform(r, 0, 0, r, 0, 0);
    let P = D.pts; const cota = j => { const v = P.map(p => p[j]).sort((a, b) => a - b), n = v.length; let a = D.zoom ? v[n * .005 | 0] : v[0], b = D.zoom ? v[Math.min(n - 1, n * .995 | 0)] : v[n - 1]; const m = (b - a || 1) * .06; return [a - m, b + m]; };
    const [x0, x1] = cota(0), [y0, y1] = cota(1), X = v => 46 + (v - x0) / (x1 - x0) * (W - 60), Y = v => H - 44 - (v - y0) / (y1 - y0) * (H - 58), tinta = q.color;
    c.font = "13px Segoe UI,system-ui,sans-serif"; c.fillStyle = tinta; c.strokeStyle = tinta; c.lineWidth = 1;
    const marcas = (a, b) => { const e = 10 ** Math.floor(Math.log10((b - a) / 4)), p = [1, 2, 5, 10].map(m => m * e).find(s => (b - a) / s <= 7), o = []; for (let v = Math.ceil(a / p) * p; v <= b; v += p) o.push(+v.toFixed(6)); return o; };
    c.globalAlpha = .18; marcas(x0, x1).forEach(v => { c.beginPath(); c.moveTo(X(v), 14); c.lineTo(X(v), H - 44); c.stroke(); }); marcas(y0, y1).forEach(v => { c.beginPath(); c.moveTo(46, Y(v)); c.lineTo(W - 14, Y(v)); c.stroke(); }); c.globalAlpha = 1;
    c.textAlign = "center"; marcas(x0, x1).forEach(v => c.fillText(v, X(v), H - 26)); c.fillText(`PC1 (${D.varz[0].toFixed(1)} %)`, W / 2, H - 6); c.textAlign = "right"; marcas(y0, y1).forEach(v => c.fillText(v, 40, Y(v) + 4)); c.save(); c.translate(11, H / 2); c.rotate(-Math.PI / 2); c.textAlign = "center"; c.fillText(`PC2 (${D.varz[1].toFixed(1)} %)`, 0, 0); c.restore();
    P.forEach((p, i) => { if (p[0] < x0 || p[0] > x1 || p[1] < y0 || p[1] > y1) return; c.beginPath(); c.arc(X(p[0]), Y(p[1]), D.grande?.has(i) ? 6 : 3.2, 0, 7); c.fillStyle = D.col(i); c.fill(); c.lineWidth = .7; c.globalAlpha = .5; c.strokeStyle = tinta; c.stroke(); c.globalAlpha = 1; });
  };
  const ro = new ResizeObserver(pinta); ro.observe(cv.parentElement); vigias.push(ro, pinta);
  return d => { D = d; pinta(); };
}
// ---------- inicio, datos y modelo ----------
const NAL = RES.nacional_2020_2022.filter(r => r[1] >= 30).map(r => ({ i: MUN.cve.indexOf(r[0]), casos: r[1], def: r[2], x: r.slice(3) })).filter(f => f.i >= 0), pcaN = Modelo.pca(NAL.map(f => f.x)), resN = Modelo.resumir(NAL, Modelo.kmedias(pcaN.puntos, 2).g, 2), porN = [], filN = []; NAL.forEach((f, j) => { porN[f.i] = resN.perfil[j]; filN[f.i] = f; });
const mapaI = Mapa.crear($("mapaInicio"), { color: i => colP(porN[i], 2), tip: i => porN[i] ? [nombre(i), `Perfil ${porN[i]} de 2`, `Casos: ${fmt(filN[i].casos)} · letalidad: ${fmt(100 * filN[i].x[4], 1)} %`, `Edad ${fmt(filN[i].x[0], 1)} · comorbilidades ${fmt(filN[i].x[1], 2)}`] : [nombre(i), "Menos de 30 casos confirmados o sin datos"] });
$("leyInicio").innerHTML = resN.tabla.map(t => `<button class="lg" aria-pressed="false"><i class="pt" style="background:${colP(t.p, 2)}"></i>P${t.p}: ${fmt(t.mun)} mun., letalidad ${fmt(t.def, 1)} %</button>`).join("");
barras("detIni", ANA.deteccion.map((q, i) => [["Menor", "Media baja", "Media alta", "Mayor"][i], q.letalidad]), { dec: 1, suf: " %", col: "var(--rojo)" }); barras("mortIni", ANA.deteccion.map((q, i) => [["Menor", "Media baja", "Media alta", "Mayor"][i], q.def_100k]));
barras("poblaciones", ART.poblaciones);
const verH = j => { j = +j; const v = NAL.map(f => f.x[j]), P = [2, .1, .05, .01, .025][j], por = j > 2 ? 100 : 1, d = j ? (j > 2 ? 1 : 2) : 0, g = {}; v.forEach(x => { const k = Math.floor(x / P + 1e-9); g[k] = (g[k] || 0) + 1; }); const K = Object.keys(g).map(Number), a = Math.min(...K), F = []; for (let k = a; k < a + 14; k++) F.push([`${fmt(k * P * por, d)} a ${fmt((k + 1) * P * por, d)}`, g[k] || 0]); const resto = K.filter(k => k >= a + 14).reduce((t, k) => t + g[k], 0); if (resto) F.push([`${fmt((a + 14) * P * por, d)} o más`, resto]); barras("hist", F); $("histN").textContent = `Media municipal ${fmt(pcaN.mu[j] * por, 2)}, desviación ${fmt(pcaN.de[j] * por, 2)}${j > 2 ? ", en porcentaje" : j ? "" : " años"}.`; };
segm("segHist", VARS.map((v, i) => [i, v]), verH); verH(0);
const verExp = (p, q, n) => { barras("prev", p, { dec: 1, suf: " %" }); barras("pares", q); barras("ncom", n.map((v, i) => [`${i}`, v]), { log: true }); }; verExp(ART.prev, ART.pares, ART.ncom);
$("dic").innerHTML = "<tr><th>Variable</th><th>Columnas de la DGE</th><th>Cálculo</th></tr>" + ART.dic.map(f => `<tr><td><b>${f[0]}</b></td><td>${f[1].replace(/, /g, ", <wbr>")}</td><td>${f[2]}</td></tr>`).join("");
$("cargas").innerHTML = calor(pcaN.cargas, VARS); barras("varianza", pcaN.varianza.map((v, i) => ["PC" + (i + 1), v]), { dec: 1, suf: " %" });
const COLK = ["K", "Silueta", "Davies–Bouldin", "Calinski–Harabasz", "Inercia", "Estabilidad"];
const tablaK = (el, F, m = 9) => { $(el).innerHTML = `<tr>${COLK.map(c => `<th>${c}</th>`).join("")}</tr>` + F.map(f => `<tr${f[0] === m ? ' style="font-weight:700"' : ""}><td>${f[0]}</td><td>${fmt(f[1], 3)}</td><td>${fmt(f[2], 3)}</td><td>${fmt(f[3])}</td><td>${fmt(f[4])}</td><td>${fmt(f[5], 2)}</td></tr>`).join(""); };

// ---------- modelo final: perfiles, detección y espacio ----------
const res3 = Modelo.resumir(NAL, Modelo.kmedias(pcaN.puntos, 3).g, 3), FIN = { 2: resN, 3: res3 }, dispA = dispersion("disp");
const verP = k => { k = +k; const T = FIN[k]; dispA({ pts: pcaN.puntos, varz: pcaN.varianza, col: j => colP(T.perfil[j], k), zoom: false }); $("dispL").innerHTML = leyenda(T.tabla, k).replace(/<button.*?>/g, "<span>").replace(/<\/button>/g, "</span>"); tablaPerfiles("perfiles", T.tabla, k); const h = T.tabla.map(t => { const F = NAL.filter((f, j) => T.perfil[j] === t.p && MUN.pob[f.i] > 0), s = q => F.reduce((a, f) => a + q(f), 0), pob = s(f => MUN.pob[f.i]); return [t.p, 1e5 * s(f => f.casos) / pob, 1e5 * s(f => f.def) / pob]; }); barras("detInc", h.map(x => ["P" + x[0], x[1], "", colP(x[0], k)])); barras("detMor", h.map(x => ["P" + x[0], x[2], "", colP(x[0], k)])); };
segm("segPerf", [[2, "Dos perfiles (principal)"], [3, "Tres perfiles (complementario)"]], verP); verP(2);
$("moran").innerHTML = "<tr><th>Variable</th><th>I de Moran</th><th>z</th></tr>" + ANA.moran.map(f => `<tr><td>${f[0]}</td><td>${fmt(f[1], 2)}</td><td>${fmt(f[2], 1)}</td></tr>`).join("");
$("tEnt").innerHTML = "<tr><th>Entidad</th><th>Municipios</th><th>En P2</th><th>% en P2</th><th>Alto–Alto</th><th>Bajo–Bajo</th></tr>" + ANA.entidades.map(f => `<tr><td>${f[0]}</td>${f.slice(1).map((v, i) => `<td>${fmt(v, i === 2 ? 1 : 0)}</td>`).join("")}</tr>`).join("");
const LIS = { HH: ["#b2182b", "Alto–Alto"], LL: ["#2166ac", "Bajo–Bajo"], HL: ["#f4a582", "Alto–Bajo"], LH: ["#92c5de", "Bajo–Alto"], NS: ["#efece2", "No significativo"], ISL: ["#efece2", "Sin vecinos"] }, lisa = []; ANA.lisa.split(" ").forEach((v, j) => { lisa[MUN.cve.indexOf(ANA.cve[j])] = v; });
const leyL = Object.entries(LIS).filter(e => e[0] !== "ISL").map(([k, [c, t]]) => `<button class="lg" aria-pressed="false"><i class="pt" style="background:${c}"></i>${t}: ${fmt(lisa.filter(x => x === k).length)}</button>`).join("");
const mapaL0 = Mapa.crear($("mapaLisa"), { color: i => lisa[i] ? LIS[lisa[i]][0] : null, tip: i => lisa[i] ? [nombre(i), `LISA de PC1: ${LIS[lisa[i]][1]}`] : [nombre(i), "Fuera del análisis"] }); $("leyLisa").innerHTML = leyL; enlazar(["leyLisa"], () => [mapaL0]); enlazar(["leyInicio"], () => [mapaI]);

// ---------- los cuatro algoritmos ----------
const ALGS = Object.entries(Modelo.ALGORITMOS);
const comparar = (P, F, k, m) => { const R = ALGS.map(([a, n]) => { const g = Modelo.agrupar(P, k, a, m); return { a, n, g, r: Modelo.resumir(F, g.g, k), i: Modelo.indices(P, g.g, k) }; }); R.forEach(x => { x.igual = 100 * x.r.perfil.filter((p, j) => p === R[0].r.perfil[j]).length / P.length; }); return R; };
const tablaCuatro = (id, R, k) => { $(id).innerHTML = `<tr><th>Algoritmo</th>${Array.from({ length: k }, (_, p) => `<th>P${p + 1}: municipios (letalidad)</th>`).join("")}<th>Silueta</th><th>Davies–Bouldin</th><th>Coincidencia</th></tr>` + R.map(x => `<tr><td><b>${x.n}</b></td>${Array.from({ length: k }, (_, p) => { const t = x.r.tabla[p]; return `<td>${t ? `${fmt(t.mun)} (${fmt(t.def, 1)} %)` : "–"}</td>`; }).join("")}<td>${fmt(x.i.silueta, 3)}</td><td>${fmt(x.i.db, 3)}</td><td>${fmt(x.igual, 1)} %</td></tr>`).join(""); };
tablaCuatro("cuatro", comparar(pcaN.puntos, NAL, 2, 2), 2);

// ---------- elegir K ----------
const IND = {
  km: [["silueta", "Silueta", 1, 3], ["davies_bouldin", "Davies–Bouldin", -1, 3], ["calinski_harabasz", "Calinski–Harabasz", 1, 0], ["brecha", "Brecha (gap)", 1, 3], ["jaccard_minimo", "Jaccard mínimo", 1, 2]],
  fcm: [["xie_beni", "Xie–Beni", -1, 3], ["silueta_difusa", "Silueta difusa", 1, 3], ["coef_particion_mod", "Coef. de partición modificado", 1, 3], ["coef_particion", "Coef. de partición (FPC)", 1, 3], ["entropia_particion", "Entropía de partición", -1, 3], ["jaccard_minimo", "Jaccard mínimo", 1, 2]] };
const mejorDe = (F, c, s) => F.filter(f => f[c] != null).reduce((a, b) => s * b[c] > s * a[c] ? b : a);
function linea(id, F, x, c, sg, d) {
  const cv = $(id), W = cv.clientWidth; if (!W) return; F = F.filter(f => f[c] != null); const H = Math.min(320, W * .6), r = devicePixelRatio || 1, g = cv.getContext("2d"), v = F.map(f => f[c]), a = Math.min(...v), b = Math.max(...v), e = (b - a) * .18 || 1, op = mejorDe(F, c, sg), t = getComputedStyle(document.body).color;
  cv.style.height = H + "px"; cv.width = W * r; cv.height = H * r; g.setTransform(r, 0, 0, r, 0, 0); const X = i => 28 + i * (W - 56) / (F.length - 1), Y = y => H - 40 - (y - a + e * .4) / (b - a + e * 1.6) * (H - 60);
  g.strokeStyle = "#2f7fb0"; g.lineWidth = 3; g.beginPath(); v.forEach((y, i) => g[i ? "lineTo" : "moveTo"](X(i), Y(y))); g.stroke(); g.textAlign = "center";
  F.forEach((f, i) => { const o = f === op; g.fillStyle = o ? "#0f9a55" : "#2f7fb0"; g.beginPath(); g.arc(X(i), Y(v[i]), o ? 9 : 5, 0, 7); g.fill(); g.fillStyle = t; g.font = (o ? "700 " : "") + (W < 420 ? 11 : 13) + "px Segoe UI,system-ui,sans-serif"; g.fillText(fmt(v[i], d > 2 ? 2 : d), X(i), Y(v[i]) - 14); g.fillText(f[x], X(i), H - 10); });
}
[["km", "gKm", "segKm", "nKm", "tKm", "k", "K"], ["fcm", "gFz", "segFz", "nFz", "tFz", "c", "c"]].forEach(([a, cv, seg, nota, tab, x, L]) => {
  let j = 0; const F = SELK[a], pinta = () => { const [c, n, s, d] = IND[a][j]; linea(cv, F, x, c, s, d); $(nota).textContent = `${n}: es mejor el valor más ${s > 0 ? "alto" : "bajo"}. En verde, el óptimo: ${L} = ${mejorDe(F, c, s)[x]}.`; };
  segm(seg, IND[a].map((q, i) => [i, q[1]]), v => { j = +v; pinta(); }); const ro = new ResizeObserver(pinta); ro.observe($(cv).parentElement); vigias.push(ro, pinta);
  const C = [...IND[a], a === "km" ? ["grupo_menor", "Municipios en el grupo menor", 0, 0] : ["ambiguos_pct", "Ambiguos (%)", 0, 1]], G = F.filter(f => f[x] > 1);
  $(tab).innerHTML = `<tr><th>${L}</th>${C.map(q => `<th>${q[1]}</th>`).join("")}</tr>` + G.map(f => `<tr><td>${f[x]}</td>${C.map(q => `<td${q[2] && mejorDe(G, q[0], q[2]) === f ? ' style="font-weight:700;color:var(--verde)"' : ""}>${fmt(f[q[0]], q[3])}</td>`).join("")}</tr>`).join("");
});
$("tSens").innerHTML = "<tr><th>Mínimo de casos</th><th>Variables</th><th>Municipios</th><th>Silueta</th><th>Davies–Bouldin</th><th>Calinski–Harabasz</th><th>Silueta difusa</th><th>Xie–Beni</th><th>Coef. modificado</th></tr>" + SELK.sens.map(f => `<tr>${Object.values(f).map((v, i) => `<td>${i === 2 ? fmt(v) : esc(v)}</td>`).join("")}</tr>`).join("");

{ const B = SELK.bench, al = [...new Set(B.map(f => f.algoritmo))], I = [["silueta", "Silueta", 1, 3], ["davies_bouldin", "Davies–Bouldin", -1, 3], ["calinski_harabasz", "Calinski–Harabasz", 1, 0], ["estabilidad_ari", "Estabilidad entre arranques", 1, 2]]; let j = 0;
  $("cuatroK").innerHTML = al.map((a, i) => `<div><h3>${a}</h3><canvas id="k4-${i}"></canvas></div>`).join("");
  const pinta = () => al.forEach((a, i) => { const [c, , s, d] = I[j]; linea("k4-" + i, B.filter(f => f.algoritmo === a), "k", c, s, d); });
  segm("segCuatro", I.map((q, i) => [i, q[1]]), v => { j = +v; pinta(); }); const ro = new ResizeObserver(pinta); ro.observe($("cuatroK")); vigias.push(ro, pinta); }

// ---------- benchmark ----------
{ const B = SELK.bench, ks = [...new Set(B.map(f => f.k))], al = [...new Set(B.map(f => f.algoritmo))];
  $("bK").innerHTML = ks.map(k => `<option>${k}</option>`).join("");
  const C = [["silueta", "Silueta", 3], ["davies_bouldin", "Davies–Bouldin", 3], ["calinski_harabasz", "Calinski–Harabasz", 0], ["inercia_mejor", "Inercia, mejor", 1], ["inercia_media", "Inercia, media", 1], ["inercia_peor", "Inercia, peor", 1], ["iteraciones", "Iteraciones", 0], ["grupo_menor", "Grupo menor", 0]];
  const ver = () => { const F = B.filter(f => f.k === +$("bK").value), b = (id, c, o) => barras(id, F.map(f => [f.algoritmo, f[c], "", f.algoritmo === "Fuzzy C-means" ? "var(--verde)" : ""]), o); b("bOpt", "llega_al_optimo_pct", { suf: " %", dec: 1 }); b("bEst", "estabilidad_ari", { dec: 2 }); b("bT", "tiempo_ms", { suf: " ms", dec: 1 });
    $("bTab").innerHTML = `<tr><th>Algoritmo</th>${C.map(c => `<th>${c[1]}</th>`).join("")}</tr>` + F.map(f => `<tr><td>${f.algoritmo}</td>${C.map(c => `<td>${fmt(f[c[0]], c[2])}</td>`).join("")}</tr>`).join(""); };
  $("bK").onchange = ver; ver();
  $("bSil").innerHTML = `<tr><th>K</th>${al.map(a => `<th>${a}</th>`).join("")}</tr>` + ks.map(k => `<tr><td>${k}</td>${al.map(a => { const v = B.filter(f => f.algoritmo === a), x = v.find(f => f.k === k).silueta; return `<td${x === Math.max(...v.map(f => f.silueta)) ? ' style="font-weight:700;color:var(--verde)"' : ""}>${fmt(x, 3)}</td>`; }).join("")}</tr>`).join(""); }

// ---------- mapa ----------
let capa = "km", lab = null, mk = 2, M4 = null;
const cacheK = {}, corte = (v, c) => c.findIndex(x => v < x) < 0 ? c.length : c.findIndex(x => v < x), CU = [.3, .5, .7, .9], CC = [30, 100, 1000, 10000], CI = [500, 1000, 2500, 5000], inc = f => MUN.pob[f.i] > 0 ? 1e5 * f.casos / MUN.pob[f.i] : null;
// Los cuatro algoritmos para un número de grupos: perfil por municipio, pertenencia difusa y acuerdo
const cuatroK = k => cacheK[k] ||= (() => { const R = comparar(pcaN.puntos, NAL, k, 2), o = { k, u: [], dif: [], R: {} }; R.forEach(x => { const por = []; NAL.forEach((f, j) => { por[f.i] = x.r.perfil[j]; }); o.R[x.a] = { n: x.n, por, tabla: x.r.tabla }; }); const fz = R.find(x => x.a === "fcm"); NAL.forEach((f, j) => { o.u[f.i] = fz.g.max[j]; o.dif[f.i] = new Set(R.map(x => x.r.perfil[j])).size > 1 ? 2 : 1; }); return o; })();
const CD = { 1: "#c9d6df", 2: "#d8343c" };
const tipLab = i => lab && lab.por[i] ? [nombre(i), `Perfil ${lab.por[i]} de ${lab.k} · pertenencia ${lab.u[i].toFixed(2)}`, `Casos: ${fmt(lab.fila[i].casos)} · defunciones: ${fmt(lab.fila[i].def)}`, `Edad ${fmt(lab.fila[i].x[0], 1)} · comorbilidades ${fmt(lab.fila[i].x[1], 2)}`] : [nombre(i), "Fuera del análisis (pocos casos o sin datos)"];
const porAnio = i => { const a = ANIOS[MUN.cve[i]]; return a ? [`Perfil por año: ${[...a[0]].map((p, j) => `${2020 + j} ${+p ? "P" + p : "sin datos suficientes"}`).join(" · ")}`, `Conserva su perfil en ${a[3]} % de las réplicas`, ...(a[1] ? [`Registros evaluados por 100 mil habitantes: ${fmt(a[1])}`] : [])] : []; };
const tip4 = i => filN[i] ? [nombre(i), ALGS.map(([v, n]) => `${n}: P${M4.R[v].por[i]}`).join(" · "), `Pertenencia difusa: ${M4.u[i].toFixed(2)}`, `Casos: ${fmt(filN[i].casos)} · letalidad: ${fmt(100 * filN[i].x[4], 1)} %`, `Casos por 100 mil habitantes: ${fmt(inc(filN[i]))}`, `Edad ${fmt(filN[i].x[0], 1)} · comorbilidades ${fmt(filN[i].x[1], 2)}`, ...porAnio(i)] : [nombre(i), "Menos de 30 casos confirmados o sin datos"];
const CP = ["#0b3c5d", "#3d7ea6", "#a9cfe0", "#f2b98a", "#cf5c36", "#7a1f1f"], CPB = [-2, -1, 0, 1, 2], CPT = ["Menos de −2", "−2 a −1", "−1 a 0", "0 a 1", "1 a 2", "2 o más"], vpc = i => { const a = ANIOS[MUN.cve[i]]; return a ? a[2][+capa[3]] : null; };
const CB = ["#7a1f1f", "#e08a4f", "#e3c96f", "#9cc3d5", "#1f5f86"], CBB = [60, 80, 95, 99], CBT = ["Menos de 60 %", "60 a 79 %", "80 a 94 %", "95 a 98 %", "99 % o más"], vbo = i => { const a = ANIOS[MUN.cve[i]]; return a ? a[3] : null; };
const colorG = i => capa === "boot" ? vbo(i) == null ? null : CB[corte(vbo(i), CBB)] : capa.startsWith("pc1") ? vpc(i) == null ? null : CP[corte(vpc(i), CPB)] : capa === "lab" ? lab && colP(lab.por[i], lab.k) : capa === "lisa" ? lisa[i] ? LIS[lisa[i]][0] : null : !filN[i] ? null : capa === "u" ? AZ[corte(M4.u[i], CU)] : capa === "inc" ? inc(filN[i]) == null ? null : AZ[corte(inc(filN[i]), CI)] : capa === "casos" ? AZ[corte(filN[i].casos, CC)] : capa === "dif" ? CD[M4.dif[i]] : colP(M4.R[capa].por[i], mk);
$("mapaK").innerHTML = [2, 3, 4, 5, 6, 7, 8, 9].map(k => `<option>${k}</option>`).join("");
$("capa").innerHTML = `<optgroup label="Capas">${ALGS.map(([v, n]) => `<option value="${v}">${n}</option>`).join("")}<option value="pc10">Gradiente de severidad (PC1), 2020–2022</option><option value="pc11">Gradiente de severidad (PC1), 2020</option><option value="pc12">Gradiente de severidad (PC1), 2021</option><option value="pc13">Gradiente de severidad (PC1), 2022</option><option value="boot">Seguridad del perfil (bootstrap de pacientes)</option><option value="dif">Municipios donde no coinciden</option><option value="u">Fuerza de pertenencia (Fuzzy C-means)</option><option value="lisa">Agrupamientos locales (LISA)</option><option value="inc">Casos por 100 mil habitantes</option><option value="casos">Casos confirmados</option></optgroup>`;
$("mapas4").innerHTML = ALGS.map(([v, n]) => `<div><h3>${n}</h3><div id="m4-${v}"></div><div class="ley" id="l4-${v}"></div></div>`).join("");
M4 = cuatroK(mk);
const mapas = ALGS.map(([v]) => Mapa.crear($("m4-" + v), { color: i => colP(M4.R[v].por[i], mk), tip: tip4, alto: .64 }));
const mapaG = Mapa.crear($("mapaG"), { color: colorG, tip: i => capa === "lab" ? tipLab(i) : tip4(i), alto: .6 });
mapas.forEach(m => { m.alElegir = i => mapas.forEach(q => q !== m && q.elegir(i)); }); enlazar(ALGS.map(([v]) => "l4-" + v), () => mapas); enlazar(["leyG"], () => [mapaG]); enlazar(["labL"], () => [mapaL]);
const todos = [...mapas, mapaG], ley4 = t => t.map(x => `<button class="lg" aria-pressed="false"><i class="pt" style="background:${colP(x.p, mk)}"></i>P${x.p}: ${fmt(x.mun)} mun., letalidad ${fmt(x.def, 1)} %</button>`).join("");
function verCapa() {
  mapaG.filtrar(null); mapaG.pintar(); const rangos = (t, f) => { const n = {}; NAL.forEach(x => { const c = f(x); n[c] = (n[c] || 0) + 1; }); return t.map((x, j) => n[j] ? `<button class="lg" aria-pressed="false"><i class="pt" style="background:${AZ[j]}"></i>${x}: ${fmt(n[j])}</button>` : "").join(""); }, d = M4.dif.filter(x => x === 2).length;
  $("titG").textContent = `Mapa en detalle: ${$("capa").selectedOptions[0].textContent}`;
  $("leyG").innerHTML = capa === "boot" ? CBT.map((t, j) => `<span><i class="pt" style="background:${CB[j]}"></i>${t}: ${fmt(NAL.filter(x => vbo(x.i) != null && corte(vbo(x.i), CBB) === j).length)}</span>`).join("") : capa.startsWith("pc1") ? CPT.map((t, j) => `<span><i class="pt" style="background:${CP[j]}"></i>${t}: ${fmt(NAL.filter(x => vpc(x.i) != null && corte(vpc(x.i), CPB) === j).length)}</span>`).join("") : capa === "u" ? rangos(["Menos de 0.3", "0.3 a 0.5", "0.5 a 0.7", "0.7 a 0.9", "0.9 o más"], x => corte(M4.u[x.i], CU)) : capa === "casos" ? rangos(["Menos de 30", "30 a 99", "100 a 999", "1,000 a 9,999", "10,000 o más"], x => corte(x.casos, CC)) : capa === "dif" ? `<button class="lg" aria-pressed="false"><i class="pt" style="background:${CD[1]}"></i>Los cuatro coinciden: ${fmt(NAL.length - d)}</button><button class="lg" aria-pressed="false"><i class="pt" style="background:${CD[2]}"></i>Al menos uno difiere: ${fmt(d)}</button>` : capa === "lab" ? leyenda(lab.tabla, lab.k) : capa === "lisa" ? leyL : capa === "inc" ? rangos(["Menos de 500", "500 a 999", "1,000 a 2,499", "2,500 a 4,999", "5,000 o más"], x => inc(x) == null ? -1 : corte(inc(x), CI)) : ley4(M4.R[capa].tabla);
}
function verEnt() {
  const s = $("entidad").value, e = s === "" ? -1 : +s; $("titEnt").textContent = `Municipios por perfil en ${e < 0 ? "todo el país" : MUN.ents[e]}`;
  $("porEnt").innerHTML = `<tr><th>Algoritmo</th>${Array.from({ length: mk }, (_, p) => `<th><i class="pt" style="background:${colP(p + 1, mk)}"></i>P${p + 1}</th>`).join("")}</tr>` + ALGS.map(([v, n]) => { const c = new Array(mk).fill(0); NAL.forEach(f => { if (e < 0 || MUN.ent[f.i] === e) c[M4.R[v].por[f.i] - 1]++; }); return `<tr><td>${n}</td>${c.map(x => `<td>${fmt(x)}</td>`).join("")}</tr>`; }).join("");
}
function verK() {
  M4 = cuatroK(mk); mapas.forEach(m => { m.filtrar(null); m.pintar(); }); ALGS.forEach(([v]) => { $("l4-" + v).innerHTML = ley4(M4.R[v].tabla); });
  const d = M4.dif.filter(x => x === 2).length; $("mapaR").textContent = `Con ${mk} grupos, los cuatro algoritmos dan el mismo perfil en ${fmt(NAL.length - d)} de ${fmt(NAL.length)} municipios (${fmt(100 * (1 - d / NAL.length), 1)} %).`; verCapa(); verEnt();
}
$("entidad").innerHTML += MUN.ents.map((e, i) => [e, i]).sort((a, b) => a[0].localeCompare(b[0], "es")).map(([e, i]) => `<option value="${i}">${esc(e)}</option>`).join("");
$("munis").innerHTML = MUN.nom.map((_, i) => `<option value="${esc(nombre(i))}">`).join("");
const indNom = new Map(MUN.nom.map((_, i) => [nombre(i).toLowerCase(), i]));
$("mapaK").onchange = e => { mk = +e.target.value; $("mapaR").textContent = "Calculando…"; setTimeout(verK, 40); };
$("capa").onchange = e => { capa = e.target.value; verCapa(); };
$("entidad").onchange = e => { const v = e.target.value; todos.forEach(m => v === "" ? m.todo() : m.estado(+v)); verEnt(); };
$("busca").oninput = e => { const i = indNom.get(e.target.value.trim().toLowerCase()); if (i !== undefined) todos.forEach(m => m.municipio(i)); };
verK();

// ---------- laboratorio ----------
const porCve = new Map(MUN.cve.map((c, i) => [c, i])); let r1 = null;
const filasRes = d => RES[d].map(r => ({ i: porCve.get(r[0]), casos: r[1], def: r[2], x: r.slice(3) })).filter(f => f.i !== undefined);
const FUENTES = { r: () => r1 };
function csv(t) {
  t = t.replace(/^\uFEFF/, ""); const c1 = t.slice(0, t.indexOf("\n") < 0 ? undefined : t.indexOf("\n")), sep = [",", ";", "\t"].sort((a, b) => c1.split(b).length - c1.split(a).length)[0], F = []; let f = [], v = "", q = false;
  for (let i = 0; i <= t.length; i++) { const c = t[i]; if (q) { if (c === undefined) q = false; else if (c === '"') { if (t[i + 1] === '"') { v += '"'; i++; } else q = false; continue; } else { v += c; continue; } } if (c === '"') q = true; else if (c === sep || c === "\n" || c === undefined) { f.push(v.trim()); v = ""; if (c !== sep) { if (f.some(x => x)) F.push(f); f = []; } } else v += c; }
  const h = F.shift()?.map(x => x.toLowerCase()) || []; return { h, filas: F.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]]))) };
}
const NEC = ["cvegeo", "total_casos", "total_defunciones", "edad_media", "n_comorb_media", "severidad_media", "p_alta_severidad", "p_defuncion"];
function cargar(nom, txt) {
  const { h, filas } = csv(txt), tiene = (...k) => k.every(x => h.includes(x)), num = v => { const n = Number(v); if (v === "" || v == null || !isFinite(n)) throw Error(`hay un valor no numérico («${v ?? ""}»); usa punto decimal`); return n; };
  if (!filas.length) throw Error("está vacío o no tiene encabezados");
  if (tiene("cvegeo", "edad_media")) {
    const falta = NEC.filter(k => !h.includes(k)); if (falta.length) throw Error("faltan las columnas " + falta.join(", "));
    const vis = new Set(); let fuera = 0; const R = []; filas.forEach(f => { const c = f.cvegeo.padStart(5, "0"), i = porCve.get(c); if (i === undefined) { fuera++; return; } if (vis.has(i)) throw Error(`el municipio ${c} está repetido`); vis.add(i); R.push({ i, casos: num(f.total_casos), def: num(f.total_defunciones), x: NEC.slice(3).map(k => num(f[k])) }); });
    if (R.length < 10) throw Error("tiene menos de 10 municipios reconocibles"); r1 = R; if (!$("labF").querySelector("[value=r]")) $("labF").add(new Option("Tu archivo r1", "r")); $("labF").value = "r";
    const ent = R.every(r => r.x.every(v => Number.isInteger(v))); return `r1: ${fmt(R.length)} municipios y ${fmt(R.reduce((s, r) => s + r.casos, 0))} casos${fuera ? `; ${fuera} claves sin contorno en el mapa` : ""}${ent ? ". Atención: todos los promedios son enteros, siguen truncados" : ""}`;
  }
  if (tiene("poblacion", "n")) {
    const cols = h.filter(k => filas.some(f => f[k])); $("r0t").innerHTML = `<tr>${cols.map(c => `<th>${esc(c)}</th>`).join("")}</tr>` + filas.map(f => `<tr>${cols.map((c, j) => `<td>${j ? fmt(num(f[c]), c === "n" || c.startsWith("n_") ? 0 : 2) : esc(f[c])}</td>`).join("")}</tr>`).join("");
    $("labR0").hidden = false; return `r0: ${filas.length} poblaciones`;
  }
  if (tiene("dia", "hta", "n")) {
    const K = ["hta", "dia", "obes", "tabaco", "asma", "cardio", "renal", "epoc", "inmu"], N = ["Hipertensión", "Diabetes", "Obesidad", "Tabaquismo", "Asma", "Cardiovascular", "Renal", "EPOC", "Inmunosupresión"], nc = new Array(10).fill(0), pv = K.map(() => 0), pr = {}; let T = 0;
    filas.forEach(f => { const n = num(f.n), s = K.map((k, j) => num(f[k]) ? j : -1).filter(j => j >= 0); T += n; nc[s.length] += n; s.forEach((a, x) => { pv[a] += n; s.slice(x + 1).forEach(b => { const q = N[a] + " + " + N[b].toLowerCase(); pr[q] = (pr[q] || 0) + n; }); }); });
    verExp(pv.map((v, j) => [N[j], 100 * v / T]).sort((a, b) => b[1] - a[1]), Object.entries(pr).sort((a, b) => b[1] - a[1]).slice(0, 10), nc); $("notaExp").textContent = `Calculado con tu archivo r3: ${fmt(T)} casos confirmados.`; return `r3: ${fmt(T)} casos; la sección Datos ya usa estas prevalencias`;
  }
  if (tiene("variable", "valor", "n")) {
    const m = {}; filas.forEach(f => { const v = num(f.valor), n = num(f.n), o = m[f.variable] ||= [0, 0]; o[0] += n; o[1] += v * n; }); return "r2: medias por paciente: " + [["edad", "edad"], ["n_comorb", "comorbilidades"], ["severidad", "severidad"]].filter(k => m[k[0]]).map(([k, t]) => `${t} ${fmt(m[k][1] / m[k][0], 2)}`).join(", ");
  }
  throw Error("no reconozco sus columnas como r0, r1, r2 o r3");
}
async function recibir(fs) { const m = []; for (const f of fs) { try { m.push("✓ " + cargar(f.name, await f.text())); } catch (e) { m.push(`✗ ${f.name}: ${e.message}`); } } $("estadoCsv").replaceChildren(...m.map(t => { const d = document.createElement("div"); d.textContent = t; return d; })); if (m.some(t => t.startsWith("✓ r1"))) calcular(); }
$("archivos").onchange = e => { recibir([...e.target.files]); e.target.value = ""; };
$("suelta").ondragover = e => e.preventDefault(); $("suelta").ondrop = e => { e.preventDefault(); recibir([...e.dataTransfer.files]); };

Object.keys(RES).sort().reverse().forEach(d => { const F = filasRes(d); FUENTES[d] = () => F; $("labF").prepend(new Option(`${d.startsWith("nacional") ? "Nacional" : "Oaxaca"} ${d.split("_").slice(1).join("–")}`, d)); }); $("labF").selectedIndex = 0;
$("labA").innerHTML = ALGS.map(([v, n]) => `<option value="${v}">${n}</option>`).join("");
const dispL = dispersion("labD"); let mapaL = null;
const entre = (id, a, b) => { const v = Math.min(b, Math.max(a, +$(id).value || a)); $(id).value = v; return v; };
function preparar() {
  const min = entre("labMin", 1, 100000), F = FUENTES[$("labF").value]().filter(f => f.casos >= min); if (F.length < 30) throw Error(`Solo quedan ${F.length} municipios; baja el mínimo de casos.`);
  return { F, min, A: Modelo.pca(F.map(f => f.x)) };
}
const ocupado = (t, fn) => { $("labE").textContent = t; $("labVa").disabled = $("labKs").disabled = true; setTimeout(() => { try { fn(); $("labE").textContent = ""; } catch (e) { $("labE").textContent = e.message; } $("labVa").disabled = $("labKs").disabled = false; }, 40); };
function calcular() { ocupado("Calculando…", () => {
  const { F, min, A } = preparar(), k = Math.round(entre("labK", 2, 12)), m = entre("labM", 1.1, 5), alg = $("labA").value, km = Modelo.agrupar(A.puntos, k, alg, m), R = Modelo.resumir(F, km.g, k), I = Modelo.indices(A.puntos, km.g, k), fz = Modelo.fcm(A.puntos, k, m), est = Modelo.estabilidad(A.puntos, k, 6, alg, m), q = fz.max.slice().sort((a, b) => a - b), med = q[q.length >> 1];
  lab = { k, tabla: R.tabla, por: new Array(MUN.cve.length).fill(0), u: [], fila: {} }; F.forEach((f, j) => { lab.por[f.i] = R.perfil[j]; lab.u[f.i] = fz.max[j]; lab.fila[f.i] = f; });
  $("labR").hidden = false; tablaCuatro("lab4", comparar(A.puntos, F, k, m), k); $("labPt").textContent = `Perfiles con ${Modelo.ALGORITMOS[alg]}`; $("labT").textContent = `${Modelo.ALGORITMOS[alg]}: ${k} perfiles con ${fmt(F.length)} municipios de al menos ${fmt(min)} ${min === 1 ? "caso" : "casos"}`;
  $("labKpi").innerHTML = [[(A.varianza[0] + A.varianza[1]).toFixed(1) + " %", "varianza de PC1 + PC2"], [I.silueta.toFixed(2), "silueta"], [I.db.toFixed(2), "Davies–Bouldin"], [est.toFixed(2), "estabilidad", est < .8], [fz.fpc.toFixed(2), "coeficiente de partición (FPC)"], [med.toFixed(2), "pertenencia mediana"], [Math.min(...R.tabla.map(t => t.mun)), "municipios en el perfil más chico", Math.min(...R.tabla.map(t => t.mun)) < 30]].map(x => `<div class="${x[2] ? "mal" : ""}"><b>${x[0]}</b><span>${x[1]}</span></div>`).join("");
  const cte = VARS.filter((_, j) => A.constantes[j]); $("labAv").innerHTML = cte.length ? `<div class="aviso"><p><b>${cte.join(" y ")}: sin variación.</b> Valen lo mismo en todos estos municipios, así que no aportan al PCA.</p></div>` : "";
  dispL({ pts: A.puntos, varz: A.varianza, col: i => colP(R.perfil[i], k), zoom: false }); $("labC").innerHTML = calor(A.cargas.slice(0, 2), VARS); $("labL").innerHTML = leyenda(R.tabla, k); tablaPerfiles("labP", R.tabla, k);
  mapaL ||= Mapa.crear($("labMapa"), { color: i => lab && colP(lab.por[i], lab.k), tip: tipLab, alto: .72 }); mapaL.filtrar(null); mapaL.pintar(); const E = new Set(F.map(f => MUN.ent[f.i])); if (E.size === 1) mapaL.estado([...E][0]); else mapaL.todo();
  if (!$("capa").querySelector("[value=lab]")) $("capa").add(new Option("Resultado del laboratorio", "lab")); if (capa === "lab") verCapa();
}); }
$("labVa").onclick = $("labA").onchange = calcular;
$("labKs").onclick = () => ocupado("Comparando K de 2 a 10…", () => { const { A } = preparar(), F = []; for (let k = 2; k <= 10; k++) { const al = $("labA").value, m = entre("labM", 1.1, 5), g = Modelo.agrupar(A.puntos, k, al, m), I = Modelo.indices(A.puntos, g.g, k), W = g.inercia ?? A.puntos.reduce((s, p, i) => s + (p[0] - g.C[g.g[i]][0]) ** 2 + (p[1] - g.C[g.g[i]][1]) ** 2, 0); F.push([k, I.silueta, I.db, I.ch, W, Modelo.estabilidad(A.puntos, k, 6, al, m)]); } tablaK("labKt", F, 0); $("labKr").querySelector("h2").textContent = `Comparación de K con ${Modelo.ALGORITMOS[$("labA").value]}`; $("labKr").hidden = false; });
$("labTex").onclick = () => copiar("\\begin{tabular}{lrrrrrrr}\n\\toprule\nProfile & Municipalities & Cases & Mean age & Comorb. & Severity & High-sev. (\\%) & Deaths (\\%) \\\\\n\\midrule\n" + lab.tabla.map(t => `P${t.p} & ${t.mun.toLocaleString("en-US")} & ${t.casos.toLocaleString("en-US")} & ${t.medias[0].toFixed(1)} & ${t.medias[1].toFixed(2)} & ${t.medias[2].toFixed(2)} & ${(100 * t.medias[3]).toFixed(1)} & ${t.def.toFixed(1)} \\\\`).join("\n") + "\n\\bottomrule\n\\end{tabular}", "labCo");
$("labCsv").onclick = () => copiar("cvegeo,perfil,pertenencia_max\n" + MUN.cve.map((c, i) => lab.por[i] ? `${c},${lab.por[i]},${lab.u[i].toFixed(4)}` : null).filter(Boolean).join("\n"), "labCo");

// ---------- año, edad y pruebas (resultados/nacional_2020_2022/articulo: r3_bym2, m1_por_anio, m1_persistencia, m5_pruebas) ----------
barras("razLet", [["Sin ajustar", 2.88], ["Año, edad y espacio", 1.28], ["Más registros negativos", 1.09], ["Más todos los registros", 1.05]], { dec: 2 });
barras("evalP", [["P1", 6662, "", colP(1, 2)], ["P2", 2190, "", colP(2, 2)]]);
barras("excP", [["P1, exceso", 560, "", colP(1, 2)], ["P2, exceso", 567, "", colP(2, 2)], ["P1, confirmadas", 279, "", colP(1, 2)], ["P2, confirmadas", 162, "", colP(2, 2)]]);
barras("excM", [["Muy baja", 1.8], ["Baja", 2.4], ["Media", 3.2], ["Alta", 3.6], ["Muy alta", 5.5]], { dec: 1 });
barras("anioP2", [["2020", 66.4], ["2021", 31.2], ["2022", 1.8]], { dec: 1, suf: " %" });
barras("anioR", [["2020 y 2021", .57], ["2021 y 2022", .5], ["2020 y 2022", .27]], { dec: 2 });
// ---------- figuras y pendientes ----------
const VIVO = { 2: [2, "pc10"], 3: [2, "lisa"], 4: [2, "pc11"], 17: [2, "boot"], 18: [2, "km"], 20: [3, "km"], 21: [2, "u"] };
$("figs").addEventListener("click", e => { const v = VIVO[e.target.dataset?.vivo]; if (!v) return; $("mapaK").value = mk = v[0]; $("capa").value = capa = v[1]; verK(); setTimeout(() => $("titG").scrollIntoView(), 60); });
$("figs").innerHTML = ART.figuras.map((f, i) => { const s = `img/figuras/f${String(i + 1).padStart(2, "0")}.jpg`; return `<figure><a href="${s}"><img src="${s}" alt="Figura ${i + 1}: ${f[0]}" loading="lazy"></a><figcaption><b>Figura ${i + 1}. ${f[0]}</b><br>${f[1]}${VIVO[i] ? ` <a href="#mapa" data-vivo="${i}">Abrir el mapa interactivo</a>` : ""}</figcaption></figure>`; }).join("");
let hechos = new Set(); try { hechos = new Set(JSON.parse(leer("pc19-pendientes-7", JSON.stringify(ART.listos)))); } catch {}
const avance = () => { const n = ART.pendientes.filter(p => hechos.has(p[0])).length; $("avance").textContent = `${n} de ${ART.pendientes.length} listos.`; };
$("pend").innerHTML = ART.pendientes.map(p => `<li><label><input type="checkbox" id="p-${p[0]}" ${hechos.has(p[0]) ? "checked" : ""}><span><b>${p[1]}</b><span>${p[2]}</span></span></label></li>`).join("");
$("pend").onchange = e => { const k = e.target.id.slice(2); e.target.checked ? hechos.add(k) : hechos.delete(k); guardar("pc19-pendientes-7", JSON.stringify([...hechos])); avance(); }; avance();
$("cambios").innerHTML = ART.cambios.map(c => `<li style="margin-bottom:10px">${c}</li>`).join("");
$("sql").textContent = SQL; $("copiaSql").onclick = () => copiar(SQL, "sqlE");

// ---------- navegación ----------
const ir = () => { const h = location.hash.slice(1), v = $("v-" + h) ? h : "inicio"; document.querySelectorAll("section.v").forEach(s => s.classList.toggle("on", s.id === "v-" + v)); document.querySelectorAll("nav a").forEach(a => a.hash === "#" + v ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")); scrollTo(0, 0); if (v === "laboratorio" && !lab) calcular(); };
addEventListener("hashchange", ir); ir();
const temaObs = new MutationObserver(() => vigias.forEach(v => typeof v === "function" && v())); temaObs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
}
