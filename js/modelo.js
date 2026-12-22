// Cálculos del artículo: estandarización, PCA, K-medias, Fuzzy C-Means e índices.
// No usa librerías. Funciona igual en el navegador y en Node.
const Modelo = (() => {
  const azar = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const media = a => a.reduce((x, y) => x + y, 0) / a.length;
  const d2 = (a, b) => { let s = 0; for (let k = 0; k < a.length; k++) s += (a[k] - b[k]) ** 2; return s; };

  // Vectores y valores propios de una matriz simétrica (Jacobi)
  function propios(A) {
    const n = A.length, a = A.map(r => r.slice()), V = a.map((_, i) => a.map((_, j) => +(i === j)));
    for (let it = 0; it < 100; it++) {
      let fuera = 0;
      for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) fuera += a[p][q] ** 2;
      if (fuera < 1e-20) break;
      for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) {
        if (Math.abs(a[p][q]) < 1e-15) continue;
        const th = (a[q][q] - a[p][p]) / (2 * a[p][q]), t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
        for (let k = 0; k < n; k++) { const x = a[k][p], y = a[k][q]; a[k][p] = c * x - s * y; a[k][q] = s * x + c * y; }
        for (let k = 0; k < n; k++) { const x = a[p][k], y = a[q][k]; a[p][k] = c * x - s * y; a[q][k] = s * x + c * y; }
        for (let k = 0; k < n; k++) { const x = V[k][p], y = V[k][q]; V[k][p] = c * x - s * y; V[k][q] = s * x + c * y; }
      }
    }
    return a.map((r, i) => ({ val: r[i], vec: V.map(f => f[i]) })).sort((x, y) => y.val - x.val);
  }

  // X: una fila por municipio. Una variable constante no aporta y se avisa.
  function pca(X) {
    const n = X.length, p = X[0].length, mu = [], de = [];
    for (let j = 0; j < p; j++) { const c = X.map(r => r[j]); mu[j] = media(c); de[j] = Math.sqrt(media(c.map(v => (v - mu[j]) ** 2))); }
    const Z = X.map(r => r.map((v, j) => de[j] > 1e-12 ? (v - mu[j]) / de[j] : 0));
    const R = mu.map((_, i) => mu.map((_, j) => { let s = 0; for (const z of Z) s += z[i] * z[j]; return s / n; }));
    const E = propios(R), tot = E.reduce((s, e) => s + Math.max(0, e.val), 0);
    E.forEach((e, k) => { const s = k === 0 ? e.vec.reduce((x, y) => x + y, 0) : e.vec[0]; if (s < 0) e.vec = e.vec.map(v => -v); });
    return { mu, de, R, constantes: de.map(v => v <= 1e-12), varianza: E.map(e => 100 * e.val / tot), cargas: E.map(e => e.vec), puntos: Z.map(z => [0, 1].map(k => z.reduce((s, v, j) => s + v * E[k].vec[j], 0))) };
  }

  // arranque: "km++" centros alejados entre sí; "km" municipios al azar; "cm" partición inicial al azar (C-means)
  function kmedias(P, k, semilla = 1, inicios = k < 4 ? 150 : 30, arranque = "km++") {
    let mejor = null;
    for (let ini = 0; ini < inicios; ini++) {
      const r = azar(semilla * 1000 + ini); let C = [P[Math.floor(r() * P.length)].slice()]; const dm = P.map(x => d2(x, C[0]));
      if (arranque === "km") { const u = new Set(); while (u.size < k) u.add(Math.floor(r() * P.length)); C = [...u].map(i => P[i].slice()); }
      if (arranque === "cm") { const n = new Array(k).fill(0), S = n.map(() => P[0].map(() => 0)); P.forEach(x => { const c = Math.floor(r() * k); n[c]++; x.forEach((v, j) => { S[c][j] += v; }); }); C = S.map((s, c) => n[c] ? s.map(v => v / n[c]) : P[c].slice()); }
      while (C.length < k) {
        let t = r() * dm.reduce((a, b) => a + b, 0), i = 0;
        while (i < P.length - 1 && (t -= dm[i]) > 0) i++;
        C.push(P[i].slice()); P.forEach((x, j) => { dm[j] = Math.min(dm[j], d2(x, C[C.length - 1])); });
      }
      const g = new Int16Array(P.length).fill(-1); let inercia = 0;
      for (let it = 0; it < 300; it++) {
        let cambio = false; inercia = 0;
        P.forEach((x, i) => { let b = 0, m = Infinity; for (let c = 0; c < k; c++) { const d = d2(x, C[c]); if (d < m) { m = d; b = c; } } inercia += m; if (g[i] !== b) { g[i] = b; cambio = true; } });
        if (!cambio) break;
        const S = C.map(c => c.map(() => 0)), n = new Array(k).fill(0);
        P.forEach((x, i) => { n[g[i]]++; x.forEach((v, j) => { S[g[i]][j] += v; }); });
        S.forEach((s, c) => { if (n[c]) C[c] = s.map(v => v / n[c]); });
      }
      if (!mejor || inercia < mejor.inercia) mejor = { g: Array.from(g), C: C.map(c => c.slice()), inercia };
    }
    return mejor;
  }

  function fcm(P, c, m = 2, semilla = 1, inicios = 3) {
    const C = kmedias(P, c, semilla, inicios).C, U = P.map(() => new Float64Array(c)), e = 1 / (m - 1);
    let it = 0;
    for (; it < 500; it++) {
      P.forEach((x, i) => { const d = C.map(v => d2(x, v)), cero = d.findIndex(v => v < 1e-14); if (cero >= 0) { U[i].fill(0); U[i][cero] = 1; return; } const w = d.map(v => v ** -e), s = w.reduce((a, b) => a + b, 0); w.forEach((v, j) => { U[i][j] = v / s; }); });
      let mov = 0;
      for (let j = 0; j < c; j++) { let s = 0; const v = C[j].map(() => 0); P.forEach((x, i) => { const u = U[i][j] ** m; s += u; x.forEach((a, q) => { v[q] += u * a; }); }); const nv = v.map(a => a / s); mov = Math.max(mov, d2(nv, C[j])); C[j] = nv; }
      if (mov < 1e-12) break;
    }
    const g = U.map(u => u.indexOf(Math.max(...u))), max = U.map(u => Math.max(...u));
    return { g, max, C, fpc: media(U.map(u => u.reduce((s, v) => s + v * v, 0))), iteraciones: it };
  }

  function indices(P, g, k) {
    const n = P.length, tam = new Array(k).fill(0); g.forEach(c => tam[c]++);
    const vivos = tam.map((t, c) => t ? c : -1).filter(c => c >= 0), C = tam.map(() => [0, 0]);
    P.forEach((x, i) => { C[g[i]][0] += x[0] / tam[g[i]]; C[g[i]][1] += x[1] / tam[g[i]]; });
    let sil = 0; const suma = new Float64Array(k);
    for (let i = 0; i < n; i++) {
      suma.fill(0); const x = P[i][0], y = P[i][1];
      for (let j = 0; j < n; j++) { const a = P[j][0] - x, b = P[j][1] - y; suma[g[j]] += Math.sqrt(a * a + b * b); }
      if (tam[g[i]] < 2) continue;
      const a = suma[g[i]] / (tam[g[i]] - 1); let b = Infinity;
      for (const c of vivos) if (c !== g[i]) b = Math.min(b, suma[c] / tam[c]);
      sil += (b - a) / Math.max(a, b) || 0;
    }
    const s = new Array(k).fill(0); let W = 0; P.forEach((x, i) => { const d = d2(x, C[g[i]]); W += d; s[g[i]] += Math.sqrt(d) / tam[g[i]]; });
    const mu = [media(P.map(x => x[0])), media(P.map(x => x[1]))]; let B = 0; vivos.forEach(c => { B += tam[c] * d2(C[c], mu); });
    const db = media(vivos.map(i => Math.max(...vivos.filter(j => j !== i).map(j => (s[i] + s[j]) / Math.sqrt(d2(C[i], C[j]))))));
    return { silueta: sil / n, db, ch: (B / (vivos.length - 1)) / (W / (n - vivos.length)) };
  }

  // Índice de Rand ajustado
  function ari(a, b) {
    const T = {}, A = {}, B = {}, c2 = n => n * (n - 1) / 2, N = a.length;
    for (let i = 0; i < N; i++) { const k = a[i] + "|" + b[i]; T[k] = (T[k] || 0) + 1; A[a[i]] = (A[a[i]] || 0) + 1; B[b[i]] = (B[b[i]] || 0) + 1; }
    const s = o => Object.values(o).reduce((x, v) => x + c2(v), 0), i = s(T), x = s(A), y = s(B), e = x * y / c2(N), m = (x + y) / 2;
    return m === e ? 1 : (i - e) / (m - e);
  }
