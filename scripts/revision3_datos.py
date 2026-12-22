"""Tabla municipal común para la tercera revisión: defunciones, esperadas, perfiles, vigilancia y grafo de contigüidad."""
import contextlib
import io
import os
import sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
from pathlib import Path
import numpy as np
import pandas as pd
sys.argv = [sys.argv[0], "resultados/nacional_2020_2022"]
with contextlib.redirect_stdout(io.StringIO()):
    import revision_m1_m4 as T
    from analisis_final import contiguidad, geometria
from libpysal.weights import KNN

A = Path("resultados/nacional_2020_2022/articulo"); VARS = T.VARS; r = T.r
z = lambda x: ((np.asarray(x, float) - np.mean(x)) / np.std(x)); geo = geometria()[0].set_index("cvegeo")


def pc1(x, cols):
    X = x[cols].to_numpy(float); Z = (X - X.mean(0)) / X.std(0); V = np.linalg.svd(Z, full_matrices=False)[2][:2]; V = V * np.sign([V[0].sum(), V[1][0]])[:, None]; return Z @ V.T


def perfil(x, cols, rapido=False):
    from evaluar_k import kmedias; from sklearn.cluster import KMeans
    P = pc1(x, cols); g = (KMeans(2, n_init=3, random_state=0).fit_predict(P) if rapido else kmedias(P, 2)[0]); alto = np.argmax([P[g == j, 0].mean() for j in (0, 1)]); return (g == alto).astype(int), P[:, 0]


def tabla(anios=(2020, 2021, 2022), x=None):
    """Una fila por municipio elegible con población. Las esperadas usan la letalidad nacional por año y edad."""
    q = r[r.anio.isin(anios)]; t = q.groupby(["anio", "grupo_edad"])[["defunciones", "confirmados"]].sum().eval("defunciones / confirmados").rename("t"); q = q.join(t, on=["anio", "grupo_edad"]); q = q.assign(E=q.confirmados * q.t)
    g = q.groupby("cvegeo")[["defunciones", "E", "confirmados", "negativos", "sospechosos", "registros"]].sum(); m = pd.read_csv("datos_externos/marginacion_2020.csv", dtype={"cvegeo": str}).set_index("cvegeo")
    x = T.todo if x is None else x; g = g.loc[g.index.isin(geo.index[geo["pob"] > 0])]   # seis municipios nuevos no tienen población en el Censo 2020
    d = g.join(m[["pob_conapo", "marginacion", "loc5000"]]).loc[lambda t: t.index.isin(x.index) & (t.pob_conapo > 0)].dropna(subset=["marginacion"]).copy()
    p = d.pob_conapo; d["l_reg"], d["l_neg"], d["l_noconf"], d["l_inc"], d["l_pob"] = (np.log(v) for v in (d.registros / p, (d.negativos + 1) / p, (d.registros - d.confirmados + 1) / p, d.confirmados / p, p)); d["marg"], d["rural"] = -d.marginacion, d.loc5000; d["prop_conf"] = d.confirmados / (d.confirmados + d.negativos)
    for n, c in (("cinco", VARS), ("sinlet", VARS[:4]), ("edadcom", VARS[:2])): a, b = perfil(x, c); d["g_" + n], d["pc_" + n] = pd.Series(a, x.index)[d.index], pd.Series(b, x.index)[d.index]
    return d


def grafo(ids, tipo="contiguidad", k=6):
    g = geo.loc[ids].reset_index()
    if tipo == "contiguidad": W = contiguidad(g).sparse.tocsr()
    else: W = KNN.from_dataframe(g.set_geometry(g.to_crs(6372).centroid), k=k).sparse.tocsr()
    W = ((W + W.T) > 0).astype(float).tocsr(); W.setdiag(0); W.eliminate_zeros(); return W
