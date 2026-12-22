"""Revisión M1, segunda parte: ¿qué tanto del perfil es permanente?

Uso: python scripts/revision_m1_detalle.py   (después de revision_m1_m4.py)
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
from esda.moran import Moran
from libpysal.weights import w_subset
from scipy.stats import spearmanr
from sklearn.metrics import adjusted_rand_score
sys.argv = [sys.argv[0], "resultados/nacional_2020_2022"]
import revision_m1_m4 as T
import revision_m2_m3_m6 as R
from analisis_final import contiguidad

A, VARS, r, N = R.A, T.VARS, T.r, {}; AN = (2020, 2021, 2022); rng = np.random.default_rng(2022)
B = pd.read_csv(A.parent / "r2.csv"); de = {q: float(np.sqrt(np.average((w.valor - np.average(w.valor, weights=w.n)) ** 2, weights=w.n))) for q, w in B.groupby("variable")}
X = {a: T.indicadores(r[r.anio == a]) for a in AN}


def pc1(x):
    m, s, V = T.referencia(x); return pd.Series((x[VARS].to_numpy(float) - m) / s @ V[0], x.index)


def ruido(x, n):
    """Indicadores con el error de muestreo de n casos por municipio."""
    q = x[VARS].to_numpy(float).copy(); e = lambda: rng.normal(size=len(n)) / np.sqrt(n); v = lambda m, D: np.sqrt(np.maximum(m, .02) * D)
    q[:, 0] += de["edad"] * e(); q[:, 1] += v(q[:, 1], de["n_comorb"] ** 2 / .4071) * e(); q[:, 2] += v(q[:, 2], de["severidad"] ** 2 / .0909) * e(); q[:, 3] = rng.binomial(n, q[:, 3]) / n; q[:, 4] = rng.binomial(n, q[:, 4]) / n
    return pd.DataFrame(q, x.index, VARS)


# 1. Persistencia entre años, y la que habría si los municipios no cambiaran y solo hubiera error de muestreo
F = []; geo = R.geo.set_index("cvegeo")
for a, b in ((2020, 2021), (2021, 2022), (2020, 2022)):
    for minimo in (30, 100, 300):
        j = X[a].index[X[a].casos >= minimo].intersection(X[b].index[X[b].casos >= minimo]); u, v = X[a].loc[j], X[b].loc[j]; ga, gb = (T.agrupar(x.assign())[0] for x in (u, v)); rho = spearmanr(pc1(u), pc1(v))[0]; S = []
        for _ in range(60):
            # cada año se simula desde el mismo municipio (promedio de los dos años) con su propio número de casos
            base = pd.DataFrame({c: (u[c] * u.casos + v[c] * v.casos) / (u.casos + v.casos) for c in VARS}); q = [ruido(base, x.casos.to_numpy().astype(int)) for x in (u, v)]; p = [pc1(t) for t in q]
            S.append((spearmanr(*p)[0], adjusted_rand_score(*[(t > np.quantile(t, 1 - (g == 2).mean())) for t, g in zip(p, (ga, gb))])))
        F.append({"de": a, "a": b, "minimo": minimo, "municipios": len(j), "ari": adjusted_rand_score(ga, gb), "rho_pc1": rho, "ari_sin_cambio": np.mean([s[1] for s in S]), "rho_sin_cambio": np.mean([s[0] for s in S]), "p2_ambos": int(((ga == 2) & (gb == 2)).sum()), "p2_esperado_azar": (ga == 2).sum() * (gb == 2).sum() / len(j)})
pd.DataFrame(F).round(4).to_csv(A / "m1_persistencia.csv", index=False); print(pd.DataFrame(F).round(3).to_string())
j = X[2020].index.intersection(X[2021].index).intersection(X[2022].index); g = pd.DataFrame({a: T.perf[f"{a} propio"][j] for a in AN}); N["tres_anios"] = {"municipios": len(j), "veces_en_p2": (g == 2).sum(axis=1).value_counts().sort_index().to_dict()}
# 2. Autocorrelación espacial por año
M = []
for a in AN:
    p = pc1(X[a]); W = contiguidad(geo.loc[p.index].reset_index()); k = [i for i in range(len(p)) if i not in W.islands]; W = w_subset(W, k, silence_warnings=True); W.transform = "r"; np.random.seed(2022); m = Moran(p.to_numpy()[k], W, permutations=9999); M.append({"anio": a, "municipios": len(k), "I": m.I, "p": m.p_sim})
pd.DataFrame(M).round(4).to_csv(A / "m1_moran_anio.csv", index=False); print(pd.DataFrame(M))
# 3. Perfiles sin el efecto de la mezcla de años: cada indicador menos el valor esperado por los años de sus casos
c = list(T.SUM.values()); nac = r.groupby("anio")[c + ["confirmados"]].sum(); nac = nac[c].div(nac.confirmados, axis=0); q = r.groupby(["cvegeo", "anio"])[c + ["confirmados"]].sum().reset_index(); E = q[["cvegeo"]].copy()
for k in c: E[k] = q.confirmados * q.anio.map(nac[k])
E = E.groupby("cvegeo").sum(); todo = T.todo; adj = todo.copy()
for v, k in T.SUM.items(): adj[v] = todo[v] - E[k].loc[todo.index] / todo.casos + nac[k].mean()
G2 = T.agrupar(adj)[0]; G = T.G; d = pd.DataFrame({"g": G, "g2": G2}); N["ajustado_por_anio"] = {"p2": int((G2 == 2).sum()), "igual_pct": 100 * float((G == G2).mean()), "ari": float(adjusted_rand_score(G, G2)), "rho_pc1": float(spearmanr(pc1(todo), pc1(adj))[0])}
pr = q.pivot(index="cvegeo", columns="anio", values="confirmados").fillna(0).loc[todo.index]; N["pct_casos_2020_por_perfil"] = {int(p): (100 * pr[G == p].div(pr[G == p].sum(axis=1), axis=0)).median().round(2).to_dict() for p in (1, 2)}
# 4. Razón de mortalidad estandarizada por año y edad (cuasi-Poisson), con pruebas por habitante en vez de incidencia
h = R.h.set_index("cvegeo"); e = T.e.loc[h.index]; m5 = pd.read_csv("datos_externos/marginacion_2020.csv", dtype={"cvegeo": str}).set_index("cvegeo").loc[h.index]; z = R.z; pru = z(np.log10(T.D.evaluadas_100k.loc[h.index])); pos = z(T.D.positividad.loc[h.index]); pob = z(np.log10(h["pob"])); ent = h.index.str[:2].to_numpy(); F = []
h["g3"] = G2.loc[h.index]; SETS = {**{n: f"g{i}" for i, n in enumerate(R.SETS)}, "Profiles adjusted for year": "g3"}
W = contiguidad(geo.loc[h.index].reset_index()); kk = [i for i in range(len(h)) if i not in W.islands]; W = w_subset(W, kk, silence_warnings=True); W.transform = "r"


def poisson(y, esp, P, C):
    X_ = sm.add_constant(np.column_stack([P, *C])); m = sm.GLM(y, X_, family=sm.families.Poisson(), offset=np.log(esp)).fit(); mu = np.asarray(m.mu); res = (y - mu) / np.sqrt(mu); phi = (res ** 2).sum() / (len(y) - X_.shape[1]); I = np.linalg.inv((X_ * mu[:, None]).T @ X_); U = X_ * (y - mu)[:, None]; S = np.array([U[ent == q].sum(0) for q in np.unique(ent)]); K = len(S); ec = np.sqrt((I @ (S.T @ S) @ I)[1, 1] * K / (K - 1)); b = m.params[1]; ee = np.sqrt(phi * I[1, 1]); np.random.seed(2022); mo = Moran((res / np.sqrt(phi))[kk], W, permutations=9999)
    global RES; RES = np.zeros(len(y)); RES[kk] = W.sparse @ (res / np.sqrt(phi))[kk]  # residuo medio de los vecinos
    return {"razon": np.exp(b), "li": np.exp(b - 1.96 * ee), "ls": np.exp(b + 1.96 * ee), "li_ent": np.exp(b - 2.04 * ec), "ls_ent": np.exp(b + 2.04 * ec), "moran_res": mo.I, "p_moran": mo.p_sim}


y = e.defunciones.to_numpy(float); cr = e.confirmados * e.defunciones.sum() / e.confirmados.sum()
for n, g_ in SETS.items():
    P = (h[g_] == 2).astype(float).to_numpy()
    for mn, esp, C in (("Crude", cr, []), ("Standardized by year", e.esp_anio, []), ("Standardized by year and age", e.esp_anio_edad, []), ("+ incidence and population", e.esp_anio_edad, [z(np.log10(h.incidencia)), pob]), ("+ testing and population", e.esp_anio_edad, [pru, pob]), ("+ marginalization and rurality", e.esp_anio_edad, [z(-m5.marginacion), z(m5.loc5000)]), ("+ testing, population, marginalization, and rurality", e.esp_anio_edad, [pru, pob, z(-m5.marginacion), z(m5.loc5000)])): F.append({"perfiles": n, "modelo": mn, **poisson(y, esp.to_numpy(float), P, C)})
    F.append({"perfiles": n, "modelo": "+ spatial term", **poisson(y, esp.to_numpy(float), P, [*C, z(RES.copy())])})
pd.DataFrame(F).round(4).to_csv(A / "m1_estandarizada_modelos.csv", index=False); print(pd.DataFrame(F).round(3).to_string())
# 4b. Fuera de tiempo: perfil de un año contra las defunciones de otro, estandarizadas por edad dentro del año
tasa = r.groupby(["anio", "grupo_edad"])[["defunciones", "confirmados"]].sum(); tasa = (tasa.defunciones / tasa.confirmados).rename("t"); t = r.join(tasa, on=["anio", "grupo_edad"]); t["esp"] = t.confirmados * t.t; t = t.groupby(["anio", "cvegeo"])[["defunciones", "esp"]].sum(); F = []
for a, b in ((2020, 2020), (2020, 2021), (2021, 2021), (2021, 2022), (2020, 2022), (2022, 2022), (0, 2020), (0, 2021), (0, 2022)):
    ga = T.G if a == 0 else T.perf[f"{a} propio"]; q = t.loc[b]; q = q[q.esp > 0]; j = ga.index.intersection(q.index); P = (ga[j] == 2).astype(float).to_numpy(); y_, es = q.loc[j].defunciones.to_numpy(float), q.loc[j].esp.to_numpy(float); m = sm.GLM(y_, sm.add_constant(P), family=sm.families.Poisson(), offset=np.log(es)).fit(); phi = ((y_ - m.mu) ** 2 / m.mu).sum() / (len(j) - 2); ee = m.bse[1] * np.sqrt(phi / m.scale); F.append({"perfil_de": a or "periodo", "defunciones_de": b, "municipios": len(j), "razon": np.exp(m.params[1]), "li": np.exp(m.params[1] - 1.96 * ee), "ls": np.exp(m.params[1] + 1.96 * ee)})
pd.DataFrame(F).round(4).to_csv(A / "m1_fuera_de_tiempo.csv", index=False); print(pd.DataFrame(F).round(2).to_string())
N["spearman_pruebas"] = {k: float(spearmanr(T.D.evaluadas_100k.loc[h.index], v)[0]) for k, v in (("incidencia", h.incidencia), ("pc1", pc1(todo)[h.index]), ("marginacion", -m5.marginacion))}
for a, b in ((2020, 2021), (2021, 2022)):
    j = X[a].index.intersection(X[b].index); N[f"rho_variables_{a}_{b}"] = {v: float(spearmanr(X[a].loc[j, v], X[b].loc[j, v])[0]) for v in VARS}
# 5. Pruebas y positividad por cuartil de personas evaluadas
D = T.D.dropna(subset=["evaluadas_100k"]).join(todo[["casos", "def_"]]); D["q"] = pd.qcut(D.evaluadas_100k, 4, labels=[1, 2, 3, 4]); Q = D.groupby("q", observed=True).apply(lambda t: pd.Series({"municipios": len(t), "evaluadas": t.evaluadas_100k.median(), "positividad": t.positividad.median(), "p2_pct": 100 * (t.perfil == 2).mean(), "letalidad": 100 * t.def_.sum() / t.casos.sum()})); Q.round(3).to_csv(A / "m5_pruebas_cuartil.csv"); print(Q)
N["positividad_agregada"] = {int(p): float(100 * T.g.confirmados[G == p].sum() / (T.g.confirmados[G == p].sum() + T.g.negativos[G == p].sum())) for p in (1, 2)}
yr = r[r.cvegeo.isin(todo.index)].assign(p=lambda t: t.cvegeo.map(G)).groupby(["anio", "p"])[["confirmados", "negativos", "registros", "defunciones"]].sum(); yr["positividad"] = 100 * yr.confirmados / (yr.confirmados + yr.negativos); yr["letalidad"] = 100 * yr.defunciones / yr.confirmados; yr.round(3).to_csv(A / "m5_pruebas_anio.csv"); print(yr)
(A / "m1_detalle.json").write_text(json.dumps(N, indent=1)); print(json.dumps(N, indent=0))
