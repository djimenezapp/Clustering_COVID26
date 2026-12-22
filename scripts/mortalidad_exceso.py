"""M4: mortalidad en exceso 2020-2022 por municipio con las defunciones registradas del INEGI.

Uso: python scripts/mortalidad_exceso.py <r9.csv.gz> [salida]
Línea base 2015-2019: tendencia log-lineal por entidad, repartida con la proporción de cada municipio y contraída hacia su entidad (gamma-Poisson).
La población de cada año se toma constante (Censo 2020); la tendencia por entidad absorbe su cambio. Se valida prediciendo 2019 con 2015-2018.
"""
import sys
R9, OUT = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
from revision3_datos import *
from scipy.stats import spearmanr
SAL = Path(OUT) if OUT else A; q = pd.read_csv(R9, dtype={"cvegeo": str}); rng = np.random.default_rng(2022); S = 4000
Y = q.groupby(["cvegeo", "anio_ocur"]).n.sum().unstack(fill_value=0).reindex(columns=range(2015, 2023), fill_value=0); Y = Y[Y.index.isin(geo.index[geo["pob"] > 0])]; pob = geo["pob"].loc[Y.index].astype(float); ent = Y.index.str[:2]


def predecir(entrena, pred):
    """Simulaciones de las defunciones esperadas y predichas (municipio x año x simulación), sumadas en los años de pred."""
    mu = np.zeros((len(Y), S)); yp = np.zeros((len(Y), S)); t = np.array(entrena, float); c = t.mean(); X = np.c_[np.ones(len(t)), t - c]
    for e in np.unique(ent):
        i = np.flatnonzero(ent == e); y = Y.iloc[i][entrena].to_numpy(float); tot = y.sum(0); b = np.linalg.lstsq(X, np.log(tot), rcond=None)[0]; res = np.log(tot) - X @ b; s2 = max((res ** 2).sum() / (len(t) - 2), (1 / tot).mean()); L = np.linalg.cholesky(np.linalg.inv(X.T @ X) * s2)
        p = pob.iloc[i].to_numpy(); w = p / p.sum(); O = y.sum(1); Ei = tot.sum() * w; rr = O / Ei; v = max(np.average((rr - 1) ** 2, weights=Ei) - (1 / Ei * Ei / Ei.sum()).sum(), 1e-3); a = 1 / v
        lam = rng.gamma((O + a)[:, None], 1, (len(i), S)) / (Ei + a)[:, None]; lam = lam / (lam * w[:, None]).sum(0); bs = b[:, None] + L @ rng.normal(size=(2, S))
        d = max(((y - np.outer(O, tot / tot.sum())) ** 2 / np.maximum(np.outer(O, tot / tot.sum()), 1)).sum() / (y.size - len(i) - len(t) + 1), 1)          # dispersión anual por municipio
        for h in pred: m = np.exp(bs[0] + bs[1] * (h - c) + rng.normal(0, np.sqrt(s2), S)) * lam * w[:, None]; mu[i] += m; k = m / max(d - 1, 1e-6); yp[i] += rng.poisson(rng.gamma(np.maximum(k, 1e-9)) * max(d - 1, 1e-6)) if d > 1.01 else rng.poisson(m)
    return mu, yp


mu, yp = predecir([2015, 2016, 2017, 2018], [2019]); o = Y[2019].to_numpy(); lo, hi = np.quantile(yp, [.025, .975], 1); V = {"cobertura95_2019": ((o >= lo) & (o <= hi)).mean(), "observadas_2019": int(o.sum()), "esperadas_2019": mu.sum(0).mean(), "correlacion_2019": np.corrcoef(np.log(o + .5), np.log(mu.mean(1) + .5))[0, 1]}
P = [2020, 2021, 2022]; mu, yp = predecir([2015, 2016, 2017, 2018, 2019], P); o = Y[P].sum(axis=1).to_numpy(); ex = o[:, None] - yp; cert = q[(q.covid == 1) & q.anio_ocur.isin(P)].groupby("cvegeo").n.sum().reindex(Y.index, fill_value=0)
D = pd.DataFrame({"pob": pob, "observadas": o, "esperadas": mu.mean(1), "exceso": o - mu.mean(1), "exceso_li": np.quantile(ex, .025, 1), "exceso_ls": np.quantile(ex, .975, 1), "certificadas_covid": cert}); D["exceso_100k"] = 1e5 * D.exceso / D["pob"]; D["puntaje_p"] = 100 * D.exceso / D.esperadas
M = tabla().join(D.drop(columns="pob"), how="inner"); M["conf_100k"] = 1e5 * M.defunciones / M.pob_conapo; M["ent"] = M.index.str[:2]; D.join(M[["g_cinco", "g_edadcom", "pc_cinco"]]).round(3).to_csv(SAL / "m4_exceso_municipio.csv"); G = []


def fila(n, i):
    j = np.flatnonzero(np.isin(Y.index, M.index[i])); p = pob.iloc[j].sum(); e = 1e5 * ex[j].sum(0) / p; f = 1e5 * (o[j].sum() - mu[j].sum(0)) / p; G.append({"grupo": n, "municipios": len(j), "exceso_100k": f.mean(), "li": np.quantile(e, .025), "ls": np.quantile(e, .975), "certificadas_100k": 1e5 * cert.iloc[j].sum() / p, "confirmadas_dge_100k": 1e5 * M.defunciones[i].sum() / p})


fila("Todos", np.ones(len(M), bool)); [fila(f"P{g + 1} ({s})", (M[c] == g).to_numpy()) for s, c in (("cinco variables", "g_cinco"), ("edad y comorbilidades", "g_edadcom")) for g in (0, 1)]; gr = pd.qcut(M.marg, 5, labels=False); [fila(f"Marginación, quintil {k + 1}", (gr == k).to_numpy()) for k in range(5)]; fila("Chiapas", (M.ent == "07").to_numpy()); fila("Ciudad de México", (M.ent == "09").to_numpy())
G = pd.DataFrame(G); G.round(2).to_csv(SAL / "m4_exceso_grupos.csv", index=False); C = pd.DataFrame([{"variable": n, "spearman_exceso": spearmanr(M.exceso_100k, M[c])[0], "spearman_confirmadas": spearmanr(M.conf_100k, M[c])[0]} for n, c in (("PC1", "pc_cinco"), ("Registros evaluados", "l_reg"), ("Marginación", "marg"), ("Defunciones confirmadas", "conf_100k"))]); C.round(4).to_csv(SAL / "m4_correlaciones.csv", index=False)
pd.Series(V).round(4).to_csv(SAL / "m4_validacion_2019.csv", header=False); print(V); print(G.round(1).to_string()); print(C.round(2))