const ALGORITMOS = { "km": "K-means", "km++": "K-means++", "cm": "C-means", "fcm": "Fuzzy C-means" };
  const agrupar = (P, k, alg = "km++", m = 2, semilla = 1, inicios = k < 4 ? 150 : 30) => alg === "fcm" ? fcm(P, k, m, semilla, Math.min(3, inicios)) : kmedias(P, k, semilla, inicios, alg);
  // Acuerdo medio entre arranques distintos
  const estabilidad = (P, k, r = 6, alg = "km++", m = 2) => { const g = []; for (let s = 1; s <= r; s++) g.push(agrupar(P, k, alg, m, s * 37, 1).g); const v = []; for (let i = 0; i < r; i++) for (let j = i + 1; j < r; j++) v.push(ari(g[i], g[j])); return media(v); };

  // Numera los grupos de menor a mayor proporción de defunciones. Medias ponderadas por casos.
  function resumir(filas, g, k) {
    const T = Array.from({ length: k }, () => ({ mun: 0, casos: 0, def: 0, s: [0, 0, 0, 0] }));
    filas.forEach((f, i) => { const t = T[g[i]]; t.mun++; t.casos += f.casos; t.def += f.def; f.x.slice(0, 4).forEach((v, j) => { t.s[j] += v * f.casos; }); });
    const orden = T.map((t, c) => c).filter(c => T[c].mun).sort((a, b) => T[a].def / T[a].casos - T[b].def / T[b].casos), num = {}; orden.forEach((c, i) => { num[c] = i + 1; });
    return { perfil: g.map(c => num[c]), tabla: orden.map((c, i) => ({ p: i + 1, mun: T[c].mun, casos: T[c].casos, medias: T[c].s.map(v => v / T[c].casos), def: 100 * T[c].def / T[c].casos })) };
  }
  return { pca, kmedias, fcm, indices, ari, estabilidad, agrupar, ALGORITMOS, resumir, media };
})();
if (typeof module !== "undefined") module.exports = Modelo;
