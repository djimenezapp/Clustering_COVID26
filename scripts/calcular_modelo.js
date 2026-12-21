// Calcula PCA, selección de K, K-medias y Fuzzy C-Means a partir de r1.csv y guarda todo en la misma carpeta.
// Uso: node scripts/calcular_modelo.js resultados/oaxaca_2020_2022 [mínimo de casos = 30]
const fs = require("fs"), path = require("path"), M = require("../js/modelo.js");
const dir = process.argv[2], min = +(process.argv[3] || 30);
const V = ["edad_media", "n_comorb_media", "severidad_media", "p_alta_severidad", "p_defuncion"];
const [h, ...L] = fs.readFileSync(path.join(dir, "r1.csv"), "utf8").trim().split(/\r?\n/).map(l => l.split(","));
const T = L.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]])));
const F = T.map(f => ({ cve: f.cvegeo, casos: +f.total_casos, def: +f.total_defunciones, x: V.map(k => +f[k]) })).filter(f => f.casos >= min);
const A = M.pca(F.map(f => f.x)), P = A.puntos, n = (v, d) => +v.toFixed(d);
const csv = (nom, filas) => fs.writeFileSync(path.join(dir, nom), filas.map(f => f.join(",")).join("\n") + "\n");

csv("pca_varianza.csv", [["componente", "varianza_pct", ...V.map(v => "carga_" + v)], ...A.varianza.map((v, i) => ["PC" + (i + 1), n(v, 3), ...A.cargas[i].map(c => n(c, 4))])]);
const S = [["k", "silueta", "davies_bouldin", "calinski_harabasz", "inercia", "estabilidad_ari", "municipios_perfil_menor"]], R = [["k", "perfil", "municipios", "casos", ...V.slice(0, 4), "letalidad_pct"]];
const asig = F.map((f, i) => [f.cve, f.casos, n(P[i][0], 5), n(P[i][1], 5)]), enc = ["cvegeo", "casos", "pc1", "pc2"], fz = [["c", "m", "fpc", "pertenencia_min", "pertenencia_mediana", "pertenencia_max"]];
for (let k = 2; k <= 10; k++) {
  const g = M.kmedias(P, k, 1, 30), I = M.indices(P, g.g, k), r = M.resumir(F, g.g, k), c = M.fcm(P, k, 2), rc = M.resumir(F, c.g, k), q = c.max.slice().sort((a, b) => a - b);
  S.push([k, n(I.silueta, 4), n(I.db, 4), n(I.ch, 1), n(g.inercia, 2), n(M.estabilidad(P, k, 15), 3), Math.min(...r.tabla.map(t => t.mun))]);
  r.tabla.forEach(t => R.push([k, "P" + t.p, t.mun, t.casos, ...t.medias.map(v => n(v, 4)), n(t.def, 2)]));
  fz.push([k, 2, n(c.fpc, 4), n(q[0], 4), n(q[q.length >> 1], 4), n(q[q.length - 1], 4)]);
  enc.push("kmedias_" + k, "fcm_" + k, "pertenencia_" + k); asig.forEach((f, i) => f.push(r.perfil[i], rc.perfil[i], n(c.max[i], 4)));
}
csv("seleccion_k.csv", S); csv("perfiles.csv", R); csv("fuzzy_cmeans.csv", fz); csv("asignaciones.csv", [enc, ...asig]);
console.log(`${dir}: ${F.length} de ${T.length} municipios con al menos ${min} casos; PC1 + PC2 = ${(A.varianza[0] + A.varianza[1]).toFixed(1)} %`);
console.log(S.map(f => f.join("\t")).join("\n"));
