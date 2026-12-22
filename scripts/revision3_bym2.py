"""Tercera revisión, M1 y M2: BYM2 con perfiles no circulares, medidas de vigilancia, sensibilidad, prueba temporal y validación por bloques.

Uso: python scripts/revision3_bym2.py [principal|temporal|bloques]
"""
import sys
PARTE = sys.argv[1] if len(sys.argv) > 1 else "principal"
from revision3_datos import *
from bym2 import BYM2, estructura
from esda.moran import Moran
from libpysal.weights import WSP
from scipy.special import gammaln, logsumexp

SETS = {"Age and comorbidities": "edadcom", "Without case-fatality": "sinlet", "Five variables (circular)": "cinco"}
V = {"Records evaluated": "l_reg", "Negative records": "l_neg", "Non-confirmed records": "l_noconf", "Confirmed proportion": "prop_conf"}


def diag(m, d, W):
    """WAIC, cobertura predictiva y Moran de los residuos."""
    rng = np.random.default_rng(1); k = rng.choice(len(m.w), 1500, p=m.w); f = m.F[k] + rng.normal(size=(1500, m.n)) * np.sqrt(np.maximum(m.D[k], 0)); lm = m.lE + f; ll = m.y * lm - np.exp(lm) - gammaln(m.y + 1)
    lppd = logsumexp(ll, 0) - np.log(1500); pw = ll.var(0); yr = rng.poisson(np.exp(lm)); lo, hi = np.quantile(yr, [.025, .975], axis=0); mu = np.exp(lm).mean(0); res = (m.y - mu) / np.sqrt(mu)
    c = np.asarray(W.sum(1)).ravel() > 0; w = WSP(W[c][:, c]).to_W(silence_warnings=True); w.transform = "r"; np.random.seed(2022); M = Moran(res[c], w, permutations=999)
    return {"waic": -2 * (lppd - pw).sum(), "p_waic": pw.sum(), "cobertura95": ((m.y >= lo) & (m.y <= hi)).mean(), "moran_res": M.I, "p_moran": M.p_sim}


def fit(n, y, E, X, R, W, d, **k):
    m = BYM2(y, E, [np.asarray(v, float) for v in X], R, **k).ajustar(detalle=True); o = {**n, "municipios": len(y), **m.resumen(), **diag(m, d, W)}; print({a: (round(float(b), 3) if not isinstance(b, str) else b) for a, b in o.items() if a not in ("lml", "p_waic")}, flush=True); return o, m


