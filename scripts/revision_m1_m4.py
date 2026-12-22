"""Revisión M1 (validación temporal), M4 (datos desconocidos) y pruebas de detección.

Uso: python scripts/revision_m1_m4.py resultados/nacional_2020_2022
Necesita r4.csv.gz, que genera notebooks/Extraccion_Temporal_y_Faltantes_COVID.ipynb. Escribe en <carpeta>/articulo/.
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score
CAR = Path(sys.argv[1] if len(sys.argv) > 1 else "resultados/nacional_2020_2022"); R4 = Path(sys.argv[2]) if len(sys.argv) > 2 else CAR / "r4.csv.gz"
sys.argv = [sys.argv[0], str(CAR)]
from evaluar_k import VARS, kmedias

SAL = CAR / "articulo"; SAL.mkdir(exist_ok=True); MIN = 30; N = {}
r = pd.read_csv(R4, dtype={"cvegeo": str}); pob = pd.read_csv("datos_externos/marginacion_2020.csv", dtype={"cvegeo": str}).set_index("cvegeo").pob_conapo
SUM = {"edad_media": "edad", "n_comorb_media": "n_comorb", "severidad_media": "severidad", "p_alta_severidad": "alta", "p_defuncion": "defunciones"}


def indicadores(t, den="confirmados", pre="", minimo=MIN):
    g = t.groupby("cvegeo").sum(numeric_only=True); g = g[g[den] >= minimo]
    return pd.DataFrame({v: g[pre + c] / g[den] for v, c in SUM.items()}).assign(casos=g[den], def_=g[pre + "defunciones"])


def referencia(x):
    X = x[VARS].to_numpy(float); m, s = X.mean(0), X.std(0); V = np.linalg.svd((X - m) / s, full_matrices=False)[2][:2]; V = V * np.sign([V[0].sum(), V[1][0]])[:, None]; return m, s, V


def orden(g, x):
    L = [x.def_[g == j].sum() / x.casos[g == j].sum() for j in range(2)]; return np.where(g == int(np.argmax(L)), 2, 1)


def agrupar(x, ref=None, C=None):
    """Con referencia y centros dados, asigna; si no, estima PCA y K-means propios."""
    m, s, V = ref or referencia(x); P = (x[VARS].to_numpy(float) - m) / np.where(s > 0, s, 1) @ V.T
    if C is not None: return pd.Series(((P[:, None] - C) ** 2).sum(2).argmin(1) + 1, x.index), None
    g, C, _ = kmedias(P, 2); o = orden(g, x); C = np.array([C[g[o == p][0]] for p in (1, 2)]); return pd.Series(o, x.index), C


todo = indicadores(r); REF = referencia(todo); G, C = agrupar(todo, REF); F = []; perf = {"2020-2022": G}
# M1. Por año: modelo propio y escala común
for a in (2020, 2021, 2022):
    x = indicadores(r[r.anio == a]); propio = agrupar(x)[0]; comun = agrupar(x, REF, C)[0]; perf[f"{a} propio"], perf[f"{a} comun"] = propio, comun
    j = x.index.intersection(G.index); let = lambda g, p: 100 * x.def_[g == p].sum() / max(x.casos[g == p].sum(), 1)
    F.append({"anio": a, "elegibles": len(x), "p2_propio": int((propio == 2).sum()), "p2_comun": int((comun == 2).sum()), "ari_propio_total": adjusted_rand_score(propio[j], G[j]), "igual_propio_pct": 100 * (propio[j] == G[j]).mean(), "ari_comun_total": adjusted_rand_score(comun[j], G[j]), "let_p1": let(propio, 1), "let_p2": let(propio, 2)})
pd.DataFrame(F).round(4).to_csv(SAL / "m1_por_anio.csv", index=False); T = []
for a, b in ((2020, 2021), (2021, 2022), (2020, 2022)):
    for q in ("propio", "comun"):
        u, v = perf[f"{a} {q}"], perf[f"{b} {q}"]; j = u.index.intersection(v.index); c = pd.crosstab(u[j], v[j]).reindex(index=[1, 2], columns=[1, 2], fill_value=0); T.append({"de": a, "a": b, "escala": q, "comunes": len(j), "P1-P1": c.loc[1, 1], "P1-P2": c.loc[1, 2], "P2-P1": c.loc[2, 1], "P2-P2": c.loc[2, 2], "ari": adjusted_rand_score(u[j], v[j])})
pd.DataFrame(T).round(4).to_csv(SAL / "m1_transiciones.csv", index=False)
# Defunciones esperadas: letalidad nacional por año y edad aplicada a los casos de cada municipio (estandarización indirecta)
k = ["anio", "grupo_edad"]; tasa = r.groupby(k)[["defunciones", "confirmados"]].sum().eval("defunciones / confirmados").rename("t"); an = r.groupby("anio")[["defunciones", "confirmados"]].sum().eval("defunciones / confirmados").rename("ta")
e = r.merge(tasa, on=k).merge(an, on="anio"); e["esp_anio_edad"], e["esp_anio"] = e.t * e.confirmados, e.ta * e.confirmados; e = e.groupby("cvegeo")[["defunciones", "esp_anio", "esp_anio_edad", "confirmados"]].sum().join(G.rename("perfil"), how="inner")
s = e.groupby("perfil").sum(); s["razon_cruda"] = s.defunciones / s.confirmados / (e.defunciones.sum() / e.confirmados.sum()); s["razon_anio"], s["razon_anio_edad"] = s.defunciones / s.esp_anio, s.defunciones / s.esp_anio_edad; s.round(4).to_csv(SAL / "m1_estandarizada.csv")
# M4. Desconocidos (98, 99) y no aplica (97), denominadores válidos y casos completos
CL = [c[5:] for c in r.columns if c.startswith("desc_")]; q = r.groupby("anio").sum(numeric_only=True); M = pd.DataFrame([{"variable": c, "anio": a, "desconocido_pct": 100 * q.loc[a, "desc_" + c] / q.loc[a, "confirmados"], "no_aplica_pct": 100 * q.loc[a, "na_" + c] / q.loc[a, "confirmados"]} for c in CL for a in q.index if a > 0]); M.round(4).to_csv(SAL / "m4_desconocidos.csv", index=False)
g = r.groupby("cvegeo").sum(numeric_only=True).loc[todo.index]; val = todo.assign(n_comorb_media=g.com_suma_validos / g.com_validos, severidad_media=g.sev_suma_validos / g.sev_validos, p_alta_severidad=g.alta_suma_validos / g.sev_validos).dropna(); com = indicadores(r, "completos", "comp_"); H = []
for n, x in (("Denominadores válidos", val), ("Casos completos", com)):
    h = agrupar(x)[0]; j = x.index.intersection(G.index); H.append({"tratamiento": n, "municipios": len(x), "p2": int((h == 2).sum()), "comunes": len(j), "igual_pct": 100 * (h[j] == G[j]).mean(), "ari": adjusted_rand_score(h[j], G[j])})
pd.DataFrame(H).round(4).to_csv(SAL / "m4_sensibilidad.csv", index=False); u = 100 * g.eval("confirmados - completos") / g.confirmados; N["municipios_mas_10pct_incompletos"] = int((u > 10).sum())
# Detección medida con todas las personas evaluadas, no solo con los casos
D = pd.DataFrame({"evaluadas_100k": 1e5 * g.registros / pob.reindex(g.index).where(lambda v: v > 0), "positividad": 100 * g.confirmados / (g.confirmados + g.negativos), "letalidad": 100 * todo.p_defuncion, "perfil": G}); D.groupby("perfil").median().round(3).to_csv(SAL / "m5_pruebas.csv"); D.to_csv(SAL / "m5_pruebas_municipio.csv"); N["spearman"] = D.drop(columns="perfil").corr("spearman").letalidad.round(4).to_dict()
(SAL / "m1_m4.json").write_text(json.dumps(N, indent=1))
for f in ("m1_por_anio", "m1_transiciones", "m1_estandarizada", "m4_sensibilidad", "m5_pruebas"): print(f, "\n", pd.read_csv(SAL / f"{f}.csv").to_string())
print(N)
