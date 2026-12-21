"""Benchmark de K-means, K-means++, C-means y Fuzzy C-means.

Uso: python scripts/benchmark.py resultados/nacional_2020_2022
Los cuatro reciben los mismos datos (PC1 y PC2, municipios con al menos 30 casos), el mismo criterio de paro
y un solo arranque por corrida, con 200 semillas. Así se mide el algoritmo y no el número de reintentos.

- K-means:       centros iniciales = municipios al azar.
- K-means++:     centros iniciales alejados entre sí (probabilidad proporcional a la distancia al cuadrado).
- C-means:       (hard c-means) partición inicial al azar. Minimiza la misma función que K-means.
- Fuzzy C-means: pertenencias iniciales al azar, m = 2. Minimiza su propia función.

Escribe benchmark.csv.
"""
import time
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score, silhouette_score
from evaluar_k import carpeta, datos

SEMILLAS, TOL, MAXIT, M = 200, 1e-6, 1000, 2.0
N_SIL = 50       # corridas en que se promedia la silueta


def dist2(P, C):
    return ((P[:, None] - C[None]) ** 2).sum(2)


def medias(P, g, C):
    return np.array([P[g == j].mean(0) if (g == j).any() else C[j] for j in range(len(C))])


def duro(P, C):
    """Iteraciones de Lloyd, comunes a K-means, K-means++ y C-means."""
    for it in range(1, MAXIT + 1):
        N = medias(P, dist2(P, C).argmin(1), C); mov = np.abs(N - C).max(); C = N
        if mov < TOL: break
    D = dist2(P, C); return D.argmin(1), D.min(1).sum(), it


def kmeans(P, k, r):
    return duro(P, P[r.choice(len(P), k, replace=False)])


def kmeans_pp(P, k, r):
    C = [P[r.integers(len(P))]]
    while len(C) < k:
        d = dist2(P, np.array(C)).min(1); C.append(P[r.choice(len(P), p=d / d.sum())])
    return duro(P, np.array(C))


def cmeans(P, k, r):
    return duro(P, medias(P, r.integers(0, k, len(P)), np.repeat(P.mean(0)[None], k, 0)))


def fuzzy(P, k, r):
    U = r.random((len(P), k)); U /= U.sum(1, keepdims=True); C = None
    for it in range(1, MAXIT + 1):
        W = U ** M; N = (W.T @ P) / W.sum(0)[:, None]
        D = np.maximum(dist2(P, N), 1e-14); U = D ** (-1 / (M - 1)); U /= U.sum(1, keepdims=True)
        if C is not None and np.abs(N - C).max() < TOL: break
        C = N
    return U.argmax(1), (U ** M * D).sum(), it


ALG = {"K-means": kmeans, "K-means++": kmeans_pp, "C-means": cmeans, "Fuzzy C-means": fuzzy}

if __name__ == "__main__":
    P = datos(); D = np.sqrt(dist2(P, P)); filas = []
    for k in range(2, 11):
        corr = {n: [] for n in ALG}
        for s in range(SEMILLAS):
            for n, f in ALG.items():          # intercalados, para que la carga de la máquina afecte igual a todos
                r = np.random.default_rng(s); a = time.perf_counter(); g, J, it = f(P, k, r); t = time.perf_counter() - a
                sse = sum(((P[g == j] - P[g == j].mean(0)) ** 2).sum() for j in np.unique(g))
                corr[n].append((g, J, it, 1000 * t, sse))
        optimo = min(c[1] for n in list(ALG)[:3] for c in corr[n])   # el mejor de los tres que comparten función
        for n, R in corr.items():
            J = np.array([c[1] for c in R]); o = J.min() if n == "Fuzzy C-means" else optimo; g = R[int(J.argmin())][0]
            filas.append({"k": k, "algoritmo": n, "silueta": silhouette_score(D, g, metric="precomputed"), "davies_bouldin": davies_bouldin_score(P, g),
                          "calinski_harabasz": calinski_harabasz_score(P, g), "inercia_mejor": min(c[4] for c in R), "inercia_media": np.mean([c[4] for c in R]),
                          "inercia_peor": max(c[4] for c in R), "llega_al_optimo_pct": 100 * (J <= o * 1.0001).mean(),
                          "silueta_media": np.mean([silhouette_score(D, c[0], metric="precomputed") for c in R[:N_SIL]]),
                          "estabilidad_ari": np.mean([adjusted_rand_score(R[i][0], R[i + 1][0]) for i in range(SEMILLAS - 1)]),
                          "iteraciones": np.mean([c[2] for c in R]), "tiempo_ms": np.median([c[3] for c in R]),
                          "grupo_menor": np.bincount(g, minlength=k).min()})
        print(k, flush=True)
    T = pd.DataFrame(filas); T.round(4).to_csv(carpeta / "benchmark.csv", index=False)
    print(T.round(3).to_string(index=False))
