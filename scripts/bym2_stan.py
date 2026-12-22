"""Comprueba scripts/bym2.py contra MCMC. Necesita cmdstanpy y CmdStan. Uso: python scripts/bym2_stan.py <carpeta de cmdstan>"""
import sys
ruta = sys.argv[1]
import shutil, tempfile
STAN = shutil.copy("scripts/bym2.stan", tempfile.mkdtemp())   # se compila fuera del repositorio
from revision3_datos import *
from bym2 import BYM2, estructura
import cmdstanpy
cmdstanpy.set_cmdstan_path(ruta); d = tabla(); W = grafo(d.index); R, lab, esc = estructura(W); n, tam = np.unique(lab, return_counts=True); X = np.column_stack([d.g_edadcom, z(d.l_neg), z(d.l_pob), z(d.marg), z(d.rural)]).astype(float); C = W.tocoo(); q = C.row < C.col
dat = {"n": len(d), "m": int(q.sum()), "a": (C.row[q] + 1).tolist(), "b": (C.col[q] + 1).tolist(), "y": d.defunciones.astype(int).tolist(), "lE": np.log(d.E).tolist(), "p": X.shape[1], "X": X.tolist(), "nc": len(n), "comp": (lab + 1).tolist(), "esc": [esc.get(c, 1.) for c in lab], "isla": [float(tam[c] == 1) for c in lab], "tam": tam.astype(float).tolist(), "tasa": float(-np.log(.01))}
f = cmdstanpy.CmdStanModel(stan_file=STAN).sample(dat, chains=4, parallel_chains=2, iter_warmup=1000, iter_sampling=1000, seed=7, adapt_delta=.95, max_treedepth=10, inits=0.1, show_console=True, refresh=50)
s = f.summary(percentiles=(2.5, 50, 97.5)); s = s.loc[[i for i in s.index if i.split("[")[0] in ("alpha", "beta", "sigma", "phi")]]; print(s.to_string()); print(f.diagnose()[-900:])
m = BYM2(d.defunciones, d.E, list(X.T), R).ajustar(); L = m.resumen(); s["laplace_media"] = [*m.beta.mean(0), L["sigma"], L["phi"]] if list(s.index)[0] == "alpha" else np.nan
s.to_csv(A / "r3_stan.csv"); a = s["R_hat"].max() if "R_hat" in s else None; print("Rhat máximo", a)
