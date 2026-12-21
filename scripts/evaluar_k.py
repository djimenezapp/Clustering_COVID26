"""Elige el número de grupos por separado para K-medias (K) y Fuzzy C-Means (c).

Uso: python scripts/evaluar_k.py resultados/nacional_2020_2022
Requiere numpy, pandas y scikit-learn. Lee r1.csv y escribe k_kmedias.csv, k_fcm.csv y k_sensibilidad.csv.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score, silhouette_samples

VARS = ["edad_media", "n_comorb_media", "severidad_media", "p_alta_severidad", "p_defuncion"]
KS = range(2, 11)
B = 100          # remuestreos y referencias
carpeta = Path(sys.argv[1])
base = pd.read_csv(carpeta / "r1.csv", dtype={"cvegeo": str})


def datos(minimo=30, espacio="PC1-PC2"):
    X = base.loc[base["total_casos"] >= minimo, VARS].to_numpy(float)
    Z = (X - X.mean(0)) / X.std(0)
    if espacio == "5 variables":
        return Z
    _, _, V = np.linalg.svd(Z, full_matrices=False)
    return Z @ V[:2].T


def kmedias(P, k, semilla=1, n_init=100):
    m = KMeans(k, n_init=n_init, random_state=semilla, tol=0, max_iter=1000).fit(P)
    return m.labels_, m.cluster_centers_, m.inertia_


def pertenencia(P, C, m):
    d = np.maximum(((P[:, None] - C[None]) ** 2).sum(2), 1e-14) ** (-1 / (m - 1))
    return d / d.sum(1, keepdims=True)


def fcm(P, c, m=2.0, semilla=1, inicios=5):
    mejor = None
    for s in range(inicios):
        C = kmedias(P, c, semilla * 100 + s, 1)[1]
        for _ in range(1000):
            W = pertenencia(P, C, m) ** m
            N = (W.T @ P) / W.sum(0)[:, None]
            mov = np.abs(N - C).max(); C = N
            if mov < 1e-7:
                break
        U = pertenencia(P, C, m)
        J = (U ** m * ((P[:, None] - C[None]) ** 2).sum(2)).sum()
        if mejor is None or J < mejor[2]:
            mejor = (U, C, J)
    return mejor


def jaccard_por_grupo(P, g, centros_de, k, semilla):
    """Estabilidad de Hennig: repite el agrupamiento en remuestreos y busca el grupo más parecido a cada original."""
    r = np.random.default_rng(semilla); J = np.zeros((B, k)); A = np.zeros(B)
    for b in range(B):
        i = np.unique(r.integers(0, len(P), len(P)))
        C = centros_de(P[i], b)
        h = ((P[i][:, None] - C[None]) ** 2).sum(2).argmin(1); o = g[i]
        A[b] = adjusted_rand_score(o, h)
        T = np.array([[np.sum((o == a) & (h == c)) for c in range(k)] for a in range(k)], float)
        U = T.sum(1)[:, None] + T.sum(0)[None] - T
        J[b] = (T / np.maximum(U, 1)).max(1)
    return J.mean(0), A.mean()


def tabla_kmedias(P):
    filas, r = [], np.random.default_rng(7)
    lo, hi = P.min(0), P.max(0)
    refs = [r.uniform(lo, hi, P.shape) for _ in range(B)]           # P ya está en ejes principales
    for k in [1, *KS]:
        g, C, W = kmedias(P, k)
        ref = np.array([np.log(kmedias(R, k, 1, 3)[2]) for R in refs])
        f = {"k": k, "inercia": W, "brecha": ref.mean() - np.log(W), "ee_brecha": ref.std() * np.sqrt(1 + 1 / B)}
        if k > 1:
            jac, a = jaccard_por_grupo(P, g, lambda Q, b: kmedias(Q, k, b, 5)[1], k, 11)
            f.update(silueta=silhouette_samples(P, g).mean(), davies_bouldin=davies_bouldin_score(P, g),
                     calinski_harabasz=calinski_harabasz_score(P, g), ari_remuestreo=a,
                     jaccard_medio=jac.mean(), jaccard_minimo=jac.min(), grupo_menor=np.bincount(g).min())
        filas.append(f)
    return pd.DataFrame(filas)


def indices_fcm(P, c, m=2.0):
    U, C, J = fcm(P, c, m); n = len(P); g = U.argmax(1)
    D = ((P[:, None] - C[None]) ** 2).sum(2)
    sep = min(((C[i] - C[j]) ** 2).sum() for i in range(c) for j in range(i))
    pc = (U ** 2).sum() / n
    s = silhouette_samples(P, g); o = np.sort(U, 1); w = o[:, -1] - o[:, -2]
    return U, C, g, {"c": c, "m": m, "coef_particion": pc, "coef_particion_mod": 1 - c / (c - 1) * (1 - pc),
                     "entropia_particion": -(U * np.log(np.maximum(U, 1e-300))).sum() / n, "xie_beni": (U ** 2 * D).sum() / (n * sep),
                     "silueta_difusa": (w * s).sum() / w.sum(), "fukuyama_sugeno": J - (U ** m * ((C - P.mean(0)) ** 2).sum(1)[None]).sum(),
                     "pertenencia_mediana": np.median(U.max(1)), "ambiguos_pct": 100 * (U.max(1) < 0.5).mean()}


def tabla_fcm(P):
    filas = []
    for c in KS:
        U, C, g, f = indices_fcm(P, c)
        jac, a = jaccard_por_grupo(P, g, lambda Q, b: fcm(Q, c, 2.0, b + 1, 1)[1], c, 13)
        f.update(ari_remuestreo=a, jaccard_medio=jac.mean(), jaccard_minimo=jac.min(), grupo_menor=np.bincount(g, minlength=c).min())
        filas.append(f)
    return pd.DataFrame(filas)


def sensibilidad():
    filas = []
    for minimo in (10, 30, 100):
        for esp in ("PC1-PC2", "5 variables"):
            P = datos(minimo, esp); km, fz = {}, {}
            for k in KS:
                g, _, _ = kmedias(P, k, 1, 10)
                km[k] = (silhouette_samples(P, g).mean(), davies_bouldin_score(P, g), calinski_harabasz_score(P, g))
                x = indices_fcm(P, k)[3]; fz[k] = (x["silueta_difusa"], x["xie_beni"], x["coef_particion_mod"])
            mejor = lambda d, j, f: f(d, key=lambda k: d[k][j])
            filas.append({"minimo_casos": minimo, "espacio": esp, "municipios": len(P), "km_silueta": mejor(km, 0, max), "km_davies_bouldin": mejor(km, 1, min),
                          "km_calinski": mejor(km, 2, max), "fcm_silueta_difusa": mejor(fz, 0, max), "fcm_xie_beni": mejor(fz, 1, min), "fcm_coef_mod": mejor(fz, 2, max)})
    return pd.DataFrame(filas)


if __name__ == "__main__":
    P = datos()
    for nombre, t in (("k_kmedias", tabla_kmedias(P)), ("k_fcm", tabla_fcm(P)), ("k_sensibilidad", sensibilidad())):
        t.round(4).to_csv(carpeta / f"{nombre}.csv", index=False)
        print(f"\n{nombre}\n{t.round(3).to_string(index=False)}")
    ms = pd.DataFrame([{**indices_fcm(P, c, m)[3]} for m in (1.5, 2.0, 2.5) for c in KS])
    ms.round(4).to_csv(carpeta / "k_fcm_por_m.csv", index=False)
    for m, s in ms.groupby("m"):
        print(f"m = {m}: Xie-Beni elige c = {int(s.loc[s.xie_beni.idxmin(), 'c'])}, silueta difusa c = {int(s.loc[s.silueta_difusa.idxmax(), 'c'])}")
