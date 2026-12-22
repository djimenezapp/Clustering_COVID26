"""Tercera revisión, M2-C: escenarios simulados para saber qué produce por sí solo el acoplamiento entre casos, registros y letalidad.

NO son datos reales. Población y tamaños municipales son los observados; lo demás son supuestos, escritos en r3_simulacion_supuestos.csv.
"""
from revision3_datos import *
import statsmodels.api as sm
from evaluar_k import kmedias
rng = np.random.default_rng(2022); d = tabla(); g = r.groupby("grupo_edad")[["confirmados", "hospitalizados", "defunciones", "n_comorb", "edad"]].sum(); a22 = r[r.anio == 2022].groupby("grupo_edad").confirmados.sum(); mez = (a22 / a22.sum()).to_numpy(); P = d.pob_conapo.to_numpy(float); IA, DS = .6, .8
I = IA * P.sum() * mez; ps = np.minimum(g.hospitalizados / DS / I, .95).to_numpy(); pd_ = np.minimum(g.defunciones / g.hospitalizados, .95).to_numpy(); m0 = (g.confirmados.sum() - g.hospitalizados.sum()) / (I * (1 - ps)).sum(); n0 = d.negativos.sum() / P.sum(); em, ec = (g.edad / g.confirmados).to_numpy(), (g.n_comorb / g.confirmados).to_numpy()
SV, SH = float(np.std(d.l_neg)), .4
ESC = {"A. Same detection, same severity": (0, 0, 0), "B. Detection varies, same severity": (SV, 0, 0), "C. Same detection, severity varies": (0, SH, 0), "D. Both vary, independent": (SV, SH, 0), "E. Both vary, less detection where more severe": (SV, SH, -.5)}
pd.DataFrame([("tasa de ataque acumulada", IA), ("detección de casos graves", DS), ("detección media de casos no graves", m0), ("registros negativos por habitante", n0), ("desviación del logaritmo de la detección", SV), ("desviación del logaritmo de la gravedad", SH), ("réplicas", 300)], columns=["supuesto", "valor"]).round(4).to_csv(A / "r3_simulacion_supuestos.csv", index=False)


def razon(y, E, X):
    m = sm.GLM(y, sm.add_constant(np.column_stack(X)), family=sm.families.Poisson(), offset=np.log(E)).fit(); return np.exp(m.params[1])


F = []
for n, (sv, sh, rho) in ESC.items():
    for _ in range(300):
        u = rng.normal(size=len(P)); w = rho * u + np.sqrt(1 - rho ** 2) * rng.normal(size=len(P)); inf = rng.poisson((IA * P * np.exp(rng.normal(-.02, .2, len(P))))[:, None] * mez)
        grave = rng.binomial(inf, np.minimum(ps * np.exp(sh * w - sh ** 2 / 2)[:, None], .95)); cs = rng.binomial(grave, DS); cm = rng.binomial(inf - grave, np.minimum(m0 * np.exp(sv * u - sv ** 2 / 2), .95)[:, None]); D = rng.binomial(cs, pd_); C = cs + cm; N_ = rng.poisson(P * n0 * np.exp(sv * u - sv ** 2 / 2 + rng.normal(0, .3, len(P))))
        ok = C.sum(1) >= 30; C, D, cs, N_, p = C[ok], D[ok], cs[ok], N_[ok], P[ok]; c = C.sum(1); q = pd.DataFrame({"a": C @ em / c + rng.normal(0, 16, len(c)) / np.sqrt(c), "b": rng.poisson(C @ ec) / c}); g_, _ = perfil(q, ["a", "b"], True); E = C @ (D.sum(0) / C.sum(0)); y = D.sum(1).astype(float); lp = z(np.log(p)); V = z(np.log((c + N_) / p)); NN = z(np.log((N_ + 1) / p))
        F.append({"escenario": n, "p2_pct": 100 * g_.mean(), "cruda": razon(y, c * y.sum() / c.sum(), [g_]), "edad": razon(y, E, [g_]), "registros": razon(y, E, [g_, V, lp]), "negativos": razon(y, E, [g_, NN, lp])})
F = pd.DataFrame(F); S = F.groupby("escenario").agg(["median", lambda v: v.quantile(.025), lambda v: v.quantile(.975)]); S.columns = [f"{a}_{b}" for a in F.columns[1:] for b in ("med", "li", "ls")]; S.round(3).to_csv(A / "r3_simulacion.csv"); print(S.round(2).T.to_string())
