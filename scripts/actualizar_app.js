// Lleva los r1.csv de resultados/ a data/resultados.js, que es lo que abre la aplicación.
// Uso: node scripts/actualizar_app.js
const fs = require("fs"), V = ["edad_media", "n_comorb_media", "severidad_media", "p_alta_severidad", "p_defuncion"], RES = {};
for (const d of fs.readdirSync("resultados").sort()) {
  const ruta = `resultados/${d}/r1.csv`; if (!fs.existsSync(ruta)) continue;
  const [h, ...L] = fs.readFileSync(ruta, "utf8").trim().split(/\r?\n/).map(l => l.split(",")), c = k => h.indexOf(k);
  RES[d] = L.map(r => [r[c("cvegeo")], +r[c("total_casos")], +r[c("total_defunciones")], ...V.map(k => +(+r[c(k)]).toFixed(5))]);
  console.log(d, RES[d].length, "municipios");
}
const leer = f => { const [h, ...L] = fs.readFileSync(`resultados/nacional_2020_2022/${f}.csv`, "utf8").trim().split(/\r?\n/).map(l => l.split(",")); return L.map(r => Object.fromEntries(h.map((k, i) => [k, r[i] === "" ? null : isNaN(r[i]) ? r[i] : +r[i]]))); };
const K = { km: leer("k_kmedias"), fcm: leer("k_fcm"), sens: leer("k_sensibilidad"), bench: leer("benchmark") };
fs.writeFileSync("data/resultados.js", "// Generado por scripts/actualizar_app.js. Solo casos confirmados, promedios sin truncar.\n// [clave, casos, defunciones, edad, comorbilidades, severidad, alta severidad, defunción]\nconst RES = " + JSON.stringify(RES) + ";\n// Selección de K y c (scripts/evaluar_k.py)\nconst SELK = " + JSON.stringify(K) + ";\n");
