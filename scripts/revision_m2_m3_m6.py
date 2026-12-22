"""Revisión: regresión sin circularidad (M2), dependencia espacial de los residuos (M3) y gradiente frente a clases (M6).

Uso: python scripts/revision_m2_m3_m6.py   (después de analisis_final.py)
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
from esda.moran import Moran
from libpysal.weights import w_subset
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.mixture import GaussianMixture
from analisis_final import VARS, contiguidad, geometria, ordenar
from evaluar_k import base, kmedias

A = Path("resultados/nacional_2020_2022/articulo"); N = {}
geo = geometria()[0]; d = pd.read_csv(A / "municipios.csv", dtype={"cvegeo": str}).merge(geo[["cvegeo", "pob"]], on="cvegeo")
d.loc[~(d["pob"] > 0), "pob"] = np.nan; z = lambda x: (x - np.mean(x)) / np.std(x)


def componentes(cols, t=d):
    X = t[cols].to_numpy(float); Z = (X - X.mean(0)) / X.std(0); _, S, V = np.linalg.svd(Z, full_matrices=False); V = V * np.sign(V.sum(1))[:, None]; return Z, Z @ V.T, S ** 2 / (S ** 2).sum()


def perfil(cols):
    Z, P, _ = componentes(cols); g = kmedias(P[:, :2] if len(cols) > 2 else Z, 2)[0]; return ordenar(g, d, 2)[0][g], P[:, 0]


SETS = {"Main profiles (five variables)": VARS, "Profiles without case-fatality": VARS[:4], "Profiles from age and comorbidities": VARS[:2]}
for i, (n, c) in enumerate(SETS.items()): d[f"g{i}"], d[f"s{i}"] = perfil(c)
h = d.dropna(subset=["pob"]).reset_index(drop=True); W = contiguidad(geo.set_index("cvegeo").loc[h.cvegeo].reset_index()); keep = [i for i in range(len(h)) if i not in W.islands]; W = w_subset(W, keep, silence_warnings=True); W.transform = "r"
N["m3_n"] = len(keep); WD = W.sparse
Y = np.c_[h.total_defunciones, h.total_casos - h.total_defunciones].astype(float); t = Y.sum(1); ent = h.cvegeo.str[:2].to_numpy()
CTRL = {"Unadjusted": [], "Adjusted for incidence and population": [z(np.log10(h.incidencia)), z(np.log10(h["pob"]))]}


def ajustar(X):
    """Binomial con dispersión de Pearson; intervalos agrupados por entidad y Moran de los residuos."""
    X = sm.add_constant(np.column_stack(X)); G = sm.GLM(Y, X, family=sm.families.Binomial()); m = G.fit(); mu = m.mu; gl = len(t) - X.shape[1]
    r = (Y[:, 0] - t * mu) / np.sqrt(t * mu * (1 - mu)); phi = (r ** 2).sum() / gl; ee = m.bse[1] * np.sqrt(phi)
    # sándwich agrupado por entidad: permite cualquier dependencia espacial dentro del estado
    A_ = np.linalg.inv((X * (t * mu * (1 - mu))[:, None]).T @ X); U = X * (Y[:, 0] - t * mu)[:, None]; S = np.array([U[ent == e].sum(0) for e in np.unique(ent)]); k = len(S); ec = np.sqrt((A_ @ (S.T @ S) @ A_)[1, 1] * k / (k - 1))
    np.random.seed(2022); M = Moran((r / np.sqrt(phi))[keep], W, permutations=9999); b = m.params[1]
    return {"or": np.exp(b), "li": np.exp(b - 1.96 * ee), "ls": np.exp(b + 1.96 * ee), "li_ent": np.exp(b - 2.04 * ec), "ls_ent": np.exp(b + 2.04 * ec), "dispersion": phi, "moran_res": M.I, "p_moran": M.p_sim, "n": len(t)}, m, r / np.sqrt(phi)


F = []
for i, n in enumerate(SETS):
    for cn, C in CTRL.items(): F.append({"perfiles": n, "modelo": cn, **ajustar([(h[f"g{i}"] == 2).astype(float), *C])[0]})
# M3: término espacial (promedio de los residuos de los vecinos, a partir del modelo sin él)
E = []
for i, n in enumerate(SETS):
    X = [(h[f"g{i}"] == 2).astype(float), *CTRL["Adjusted for incidence and population"]]; r = ajustar(X)[2]
    from libpysal.weights import w_subset as _w
    aut = np.zeros(len(h)); aut[keep] = WD @ r[keep]
    E.append({"perfiles": n, "modelo": "Adjusted + spatial term", **ajustar([*X, aut])[0]})
pd.DataFrame(F + E).round(4).to_csv(A / "m2_m3_regresion.csv", index=False)
print(pd.DataFrame(F + E).round(3).to_string())

# M6. ¿Qué agregan las clases al gradiente?
Z, P, v = componentes(VARS); g = d.km2.to_numpy(); C = np.sort(d.pc1.to_numpy()); u = (C[1:] + C[:-1]) / 2
ac = [((d.pc1 > q).astype(int) + 1 == g).mean() for q in u]; N["umbral_pc1"] = float(u[int(np.argmax(ac))]); N["umbral_acuerdo_pct"] = 100 * float(max(ac))
s = Z.mean(1); u2 = np.sort(s); N["promedio_simple_acuerdo_pct"] = 100 * float(max(((s > q).astype(int) + 1 == g).mean() for q in u2)); N["promedio_simple_corr_pc1"] = float(np.corrcoef(s, d.pc1)[0, 1]); N["valores_propios"] = (5 * v).tolist()
P2 = P[:, :2]; M6 = []
for n, f in {"K-means": lambda k: kmedias(P2, k)[0], "Ward": lambda k: fcluster(linkage(P2, "ward"), k, "maxclust") - 1, "Gaussian mixture": lambda k: GaussianMixture(k, n_init=20, random_state=1).fit(P2).predict(P2)}.items():
    for k in (2, 3):
        q = f(k); q = ordenar(q, d, k)[0][q]; ref = d[f"km{k}"]; M6.append({"metodo": n, "k": k, "p_mayor": int((q == k).sum()), "silueta": silhouette_score(P2, q), "db": davies_bouldin_score(P2, q), "ch": calinski_harabasz_score(P2, q), "igual_pct": 100 * (q == ref).mean(), "ari": adjusted_rand_score(q, ref), "let_mayor": 100 * d.total_defunciones[q == k].sum() / d.total_casos[q == k].sum()})
pd.DataFrame(M6).round(4).to_csv(A / "m6_metodos.csv", index=False); print(pd.DataFrame(M6).round(3).to_string())
N["bic_gmm"] = {k: float(GaussianMixture(k, n_init=20, random_state=1).fit(P2).bic(P2)) for k in range(1, 8)}
# Utilidad: ¿cuánto de una variable que no entró al modelo recupera cada representación? (R2 de rangos)
from scipy.stats import rankdata
U = []
for n, y in {"Confirmed incidence": h.incidencia, "Hospitalized proportion": h.p_hospitalizado, "Population (log)": np.log(h["pob"])}.items():
    y = rankdata(y); R2 = lambda X: float(sm.OLS(y, sm.add_constant(np.column_stack(X))).fit().rsquared)
    U.append({"variable": n, "pc1": R2([rankdata(h.pc1)]), "dos": R2([(h.km2 == 2) * 1.0]), "tres": R2([(h.km3 == 2) * 1.0, (h.km3 == 3) * 1.0]), "difusa": R2([rankdata(h.u_alto2)])})
pd.DataFrame(U).round(4).to_csv(A / "m6_utilidad.csv", index=False); print(pd.DataFrame(U).round(3))

# Redundancia entre severidad media y alta severidad, e incertidumbre por muestreo de los indicadores
x = VARS.index("p_alta_severidad"); r2 = [float(sm.OLS(Z[:, j], sm.add_constant(np.delete(Z, j, 1))).fit().rsquared) for j in range(5)]; N["vif"] = {c: 1 / (1 - r) for c, r in zip(VARS, r2)}
B = pd.read_csv("resultados/nacional_2020_2022/r2.csv"); de = {q: float(np.sqrt(np.average((w.valor - np.average(w.valor, weights=w.n)) ** 2, weights=w.n))) for q, w in B.groupby("variable")}
rng = np.random.default_rng(2022); n = d.total_casos.to_numpy(); X = d[VARS].to_numpy(float); V = np.linalg.svd(Z, full_matrices=False)[2][:2]; V = V * np.sign([V[0].sum(), V[1][0]])[:, None]; CE = np.array(json.loads((A / "numeros.json").read_text())["centros_km2"]); ig = np.zeros(len(n)); PCs = []
vi = lambda m, D: np.sqrt(np.maximum(m, .02) * D)   # varianza proporcional a la media, con la dispersión nacional por paciente
Dc, Ds = de["n_comorb"] ** 2 / .4071, de["severidad"] ** 2 / .0909
for _ in range(1000):
    q = X.copy(); e = lambda: rng.normal(size=len(n)) / np.sqrt(n); q[:, 0] += de["edad"] * e(); q[:, 1] += vi(X[:, 1], Dc) * e(); q[:, 2] += vi(X[:, 2], Ds) * e(); q[:, 3] = rng.binomial(n, X[:, 3]) / n; q[:, 4] = rng.binomial(n, X[:, 4]) / n
    p = (q - X.mean(0)) / X.std(0) @ V.T; PCs.append(p[:, 0]); ig += ((p[:, None] - CE) ** 2).sum(2).argmin(1) + 1 == g
ig = 100 * ig / 1000; N["muestreo"] = {"media_pct": float(ig.mean()), "n30_99_pct": float(ig[n < 100].mean()), "n100_pct": float(ig[n >= 100].mean()), "menos_80": int((ig < 80).sum()), "ee_pc1_mediana": float(np.median(np.std(PCs, 0))), "ee_pc1_mediana_n30_99": float(np.median(np.std(PCs, 0)[n < 100])), "n30_99": int((n < 100).sum())}
pd.DataFrame({"cvegeo": d.cvegeo, "conserva_perfil_pct": ig.round(1), "ee_pc1": np.std(PCs, 0).round(3)}).to_csv(A / "incertidumbre.csv", index=False)
(A / "m6.json").write_text(json.dumps(N, indent=1)); print(json.dumps(N))
