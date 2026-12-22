"""Análisis final del artículo: casos confirmados, México, 2020-2022.

Uso: python scripts/analisis_final.py
Calcula la solución principal (K = 2, c = 2) y la complementaria (K = 3, c = 3), los perfiles, la autocorrelación
espacial (Moran global y LISA con corrección FDR) y las pruebas de sensibilidad.
Escribe todo en resultados/nacional_2020_2022/articulo/.
"""
import json
import sys
import warnings
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
from esda.moran import Moran, Moran_Local, Moran_Rate
from libpysal.weights import KNN, W as Pesos, w_subset
from shapely.geometry import MultiPolygon, Polygon
from sklearn.metrics import adjusted_rand_score
sys.argv = [sys.argv[0], "resultados/nacional_2020_2022"]
from evaluar_k import VARS, base, datos, fcm, kmedias

warnings.filterwarnings("ignore")
SAL = Path("resultados/nacional_2020_2022/articulo"); SAL.mkdir(exist_ok=True)
PERM, SEM = 9999, 2022
COM = ["hipertension", "diabetes", "obesidad", "tabaquismo", "asma", "cardiovascular", "renal_cronica", "epoc", "inmusupr"]


def js(ruta, nombre):
    s = Path(ruta).read_text(encoding="utf-8"); i = s.index(f"const {nombre} = ") + len(f"const {nombre} = ")
    return json.JSONDecoder().raw_decode(s[i:])[0]


def geometria():
    G, M = js("data/geometria.js", "GEO"), js("data/municipios.js", "MUN")
    def poli(ps):
        out = []
        for an in ps:
            r = [np.cumsum(np.array(a).reshape(-1, 2), axis=0) / 1000 for a in an]
            r = [x for x in r if len(x) >= 4 or (len(x) == 3)]
            if r: out.append(Polygon(r[0], r[1:]).buffer(0))
        return MultiPolygon([q for p in out for q in (p.geoms if p.geom_type == "MultiPolygon" else [p]) if not q.is_empty])
    g = gpd.GeoDataFrame({"cvegeo": M["cve"], "nom": M["nom"], "ent": [M["ents"][e] for e in M["ent"]], "pob": M["pob"]}, geometry=[poli(p) for p in G["mun"]], crs=4326)
    e = gpd.GeoDataFrame(geometry=[poli(p) for p in G["est"]], crs=4326)
    return g, e


def contiguidad(g):
    """Contigüidad tipo reina: municipios cuyos contornos se tocan o se cruzan (los contornos están simplificados)."""
    t = gpd.GeoDataFrame(geometry=g.geometry.values); j = gpd.sjoin(t, t, predicate="intersects"); j = j[j.index != j.index_right]
    v = {i: [] for i in range(len(g))}
    for a, b in zip(j.index, j.index_right): v[a].append(int(b))
    return Pesos(v, silence_warnings=True)


def ordenar(g, d, k):
    let = [d.total_defunciones[g == j].sum() / d.total_casos[g == j].sum() for j in range(k)]
    orden = np.argsort(let); nuevo = np.empty(k, int); nuevo[orden] = np.arange(1, k + 1); return nuevo, orden


def resumen(d, col, k):
    w = d.total_casos; F = []
    for p in range(1, k + 1):
        s = d[d[col] == p]; h = s[s["pob"] > 0]; m = lambda c: np.average(s[c], weights=s.total_casos)
        F.append({"perfil": f"P{p}", "municipios": len(s), "casos": s.total_casos.sum(), "defunciones": s.total_defunciones.sum(), **{v: m(v) for v in VARS[:4]},
                  "letalidad_pct": 100 * s.total_defunciones.sum() / s.total_casos.sum(), "p_hospitalizado": m("p_hospitalizado"), "mediana_casos": s.total_casos.median(),
                  "mediana_incidencia_100k": s.incidencia.median(), "incidencia_100k": 1e5 * h.total_casos.sum() / h["pob"].sum(), "defunciones_100k": 1e5 * h.total_defunciones.sum() / h["pob"].sum(), "poblacion": s["pob"].sum(), **{"p_" + c: m("p_" + c) for c in COM}})
    return pd.DataFrame(F)


