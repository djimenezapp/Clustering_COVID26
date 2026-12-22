"""M3: bootstrap de pacientes dentro de cada municipio y año, con escalado, PCA y K-means estimados de nuevo en cada réplica.

Uso: python scripts/bootstrap_pacientes.py <carpeta con r7_*.csv.gz> [réplicas=1000] [salida]
Cada réplica sortea con reemplazo tantos pacientes como hay en cada estrato (scripts/remuestreo.c, se compila solo; necesita gcc).
"""
import ctypes
import resource
import subprocess
import tempfile
import sys
import time
from glob import glob
CARP, B = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1000; OUT = sys.argv[3] if len(sys.argv) > 3 else None
from revision3_datos import *
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, jaccard_score
SAL = Path(OUT) if OUT else A; t0 = time.time()
q = pd.concat(pd.read_csv(f, dtype={"cvegeo": str}) for f in sorted(glob(f"{CARP}/r7_*.csv.gz"))).sort_values(["cvegeo", "anio"]).reset_index(drop=True)
cor = np.flatnonzero((q.cvegeo + q.anio.astype(str)).ne((q.cvegeo + q.anio.astype(str)).shift()).to_numpy()).tolist() + [len(q)]; mun, idx = np.unique(q.cvegeo, return_inverse=True)
Q = np.c_[q.edad, q.n_comorb, q.severidad, q.severidad >= 2, q.defuncion].astype(float); n0 = q.n.to_numpy(); N = np.bincount(idx, n0); SETS = {"cinco": VARS, "sinlet": VARS[:4], "edadcom": VARS[:2]}


so = tempfile.mkdtemp() + "/remuestreo.so"; subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", so, str(Path(__file__).with_name("remuestreo.c"))], check=True); lib = ctypes.CDLL(so).remuestra
pac = np.ascontiguousarray(np.repeat(Q.astype("uint8"), n0, axis=0)); ini = np.r_[0, np.cumsum(np.add.reduceat(n0, cor[:-1]))].astype("int64"); me = idx[cor[:-1]].astype("int32"); ap = lambda a: a.ctypes.data_as(ctypes.c_void_p)


def indicadores(semilla=None):
    if semilla is None: T_ = np.column_stack([np.bincount(idx, n0 * Q[:, j], len(mun)) for j in range(5)])
    else: T_ = np.zeros((len(mun), 5)); lib(ctypes.c_uint64(semilla), ctypes.c_int64(len(me)), ap(ini), ap(me), ap(pac), ap(T_))
    return pd.DataFrame(T_ / N[:, None], mun, VARS)


def modelo(x, c):
    X = x[c].to_numpy(); Z = (X - X.mean(0)) / X.std(0); _, S, V = np.linalg.svd(Z, full_matrices=False); V = V[:2] * np.sign([V[0].sum(), V[1][0]])[:, None]
    P = Z @ V.T; k = KMeans(2, n_init=5, random_state=0).fit(P); g = (k.labels_ == np.argmax(k.cluster_centers_[:, 0])).astype(int); return g, P[:, 0], k.inertia_, S[0] ** 2 / (S ** 2).sum(), np.sort(k.cluster_centers_[:, 0])


F, U = [], []
for m in (10, 30, 100):
    ok = N >= m; base = {s: modelo(indicadores()[ok], c) for s, c in SETS.items()}; con = {s: np.zeros(ok.sum()) for s in SETS}; pcs = {s: [] for s in SETS}; reps = B if m == 30 else max(100, B // 5)
    for b in range(reps):
        x = indicadores(2022_000 + b)[ok]
        for s, c in SETS.items():
            g, p, ine, v, ce = modelo(x, c); g0 = base[s][0]; con[s] += g == g0; pcs[s].append(p.astype("float32")); F.append({"minimo": m, "perfiles": s, "replica": b, "semilla": 2022_000 + b, "ari": adjusted_rand_score(g0, g), "jaccard_p2": jaccard_score(g0, g), "jaccard_p1": jaccard_score(1 - g0, 1 - g), "igual_pct": 100 * (g == g0).mean(), "inercia": ine, "varianza_pc1": v, "p2": int(g.sum()), "centro_p1": ce[0], "centro_p2": ce[1]})
        if b % 100 == 0: print(m, b, round(time.time() - t0), "s", flush=True)
    if m == 30:
        for s in SETS: h = np.array(pcs[s]); U.append(pd.DataFrame({"perfiles": s, "cvegeo": mun[ok], "n": N[ok].astype(int), "perfil_base": base[s][0] + 1, "frecuencia_conserva": con[s] / reps, "pc1": base[s][1], "pc1_li": np.quantile(h, .025, 0), "pc1_ls": np.quantile(h, .975, 0)}))
F, U = pd.DataFrame(F), pd.concat(U); F.round(5).to_csv(SAL / "bootstrap_summary.csv", index=False); U.round(5).to_csv(SAL / "municipal_uncertainty.csv", index=False)
print(F.groupby(["minimo", "perfiles"])[["ari", "jaccard_p2", "igual_pct", "p2", "varianza_pc1"]].agg(["mean", lambda v: v.quantile(.025), lambda v: v.quantile(.975)]).round(3).to_string()); (SAL / "bootstrap_equipo.txt").write_text(f"segundos {time.time() - t0:.0f}; memoria máxima {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB; réplicas {B}; fallidas 0\n")
