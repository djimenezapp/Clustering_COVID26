"""Análisis adicionales del artículo: variables, tamaño, detección, periodo y agrupamientos locales.

Uso: python scripts/analisis_adicional.py   (después de analisis_final.py)
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import adjusted_rand_score, silhouette_samples
from analisis_final import geometria, ordenar, VARS
from evaluar_k import kmedias

A = Path("resultados/nacional_2020_2022/articulo"); N = {}
d = pd.read_csv(A / "municipios.csv", dtype={"cvegeo": str}); d = d.merge(geometria()[0][["cvegeo", "pob"]], on="cvegeo"); d.loc[~(d["pob"] > 0), "pob"] = np.nan


def modelo(cols, k=2, comp=True):
    X = d[cols].to_numpy(float); Z = (X - X.mean(0)) / X.std(0)
    if comp and len(cols) > 2: _, _, V = np.linalg.svd(Z, full_matrices=False); Z = Z @ V[:2].T
    g = kmedias(Z, k)[0]; return ordenar(g, d, k)[0][g]


# 1. ¿Depende el perfil de una sola variable?
NOM = dict(zip(VARS, ["Mean age", "Mean comorbidities", "Mean severity", "High-severity proportion", "Case-fatality"])); F = []
for nombre, cols in [("All five", VARS)] + [("Without " + NOM[v][0].lower() + NOM[v][1:], [c for c in VARS if c != v]) for v in VARS] + [("Age and comorbidities only", VARS[:2])]:
    g = modelo(cols); s = [d[g == p] for p in (1, 2)]; F.append({"variables": nombre, "p2": int((g == 2).sum()), "igual_pct": 100 * (g == d.km2).mean(), "ari": adjusted_rand_score(g, d.km2), "let1": 100 * s[0].total_defunciones.sum() / s[0].total_casos.sum(), "let2": 100 * s[1].total_defunciones.sum() / s[1].total_casos.sum(), "inc1": s[0].incidencia.median(), "inc2": s[1].incidencia.median()})
pd.DataFrame(F).round(4).to_csv(A / "sin_variable.csv", index=False)

# 2. Tamaño del municipio y 3. letalidad dentro de cada cuartil de incidencia
h = d.dropna(subset=["pob"]).copy(); h["tam"] = pd.cut(h["pob"], [0, 5e3, 15e3, 50e3, 1e9], labels=["<5,000", "5,000-14,999", "15,000-49,999", ">=50,000"], right=False)
res = lambda t: pd.Series({"municipios": len(t), "p2": int((t.km2 == 2).sum()), "p2_pct": 100 * (t.km2 == 2).mean(), "casos": t.total_casos.sum(), "letalidad": 100 * t.total_defunciones.sum() / t.total_casos.sum(), "mediana_inc": t.incidencia.median(), "def_100k": 1e5 * t.total_defunciones.sum() / t["pob"].sum()})
h.groupby("tam", observed=True).apply(res).round(3).to_csv(A / "tamano.csv")
h.assign(perfil=h.km2).groupby(["cuartil_inc", "perfil"]).apply(res).round(3).to_csv(A / "cuartil_perfil.csv")

# 4. Letalidad: razón de momios de P2, sin y con ajuste (binomial con dispersión)
Y = np.c_[h.total_defunciones, h.total_casos - h.total_defunciones]; z = lambda x: (x - x.mean()) / x.std(); p2 = (h.km2 == 2).astype(float); li, lp = z(np.log10(h.incidencia)), z(np.log10(h["pob"])); F = []
for n, X in [("Unadjusted", [p2]), ("+ confirmed incidence", [p2, li]), ("+ incidence and population", [p2, li, lp]), ("+ incidence, population, and mean age", [p2, li, lp, z(h.edad_media)])]:
    G = sm.GLM(Y, sm.add_constant(np.column_stack(X)), family=sm.families.Binomial()); mu = G.fit().mu; t = Y.sum(1)
    phi = ((Y[:, 0] - t * mu) ** 2 / (t * mu * (1 - mu))).sum() / (len(t) - len(X) - 1)   # dispersión de Pearson; statsmodels no pondera por el tamaño
    m = G.fit(); ee = m.bse * np.sqrt(phi); c = [m.params[1] - 1.96 * ee[1], m.params[1] + 1.96 * ee[1]]; F.append({"modelo": n, "or": np.exp(m.params[1]), "li": np.exp(c[0]), "ls": np.exp(c[1]), "dispersion": phi, "or_inc": np.exp(m.params[2]) if len(X) > 1 else np.nan})
pd.DataFrame(F).round(4).to_csv(A / "momios.csv", index=False)

# 5. Perfil de los agrupamientos locales y 6. municipios ambiguos
R = lambda t: pd.Series({"municipios": len(t), "casos": t.total_casos.sum(), "edad": np.average(t.edad_media, weights=t.total_casos), "comorb": np.average(t.n_comorb_media, weights=t.total_casos), "severidad": np.average(t.severidad_media, weights=t.total_casos), "letalidad": 100 * t.total_defunciones.sum() / t.total_casos.sum(), "mediana_inc": t.incidencia.median(), "def_100k": 1e5 * t.total_defunciones[t["pob"] > 0].sum() / t["pob"].sum(), "mediana_pob": t["pob"].median()})
d.groupby("lisa").apply(R).round(3).to_csv(A / "lisa_perfil.csv")
d.assign(z=np.where(d.mu2 < .7, "ambiguo", np.where(d.fcm2 == 1, "P1 claro", "P2 claro"))).groupby("z").apply(R).round(3).to_csv(A / "ambiguos.csv")
L = d[d.lisa == "LL"].groupby("ent").apply(R).round(2); L[L.municipios >= 10].to_csv(A / "ll_entidad.csv")
P = d[["pc1", "pc2"]].to_numpy(); s = silhouette_samples(P, d.km2); N["silueta_por_perfil"] = {p: float(s[d.km2 == p].mean()) for p in (1, 2)}; N["silueta_negativa"] = int((s < 0).sum())

# Confirmadas por 100 mil habitantes en todo el estado (incluye municipios con menos de 30 casos)
r = pd.read_csv(A.parent / "r1.csv", dtype={"cvegeo": str}); r["e"] = r.cvegeo.str[:2]; M = geometria()[0]; M["e"] = M.cvegeo.str[:2]; N["def_100k_estado"] = {e: float(1e5 * r[r.e == e].total_defunciones.sum() / M[M.e == e]["pob"].sum()) for e in ("07", "09", "20")}
# 7. Por año
q = pd.read_csv(A.parent / "r0_por_anio.csv"); c = q[q.poblacion == "02 confirmados"].set_index("archivo"); H = q[q.poblacion == "04 confirmados, hospitalizados"].set_index("archivo").n
pd.DataFrame({"casos": c.n, "edad": c.edad / c.n, "comorb": c.n_comorb / c.n, "severidad": c.severidad / c.n, "alta_pct": 100 * (c.n_sev2 + c.n_sev3) / c.n, "hosp_pct": 100 * H / c.n, "defunciones": c.defun, "letalidad": 100 * c.defun / c.n}).round(4).to_csv(A / "por_anio.csv")
(A / "adicional.json").write_text(json.dumps(N, indent=1))