if __name__ == "__main__":
    geo, est = geometria()
    d = base[base.total_casos >= 30].reset_index(drop=True); P = datos(30)
    d = d.merge(geo[["cvegeo", "nom", "ent", "pob"]], on="cvegeo", how="left"); assert d.nom.notna().all()
    d.loc[~(d["pob"] > 0), "pob"] = np.nan   # municipios nuevos sin población en la base
    N_sin = int(d["pob"].isna().sum())
    d["incidencia"] = 1e5 * d.total_casos / d["pob"]
    X = d[VARS].to_numpy(float); Z = (X - X.mean(0)) / X.std(0); _, S, V = np.linalg.svd(Z, full_matrices=False)
    s = np.sign([V[0].sum(), V[1][0]] + [1] * 3); V = V * s[:, None]; P = Z @ V[:2].T
    var = 100 * S ** 2 / (S ** 2).sum()
    pd.DataFrame(V, columns=VARS).assign(componente=[f"PC{i+1}" for i in range(5)], varianza_pct=var).round(4).to_csv(SAL / "pca.csv", index=False)
    pd.DataFrame(np.corrcoef(Z.T), VARS, VARS).round(4).to_csv(SAL / "correlaciones.csv")
    d["pc1"], d["pc2"] = P.T; N = {}
    for k in (2, 3):
        g, C, _ = kmedias(P, k); nuevo, orden = ordenar(g, d, k); d[f"km{k}"] = nuevo[g]; N[f"centros_km{k}"] = C[orden].tolist()
        U, C, _ = fcm(P, k); g = U.argmax(1); nuevo, orden = ordenar(g, d, k); d[f"fcm{k}"] = nuevo[g]; d[f"mu{k}"] = U.max(1); d[f"u_alto{k}"] = U[:, orden[-1]]; N[f"centros_fcm{k}"] = C[orden].tolist()
        N[f"ari_km_fcm{k}"] = adjusted_rand_score(d[f"km{k}"], d[f"fcm{k}"]); N[f"igual_km_fcm{k}"] = int((d[f"km{k}"] == d[f"fcm{k}"]).sum())
        resumen(d, f"km{k}", k).round(5).to_csv(SAL / f"perfiles_km{k}.csv", index=False); resumen(d, f"fcm{k}", k).round(5).to_csv(SAL / f"perfiles_fcm{k}.csv", index=False)
    # sensibilidad al mínimo de casos
    for m in (10, 100):
        q = base[base.total_casos >= m].reset_index(drop=True); g = kmedias(datos(m), 2)[0]; q["g"] = ordenar(g, q, 2)[0][g]
        j = q.merge(d[["cvegeo", "km2"]], on="cvegeo"); N[f"min{m}"] = {"municipios": len(q), "comunes": len(j), "igual_pct": 100 * (j.g == j.km2).mean(), "ari": adjusted_rand_score(j.g, j.km2), "p2": int((q.g == 2).sum())}
    # detección: ¿el perfil depende de cuántos casos se confirman por habitante?
    d["cuartil_inc"] = pd.qcut(d.incidencia, 4, labels=[1, 2, 3, 4]).astype(float); c = d.groupby("cuartil_inc")
    N["deteccion"] = [{"cuartil": int(q), "mediana_inc": float(t.incidencia.median()), "p2_pct": float(100 * (t.km2 == 2).mean()), "letalidad": float(100 * t.total_defunciones.sum() / t.total_casos.sum()), "def_100k": float(1e5 * t.total_defunciones.sum() / t["pob"].sum())} for q, t in c]
    N["corr_pc1"] = {v: float(d[["pc1", v]].corr("spearman").iloc[0, 1]) for v in ("incidencia", "total_casos")} | {"def_100k": float(d.assign(m=1e5 * d.total_defunciones / d["pob"])[["pc1", "m"]].corr("spearman").iloc[0, 1])}
    N["sin_poblacion"] = N_sin
    # espacio
    G = geo.merge(d.drop(columns=["nom", "ent", "pob"]), on="cvegeo"); assert len(G) == len(d)
    G = G.set_index("cvegeo").loc[d.cvegeo].reset_index()
    W = contiguidad(G); isl = W.islands
    N["espacio"] = {"vecinos_media": W.mean_neighbors, "sin_vecinos": len(isl)}
    keep = [i for i in range(len(G)) if i not in isl]; W = w_subset(W, keep, silence_warnings=True); W.transform = "r"; H = G.iloc[keep].reset_index(drop=True)
    np.random.seed(SEM); mor = []
    for c, n in [("pc1", "PC1"), ("u_alto2", "Membership in high-risk profile"), ("edad_media", "Mean age"), ("n_comorb_media", "Mean comorbidities"), ("severidad_media", "Mean severity"), ("p_alta_severidad", "High-severity proportion"), ("p_defuncion", "Case-fatality")]:
        m = Moran(H[c].to_numpy(), W, permutations=PERM); mor.append({"variable": n, "I": m.I, "z": m.z_sim, "p": m.p_sim})
    m = Moran_Rate(H.total_defunciones.to_numpy(float), H.total_casos.to_numpy(float), W, permutations=PERM); mor.append({"variable": "Case-fatality, empirical Bayes", "I": m.I, "z": m.z_sim, "p": m.p_sim})
    pd.DataFrame(mor).round(4).to_csv(SAL / "moran.csv", index=False); print(pd.DataFrame(mor).round(4))
    K = KNN.from_array(np.c_[H.representative_point().x * np.cos(np.radians(23.5)), H.representative_point().y], k=6); K.transform = "r"
    N["moran_knn6"] = {c: float(Moran(H[c].to_numpy(), K, permutations=PERM).I) for c in ("pc1", "u_alto2", "p_defuncion")}
    L = Moran_Local(H.pc1.to_numpy(), W, permutations=PERM, seed=SEM); o = np.sort(L.p_sim); n = len(o); ok = o <= 0.05 * np.arange(1, n + 1) / n; corte = o[ok].max() if ok.any() else 0
    H["lisa"] = np.where(L.p_sim <= corte, np.array(["", "HH", "LH", "LL", "HL"])[L.q], "NS"); H["lisa_p"] = L.p_sim; N["lisa"] = {"corte_fdr": float(corte), **H.lisa.value_counts().to_dict(), "sin_fdr": int((L.p_sim <= .05).sum())}
    N["lisa_por_perfil"] = pd.crosstab(H.lisa, H.km2).to_dict()
    G["lisa"] = "ISL"; G.loc[keep, "lisa"] = H.lisa.to_numpy(); d["lisa"] = G.lisa
    pd.DataFrame({"n": d.groupby("ent").size(), "p2": d[d.km2 == 2].groupby("ent").size(), "hh": d[d.lisa == "HH"].groupby("ent").size(), "ll": d[d.lisa == "LL"].groupby("ent").size()}).fillna(0).astype(int).assign(pct=lambda t: (100 * t.p2 / t.n).round(1)).sort_values("pct", ascending=False).to_csv(SAL / "entidades.csv")
    d.drop(columns=["pob"]).round(6).to_csv(SAL / "municipios.csv", index=False)
    N.update({"n": len(d), "casos": int(d.total_casos.sum()), "def": int(d.total_defunciones.sum()), "excl": int((base.total_casos < 30).sum()), "casos_excl": int(base[base.total_casos < 30].total_casos.sum()), "pob_total": int(geo["pob"].sum()),
              "mu2": d.mu2.quantile([0, .25, .5, 1]).round(4).tolist(), "mu2_menor06": int((d.mu2 < .6).sum()), "mu2_menor07": int((d.mu2 < .7).sum()), "spearman_inc_let": float(d[["incidencia", "p_defuncion"]].corr("spearman").iloc[0, 1])})
    (SAL / "numeros.json").write_text(json.dumps(N, indent=1, ensure_ascii=False)); print(json.dumps(N, indent=0, ensure_ascii=False))
    print("var", var.round(2)); print(pd.DataFrame(V, columns=VARS).round(3)); print(pd.DataFrame(np.corrcoef(Z.T)).round(2))