if PARTE == "principal":
    d = tabla(); W = grafo(d.index); R, lab, esc = estructura(W); n, c = np.unique(lab, return_counts=True); F = []
    pd.DataFrame([{"nodos": len(d), "aristas": W.nnz // 2, "componentes": len(n), "islas": int((c == 1).sum()), "mayor_componente": c.max(), "vecinos_media": W.nnz / len(d), "factor_escala": max(esc.values()), "D_total": d.defunciones.sum(), "E_total": d.E.sum(), "D_mayor_que_C": int((d.defunciones > d.confirmados).sum())}]).to_csv(A / "r3_grafo.csv", index=False)
    d.round(6).to_csv(A / "r3_tabla.csv"); y, E = d.defunciones, d.E; P = z(d.l_pob); MR = [z(d.marg), z(d.rural)]
    for s, c in SETS.items():
        g = d["g_" + c]
        F.append(fit({"perfiles": s, "modelo": "IID", "vigilancia": ""}, y, E, [g], R, W, d, modelo="iid")[0]); F.append(fit({"perfiles": s, "modelo": "BYM2", "vigilancia": ""}, y, E, [g], R, W, d)[0])
        for n, v in V.items(): F.append(fit({"perfiles": s, "modelo": "BYM2 + surveillance, population", "vigilancia": n}, y, E, [g, z(d[v]), P], R, W, d)[0])
        for n in ("Records evaluated", "Negative records"): F.append(fit({"perfiles": s, "modelo": "BYM2 complete", "vigilancia": n}, y, E, [g, z(d[V[n]]), P, *MR], R, W, d)[0])
        pd.DataFrame(F).round(5).to_csv(A / "r3_bym2.csv", index=False)
    for s, c in (("Gradient, age and comorbidities", "edadcom"), ("Gradient, without case-fatality", "sinlet")):
        g = z(d["pc_" + c]); F.append(fit({"perfiles": s, "modelo": "BYM2", "vigilancia": ""}, y, E, [g], R, W, d)[0])
        for n in ("Records evaluated", "Negative records"): F.append(fit({"perfiles": s, "modelo": "BYM2 complete", "vigilancia": n}, y, E, [g, z(d[V[n]]), P, *MR], R, W, d)[0])
    pd.DataFrame(F).round(5).to_csv(A / "r3_bym2.csv", index=False); S = []; X = [d.g_edadcom, z(d.l_neg), P, *MR]; o, m = fit({"caso": "Main specification"}, y, E, X, R, W, d); S.append(o)
    pd.DataFrame({"termino": ["alpha", "profile", "negative_records", "population", "marginalization", "rurality"], "media": m.beta.mean(0), "li": np.quantile(m.beta, .025, 0), "ls": np.quantile(m.beta, .975, 0)}).round(4).to_csv(A / "r3_coeficientes.csv", index=False)
    for n, k in (("Prior P(sigma>0.5)=0.01", {"U": .5}), ("Prior P(sigma>3)=0.01", {"U": 3.}), ("Uniform prior on phi", {"phi_ab": (1., 1.)})): S.append(fit({"caso": n}, y, E, X, R, W, d, **k)[0])
    W6 = grafo(d.index, "knn"); S.append(fit({"caso": "Six nearest neighbors"}, y, E, X, estructura(W6)[0], W6, d)[0])
    q = d.confirmados >= 100; dq = d[q]; Wq = grafo(dq.index); S.append(fit({"caso": "At least 100 cases"}, dq.defunciones, dq.E, [dq.g_edadcom, z(dq.l_neg), z(dq.l_pob), z(dq.marg), z(dq.rural)], estructura(Wq)[0], Wq, dq)[0])
    pd.DataFrame(S).round(5).to_csv(A / "r3_sensibilidad.csv", index=False)

if PARTE == "temporal":      # perfil y vigilancia del año t, defunciones del año t+1; PCA y escalado solo con datos de t
    F = []
    for a in (2020, 2021):
        xt = T.indicadores(r[r.anio == a]); dt = tabla((a,), xt); s = tabla((a + 1,), xt)[["defunciones", "E"]].rename(columns={"defunciones": "y1", "E": "E1"}); d = dt.join(s, how="inner"); d = d[d.E1 > 0]; W = grafo(d.index); R = estructura(W)[0]; smr = z(np.log((d.defunciones + 1) / (d.E + 1)))
        for n, X in (("Profile", [d.g_edadcom]), ("Profile + negative records, population", [d.g_edadcom, z(d.l_neg), z(d.l_pob)]), ("Gradient (1 SD)", [z(d.pc_edadcom)]), ("Gradient + negative records, population", [z(d.pc_edadcom), z(d.l_neg), z(d.l_pob)]), ("Previous standardized ratio (1 SD)", [smr])):
            F.append(fit({"de": str(a), "a": str(a + 1), "predictor": n}, d.y1, d.E1, X, R, W, d)[0])
        pd.DataFrame(F).round(5).to_csv(A / "r3_temporal.csv", index=False)

if PARTE == "bloques":       # se ocultan bloques de municipios vecinos y se predicen
    from sklearn.cluster import KMeans
    d = tabla(); W = grafo(d.index); R = estructura(W)[0]; xy = geo.loc[d.index].to_crs(6372).centroid; b = KMeans(20, random_state=2022, n_init=10).fit_predict(np.c_[xy.x, xy.y]); P = z(d.l_pob); F = []; rng = np.random.default_rng(3)
    for n, X, mod in (("Intercept", [], "bym2"), ("Profile", [d.g_edadcom], "bym2"), ("Profile, IID", [d.g_edadcom], "iid"), ("Profile + negative records, population", [d.g_edadcom, z(d.l_neg), P], "bym2"), ("Complete", [d.g_edadcom, z(d.l_neg), P, z(d.marg), z(d.rural)], "bym2"), ("Complete with gradient", [z(d.pc_edadcom), z(d.l_neg), P, z(d.marg), z(d.rural)], "bym2")):
        m = BYM2(d.defunciones, d.E, [np.asarray(v, float) for v in X], R, modelo=mod).ajustar(malla=3); j = m.w.argmax(); sig, phi = np.exp(m.PT[j, 0]), (1 / (1 + np.exp(-m.PT[j, 1])) if mod == "bym2" else 0.); y, lE = m.y.copy(), m.lE.copy(); L = np.empty(len(d)); C = np.empty(len(d)); e = np.empty(len(d))
        for q in range(20):
            o = b == q; m.y, m.lE = np.where(o, 0, y), np.where(o, -30, lE); m.f0 = np.where(o, 0, m.F[j]); f, a, _, K = m.laplace(sig, phi); w = np.exp(m.lE + f); Li = np.linalg.solve(np.eye(m.n) + np.sqrt(w)[:, None] * K * np.sqrt(w), np.sqrt(w)[:, None] * K[:, o]); v = np.diag(K)[o] - ((np.sqrt(w)[:, None] * K[:, o]) * Li).sum(0)
            s = f[o] + rng.normal(size=(4000, o.sum())) * np.sqrt(np.maximum(v, 0)); lm = lE[o] + s; ll = y[o] * lm - np.exp(lm) - gammaln(y[o] + 1); L[o] = logsumexp(ll, 0) - np.log(4000); yr = rng.poisson(np.exp(lm)); lo, hi = np.quantile(yr, [.025, .975], axis=0); C[o] = (y[o] >= lo) & (y[o] <= hi); e[o] = np.abs(np.log((y[o] + .5) / np.exp(lE[o])) - f[o])
        F.append({"modelo": n, "estructura": mod, "bloques": 20, "log_puntaje_medio": L.mean(), "cobertura95": C.mean(), "error_abs_mediano_log": np.median(e)}); print(F[-1], flush=True)
    pd.DataFrame(F).round(5).to_csv(A / "r3_bloques.csv", index=False)
