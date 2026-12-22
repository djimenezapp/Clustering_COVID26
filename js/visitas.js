// Visitas del sitio público con GoatCounter (sin cookies). No se activa en copias locales.
if (location.hostname === "djimenezapp.github.io") {
  const sitio = "https://djimenezapp.goatcounter.com", ruta = "/Clustering_COVID26", $v = document.getElementById("visitas");
  window.goatcounter = { path: ruta };
  $v.hidden = false; $v.textContent = "Se cuentan las visitas y el país de origen, sin cookies.";
  const s = document.createElement("script"); s.async = true; s.src = "https://gc.zgo.at/count.js"; s.dataset.goatcounter = sitio + "/count"; document.body.append(s);
  fetch(`${sitio}/counter/${encodeURIComponent(ruta)}.json`).then(r => r.ok ? r.json() : null).then(d => { if (d?.count) $v.textContent = `Visitas: ${d.count}. Se cuentan sin cookies, con el país de origen.`; }).catch(() => {});
}
