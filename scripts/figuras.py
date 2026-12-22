"""Figuras y mapas del artículo (en inglés). Uso: python scripts/figuras.py [carpeta de salida]"""
import json
import sys
from pathlib import Path
import logging
import matplotlib
matplotlib.use("Agg"); logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, Patch
SALIDA = Path(sys.argv[1] if len(sys.argv) > 1 else "figuras"); SALIDA.mkdir(exist_ok=True)
from analisis_final import geometria, VARS  # cambia sys.argv

R = Path("resultados/nacional_2020_2022"); A = R / "articulo"
plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 9, "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left", "savefig.dpi": 300, "savefig.bbox": "tight"})
AZ, VE, RO, GR = "#1b5e8c", "#0f7a44", "#c62832", "#e3e7ea"
P2, P3 = {1: "#fbe08f", 2: "#2c1150"}, {1: "#fbe08f", 2: "#d5505a", 3: "#2c1150"}
NV = ["Mean age", "Mean\ncomorbidities", "Mean\nseverity", "High-severity\nproportion", "Case-\nfatality"]
d = pd.read_csv(A / "municipios.csv", dtype={"cvegeo": str}); r2 = pd.read_csv(R / "r2.csv"); r3 = pd.read_csv(R / "r3.csv")
num = json.loads((A / "numeros.json").read_text()); pca = pd.read_csv(A / "pca.csv"); var = pca.varianza_pct


def guardar(n):
    plt.savefig(SALIDA / f"{n}.png")
    if not n.startswith("mapa"): plt.savefig(SALIDA / f"{n}.pdf")
    plt.close()


ANCHO = 5.2   # ancho de la caja de texto de la plantilla, en pulgadas: lo que se ve aquí es el tamaño impreso


def flujo():
    """Figura 1: las seis fases, cada una con una miniatura calculada con los datos del artículo."""
    F = [("a", "Data preparation", "Open data 2020–2022;\nconfirmed cases only"), ("b", "Feature engineering", "Patient indicators averaged\nby municipality (≥30 cases)"), ("c", "Exploratory analysis", "Distributions, prevalence,\nand correlations"),
         ("d", "Dimensionality reduction", "Standardization and PCA:\ntwo components, 86.1%"), ("e", "Unsupervised clustering", "Four algorithms; validity,\nstability, and benchmark"), ("f", "Spatial integration", "Maps, Moran's I, LISA,\nand case detection")]
    H = 4.05; fig = plt.figure(figsize=(ANCHO, H)); fondo = fig.add_axes([0, 0, 1, 1]); fondo.set(xlim=(0, ANCHO), ylim=(0, H)); fondo.axis("off")
    w, h, sx, sy, TI, SU = 1.56, 1.86, .26, .33, "#17324a", "#54646f"; ejes = []
    for i, (l, t, d_) in enumerate(F):
        x, y = i % 3 * (w + sx), (H - h - .0) - (i // 3) * (h + sy)
        fondo.add_patch(FancyBboxPatch((x + .02, y + .02), w - .04, h - .04, boxstyle="round,pad=0,rounding_size=.05", fc="white", ec="#b9c6cf", lw=.8))
        fondo.add_patch(plt.Circle((x + .165, y + h - .17), .095, fc=AZ, ec="none")); fondo.text(x + .165, y + h - .176, l, color="white", ha="center", va="center", fontsize=8, weight="bold")
        fondo.text(x + .3, y + h - .176, t, color=TI, va="center", fontsize=7.1, weight="bold"); fondo.text(x + w / 2, y + .2, d_, color=SU, ha="center", va="center", fontsize=6.6, linespacing=1.3)
        ejes.append(fig.add_axes([(x + .14) / ANCHO, (y + .43) / H, (w - .28) / ANCHO, (h - .8) / H])); fl = dict(arrowstyle="-|>", color=TI, lw=1.1, mutation_scale=9, shrinkA=0, shrinkB=0)
        if i % 3 < 2: fondo.annotate("", (x + w + sx - .02, y + h / 2), (x + w + .02, y + h / 2), arrowprops=fl)
    ym = H - h - sy / 2; xa, xb = 2 * (w + sx) + w / 2, w / 2; fondo.plot([xa, xa, xb], [H - h, ym, ym], color=TI, lw=1.1, solid_joinstyle="miter"); fondo.annotate("", (xb, H - h - sy + .01), (xb, ym + .005), arrowprops=fl)
    for a in ejes: a.axis("off")
    # a) registros en filas; las confirmadas pasan
    a = ejes[0]; a.set(xlim=(0, 10), ylim=(0, 8.6)); ok = [1, 0, 1, 1, 0, 0, 1]
    for r in range(7):
        for c, (x0, an) in enumerate([(0, 1.5), (1.9, 1.5), (3.8, 1.5)]): a.add_patch(plt.Rectangle((x0, 7.4 - r * 1.15), an, .75, fc=AZ if ok[r] else GR, alpha=.55 if ok[r] and c else 1, ec="none"))
        if ok[r]: a.add_patch(plt.Rectangle((7.4, 6.25 - sum(ok[:r]) * 1.15), 2.4, .75, fc=AZ, ec="none"))
    a.annotate("", (7.1, 4.3), (5.6, 4.3), arrowprops=dict(arrowstyle="-|>", color=TI, lw=1, mutation_scale=8))
    # b) indicadores
    a = ejes[1]; a.set(xlim=(0, 10), ylim=(0, 10))
    for q, (t, r) in enumerate([("Mean age", ""), ("Comorbidities", "0–9"), ("Severity index", "0–3"), ("High severity", "≥2"), ("Case-fatality", "")]):
        y = 8.3 - q * 2; a.add_patch(FancyBboxPatch((.1, y), 9.8, 1.5, boxstyle="round,pad=0,rounding_size=.3", fc="#e6eff5", ec="none")); a.text(.6, y + .7, t, fontsize=6.4, va="center", color=TI); a.text(9.4, y + .7, r, fontsize=6.4, va="center", ha="right", color=AZ, weight="bold")
    # c) correlaciones
    c = pd.read_csv(A / "correlaciones.csv", index_col=0).to_numpy(); ejes[2].imshow(c, cmap="Blues", vmin=.2, vmax=1); ejes[2].set(xticks=[], yticks=[])
    for k in range(6): ejes[2].axhline(k - .5, color="white", lw=1.2); ejes[2].axvline(k - .5, color="white", lw=1.2)
    # d) varianza
    a = ejes[3]; a.bar(range(5), var, .72, color=[AZ, AZ, "#c3ced5", "#c3ced5", "#c3ced5"]); a.set_ylim(-12, 84); [a.text(k, v + 2, f"{v:.0f}%", ha="center", fontsize=6.2, color=TI) for k, v in enumerate(var)]; [a.text(k, -9.5, f"PC{k+1}", ha="center", fontsize=6.2, color=SU) for k in range(5)]
    # e) grupos
    a = ejes[4]; [a.scatter(d.pc1[d.km2 == p], d.pc2[d.km2 == p], s=1.6, c=P2[p] if p == 2 else "#e9b949", linewidths=0, rasterized=True) for p in (1, 2)]; a.plot(*np.array(num["centros_km2"]).T, "X", color=RO, ms=6, mec="white", mew=.7); a.set(xlim=(-4, 7), ylim=(-3.6, 3.4))
    # f) mapa
    g, e = geometria(); g = g.to_crs(6372).merge(d[["cvegeo", "km2"]], on="cvegeo", how="left"); ejes[5].set_position([(2 * (w + sx) + .06) / ANCHO, .43 / H, (w - .12) / ANCHO, (h - .78) / H])
    co = [{1: "#f1cf7a", 2: P2[2]}.get(x, GR) for x in g.km2]; g.plot(ax=ejes[5], color=co, edgecolor=co, linewidth=.1); e.to_crs(6372).boundary.plot(ax=ejes[5], color="#333", linewidth=.2); ejes[5].set(xlim=(1.05e6, 4.1e6)); ejes[5].axis("off")
    fig.savefig(SALIDA / "metodologia.png", dpi=450, bbox_inches=None); plt.close()


def registros():
    """Figura 2: selección de registros, con el formato usual de los estudios epidemiológicos."""
    q = pd.read_csv(R / "r0_por_anio.csv", dtype={"archivo": int}); conf = q[q.poblacion == "02 confirmados"].set_index("archivo").n; leidos = pd.read_csv(R / "lectura.csv").set_index("año").registros
    H = 4.3; fig = plt.figure(figsize=(ANCHO, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set(xlim=(0, ANCHO), ylim=(0, H)); ax.axis("off"); TI, SU, ME = "#17324a", "#54646f", 1.5
    caja = lambda x, y, w, h, fc, ec: ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=.05", fc=fc, ec=ec, lw=.8)); fl = dict(arrowstyle="-|>", color=TI, lw=1.1, mutation_scale=9, shrinkA=0, shrinkB=0)
    def paso(y, n, t, h=.6, fc="#e6eff5", c=TI, c2=SU): caja(.03, y, 2.94, h, fc, "none"); ax.text(ME, y + h - .2, n, ha="center", va="center", fontsize=11, weight="bold", color=c); ax.text(ME, y + .17, t, ha="center", va="center", fontsize=7.2, color=c2)
    def fuera(y, n, t): ax.plot([ME, 3.2], [y, y], color="#8b99a3", lw=.9); ax.annotate("", (3.36, y), (3.2, y), arrowprops=dict(arrowstyle="-|>", color="#8b99a3", lw=.9, mutation_scale=8, shrinkA=0, shrinkB=0)); caja(3.38, y - .25, 1.79, .5, "white", "#b9c6cf"); ax.text(3.47, y + .1, n, va="center", fontsize=7.6, weight="bold", color=TI); ax.text(3.47, y - .09, t, va="center", fontsize=6.7, color=SU)
    for i, a in enumerate((2020, 2021, 2022)): caja(.03 + i * 1.0, 3.78, .94, .47, "white", "#b9c6cf"); ax.text(.5 + i, 4.12, str(a), ha="center", va="center", fontsize=7.2, color=SU); ax.text(.5 + i, 3.92, f"{leidos[a]:,}", ha="center", va="center", fontsize=8, weight="bold", color=TI); ax.plot([.5 + i] * 2, [3.78, 3.68], color=TI, lw=1.1)
    ax.plot([.5, 2.5], [3.68, 3.68], color=TI, lw=1.1); Y = [2.92, 1.94, .96, .02]
    for a, b in ((3.68, Y[0] + .6), (Y[0], Y[1] + .6), (Y[1], Y[2] + .6 + .0), (Y[2], Y[3] + .6)): ax.annotate("", (ME, b), (ME, a), arrowprops=fl)
    paso(Y[0], f"{leidos.sum():,}", "records in the annual files"); paso(Y[1], "19,038,779", "records with valid age and residence"); paso(Y[2], f"{conf.sum():,}", "confirmed cases in 2,450 municipal codes")
    paso(Y[3], f"{num['casos']:,}", f"confirmed cases in {num['n']:,} municipalities (analyzed)", fc=AZ, c="white", c2="white")
    ax.text(3.38, 3.09, "Excluded", va="center", fontsize=7.6, weight="bold", color=SU)
    fuera(2.73, "111,906", "invalid age or residence"); fuera(1.75, f"{19038779 - conf.sum():,}", "not confirmed"); fuera(.79, f"{num['casos_excl']:,}", f"{num['excl']} codes, <30 cases")
    assert leidos.sum() == 19150685 and conf.sum() == 7267388 and num["casos"] + num["casos_excl"] == conf.sum()
    fig.savefig(SALIDA / "flujo_registros.png", dpi=450, bbox_inches=None); fig.savefig(SALIDA / "flujo_registros.pdf", bbox_inches=None); plt.close()


def pacientes():
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.5), layout="constrained"); g = lambda v: r2[r2.variable == v]
    e = g("edad"); b = np.arange(0, 105, 5); h, _ = np.histogram(e.valor, b, weights=e.n / e.n.sum() * 100); ax[0].bar(b[:-1], h, 4.6, align="edge", color=AZ); m = (e.valor * e.n).sum() / e.n.sum(); ax[0].axvline(m, color=RO, lw=1.4); ax[0].text(m + 3, max(h) * .97, f"Mean {m:.1f}", color=RO); ax[0].set(title="Age", xlabel="Years", ylabel="Confirmed cases (%)")
    for a, v, t, x in ((ax[1], "n_comorb", "Comorbidities", "Number per patient"), (ax[2], "severidad", "Severity index", "Index per patient")):
        q = g(v); y = q.n / q.n.sum() * 100; B = a.bar(q.valor, y, .8, color=AZ); a.set_yscale("log"); a.set(title=t, xlabel=x, xticks=q.valor); a.set_ylim(top=400)
        for X, Y in zip(q.valor, y):
            if v == "severidad" or X < 3: a.text(X, Y * 1.15, f"{Y:.1f}", ha="center", fontsize=7.5)
    guardar("pacientes")


def comorbilidades():
    K = {"hta": "Hypertension", "dia": "Diabetes", "obes": "Obesity", "tabaco": "Smoking", "asma": "Asthma", "cardio": "Cardiovascular disease", "renal": "Chronic kidney disease", "epoc": "COPD", "inmu": "Immunosuppression"}; T = r3.n.sum()
    p = pd.Series({n: 100 * r3.n[r3[k] == 1].sum() / T for k, n in K.items()}).sort_values(); L = list(K)
    q = pd.Series({f"{K[a]} + {K[b].lower()}".replace("copd", "COPD"): r3.n[(r3[a] == 1) & (r3[b] == 1)].sum() / 1000 for i, a in enumerate(L) for b in L[i + 1:]}).nlargest(8).sort_values()
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), layout="constrained")
    for a, s, c, t, x, f in ((ax[0], p, AZ, "Prevalence", "Confirmed cases (%)", "{:.1f}"), (ax[1], q, VE, "Most frequent pairs", "Confirmed cases (thousands)", "{:.0f}")):
        a.barh(s.index, s, color=c); a.set(title=t, xlabel=x, xlim=(0, s.max() * 1.15)); a.tick_params(axis="y", labelsize=7.8)
        for i, v in enumerate(s): a.text(v + s.max() * .015, i, f.format(v), va="center", fontsize=7.8)
    guardar("comorbilidades"); p.round(3).to_csv(A / "prevalencias.csv"); q.round(3).to_csv(A / "pares.csv")


def histogramas():
    fig, ax = plt.subplots(1, 5, figsize=(7.4, 2), layout="constrained", sharey=True)
    for a, v, n in zip(ax, VARS, NV): a.hist(d[v], 30, color=AZ); a.set_title(n, fontsize=8.5); a.tick_params(labelsize=7.5)
    ax[0].set_ylabel("Municipalities"); guardar("histogramas_municipales")


def matriz(ax, M, xt, yt, f="{:.2f}", cm="RdBu_r", lim=(-1, 1), fs=8.5):
    im = ax.imshow(M, cmap=cm, vmin=lim[0], vmax=lim[1], aspect="auto"); ax.set_xticks(range(len(xt)), xt, fontsize=7.8); ax.set_yticks(range(len(yt)), yt, fontsize=8); ax.spines[:].set_visible(False); ax.tick_params(length=0); c = plt.get_cmap(cm)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            r, g, b, _ = c((M[i, j] - lim[0]) / (lim[1] - lim[0])); ax.text(j, i, f.format(M[i, j]), ha="center", va="center", fontsize=fs, color="white" if .3 * r + .59 * g + .11 * b < .5 else "#111")
    return im


def correlacion():
    c = pd.read_csv(A / "correlaciones.csv", index_col=0).to_numpy(); fig, ax = plt.subplots(figsize=(4.9, 3)); im = matriz(ax, c, NV, [n.replace("\n", " ").replace("Case- ", "Case-") for n in NV]); fig.colorbar(im, ax=ax, label="Pearson correlation"); guardar("correlacion")


def cargas():
    fig, ax = plt.subplots(figsize=(5.4, 2.7)); im = matriz(ax, pca[VARS].to_numpy(), NV, [f"PC{i+1} ({v:.1f}%)" for i, v in enumerate(var)], lim=(-.85, .85)); fig.colorbar(im, ax=ax, label="Loading"); guardar("pca_cargas")


def seleccion():
    k, f = pd.read_csv(R / "k_kmedias.csv"), pd.read_csv(R / "k_fcm.csv"); fig, ax = plt.subplots(2, 4, figsize=(7.4, 3.9), layout="constrained")
    for a, (t, x, c, n, s) in zip(ax.flat, [(k, "k", "silueta", "Silhouette ↑", 1), (k, "k", "davies_bouldin", "Davies–Bouldin ↓", -1), (k, "k", "calinski_harabasz", "Calinski–Harabasz ↑", 1), (k, "k", "brecha", "Gap statistic ↑", 1), (f, "c", "xie_beni", "Xie–Beni ↓", -1), (f, "c", "silueta_difusa", "Fuzzy silhouette ↑", 1), (f, "c", "coef_particion_mod", "Modified partition coef. ↑", 1), (f, "c", "jaccard_minimo", "Minimum Jaccard ↑", 1)]):
        q = t[t[x] >= 2] if c != "brecha" else t; C = AZ if x == "k" else VE; a.plot(q[x], q[c], "-o", color=C, ms=3.5, lw=1.3); b = q.loc[(s * q[c]).idxmax()]; a.plot(b[x], b[c], "o", color=RO, ms=8, zorder=5); a.set_title(n, fontsize=8.5); a.set_xticks(range(1 if c == "brecha" else 2, 11, 2 if c != "brecha" else 3)); a.tick_params(labelsize=7.5)
        if c == "brecha": a.errorbar(q[x], q[c], q.ee_brecha, color=C, lw=.8, capsize=2)
    ax[0, 0].set_ylabel("K-means family"); ax[1, 0].set_ylabel("Fuzzy C-means")
    for a in ax[1]: a.set_xlabel("Number of groups")
    guardar("seleccion_k")


def plano():
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.3), layout="constrained", sharey=True)
    for p in (1, 2): s = d[d.km2 == p]; ax[0].scatter(s.pc1, s.pc2, s=8, c=P2[p], edgecolors="#555", linewidths=.25, label=f"P{p}: {len(s):,} municipalities")
    C = np.array(num["centros_km2"]); ax[0].plot(*C.T, "X", color=RO, ms=10, mec="white", label="Centroid"); ax[0].legend(fontsize=7.5, loc="lower left"); ax[0].set_title("K-means (K = 2)")
    m = ax[1].scatter(d.pc1, d.pc2, s=8, c=d.u_alto2, cmap=LinearSegmentedColormap.from_list("x", ["#fbe08f", "#d5505a", "#2c1150"]), vmin=0, vmax=1, edgecolors="#555", linewidths=.25); ax[1].plot(*np.array(num["centros_fcm2"]).T, "X", color=RO, ms=10, mec="white"); fig.colorbar(m, ax=ax[1], label="Membership in P2"); ax[1].set_title("Fuzzy C-means (c = 2)")
    for a in ax: a.set_xlabel(f"PC1 ({var[0]:.1f}%)")
    ax[0].set_ylabel(f"PC2 ({var[1]:.1f}%)"); guardar("plano_pca")


def perfiles():
    C = [("p_hipertension", "Hypertension"), ("p_diabetes", "Diabetes"), ("p_obesidad", "Obesity"), ("p_tabaquismo", "Smoking"), ("p_asma", "Asthma"), ("p_renal_cronica", "Chronic\nkidney dis."), ("p_epoc", "COPD"), ("p_cardiovascular", "Cardio-\nvascular"), ("p_inmusupr", "Immuno-\nsuppression")]
    a, b = (100 * pd.read_csv(A / f"perfiles_km{k}.csv")[[c for c, _ in C]].to_numpy() for k in (2, 3)); fig, ax = plt.subplots(2, 1, figsize=(7.2, 2.9), layout="constrained", height_ratios=(2, 3), sharex=True)
    matriz(ax[0], a, [n for _, n in C], ["P1", "P2"], "{:.1f}", "YlOrRd", (0, 26)); im = matriz(ax[1], b, [n for _, n in C], ["T1", "T2", "T3"], "{:.1f}", "YlOrRd", (0, 26)); ax[0].set_title("Two profiles"); ax[1].set_title("Three profiles"); ax[0].tick_params(labelbottom=False); fig.colorbar(im, ax=ax, label="Prevalence (%)"); guardar("comorbilidades_perfil")


def deteccion():
    q = pd.DataFrame(num["deteccion"]); fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.7), layout="constrained"); t = d[d.incidencia > 0]
    for p in (1, 2): s = t[t.km2 == p]; ax[0].scatter(s.incidencia, 100 * s.p_defuncion, s=6, c=P2[p], edgecolors="#555", linewidths=.2, label=f"P{p}")
    ax[0].set_xscale("log"); ax[0].set(xlabel="Confirmed cases per 100,000", ylabel="Case-fatality (%)", title="Municipalities"); ax[0].legend(fontsize=7.5)
    for a, c, n, l in ((ax[1], "letalidad", "Case-fatality", "Deaths per 100 confirmed cases"), (ax[2], "def_100k", "Population mortality", "Confirmed deaths per 100,000")):
        a.bar(["Q1", "Q2", "Q3", "Q4"], q[c], color=RO if c == "letalidad" else AZ); a.set(title=n, ylabel=l, xlabel="Quartile of confirmed incidence", ylim=(0, q[c].max() * 1.13))
        for i, v in enumerate(q[c]): a.text(i, v + q[c].max() * .015, f"{v:.1f}" if c == "letalidad" else f"{v:.0f}", ha="center", fontsize=8)
    guardar("deteccion")


def mapas():
    g, e = geometria(); g = g.to_crs(6372).merge(d.drop(columns=["nom", "ent"]), on="cvegeo", how="left"); e = e.to_crs(6372); X = (g.total_bounds[0] + 0, 4.08e6); Y = (g.total_bounds[1] - 2e4, g.total_bounds[3] + 2e4)
    def base(ax, col, lw=.35):
        g.plot(ax=ax, color=col, edgecolor=col, linewidth=.1); e.boundary.plot(ax=ax, color="#222", linewidth=lw); ax.set(xlim=(1.05e6, 4.1e6), ylim=Y); ax.axis("off")
    def adornos(ax):
        x, y = 2.12e6, Y[0] + 6e4; ax.plot([x, x + 5e5], [y, y], color="#111", lw=2.5, solid_capstyle="butt"); ax.text(x + 2.5e5, y + 3e4, "500 km", ha="center", fontsize=8); ax.annotate("", (3.75e6, Y[1] - 1.8e5), (3.75e6, Y[1] - 4.4e5), arrowprops=dict(arrowstyle="-|>", color="#111", lw=1.5)); ax.text(3.75e6, Y[1] - 1.6e5, "N", ha="center", fontsize=10, weight="bold")
    ley = lambda ax, L, **k: ax.legend(facecolor="white", framealpha=1, edgecolor="none", handles=[Patch(fc=c, ec="#777", lw=.4, label=t) for c, t in L], **k)
    asig = pd.read_csv(A / "cuatro_algoritmos.csv", dtype={"cvegeo": str}).set_index("cvegeo").reindex(g.cvegeo)
    fig, ax = plt.subplots(2, 2, figsize=(7.4, 5.3), layout="constrained")
    for a, n in zip(ax.flat, ["K-means", "K-means++", "C-means", "Fuzzy C-means"]):
        v = asig[n].to_numpy(); base(a, [P2.get(x, GR) for x in v], .25); a.set_title(n); ley(a, [(P2[p], f"P{p} ({int((v == p).sum()):,})") for p in (1, 2)], loc="lower left", fontsize=8)
    adornos(ax[0, 0].inset_axes([0, 0, 0, 0]) if False else ax[1, 1]); guardar("mapa_cuatro")
    def uno(n, col, L, t):
        fig, a = plt.subplots(figsize=(7.2, 4.8)); base(a, col, .5); adornos(a); ley(a, L, loc="lower left", bbox_to_anchor=(0, 0), fontsize=8, labelspacing=.35, title=t, title_fontproperties={"weight": "bold", "size": 9}, alignment="left"); guardar(n)
    uno("mapa_k3", [P3.get(x, GR) for x in g.km3], [(P3[p], f"T{p} ({int((d.km3 == p).sum())})") for p in (1, 2, 3)] + [(GR, "Fewer than 30 cases")], "K-means, three profiles")
    B, CO = [.5, .6, .7, .8, .9, 1.01], ["#c6e0ee", "#8fc1dd", "#4f97c4", "#2269a3", "#0b355f"]; q = pd.cut(g.mu2, B, right=False, labels=False)
    uno("mapa_pertenencia", [GR if pd.isna(x) else CO[int(x)] for x in q], [(CO[i], f"{B[i]:.1f}–{min(B[i+1],1):.1f} ({int((q == i).sum())})") for i in range(5)] + [(GR, "Fewer than 30 cases")], "Maximum membership")
    LI = {"HH": ("#b2182b", "High–High"), "LL": ("#2166ac", "Low–Low"), "HL": ("#f4a582", "High–Low"), "LH": ("#92c5de", "Low–High"), "NS": ("#f3f1ea", "Not significant")}
    uno("mapa_lisa", [LI.get(x, (GR,))[0] for x in g.lisa], [(c, f"{t} ({int((d.lisa == k).sum()):,})") for k, (c, t) in LI.items()] + [(GR, "Not analyzed")], "LISA of PC1 (FDR 5%)")


def mapa_detalle():
    """Solución principal con recuadros; distingue municipios excluidos (1 a 29 casos) de los que no tienen casos."""
    g, e = geometria(); g = g.to_crs(6372).merge(d[["cvegeo", "km2"]], on="cvegeo", how="left"); e = e.to_crs(6372); r1 = pd.read_csv(R / "r1.csv", dtype={"cvegeo": str}).set_index("cvegeo").total_casos
    n = g.cvegeo.map(r1); EX, SD = "#c9cfd4", "#ffffff"; col = [P2[int(x)] if x == x else (EX if c == c else SD) for x, c in zip(g.km2, n)]; ec = [c if c != SD else "#999999" for c in col]
    fig = plt.figure(figsize=(ANCHO, 5.35)); ax = fig.add_axes([0, .37, 1, .63])
    def pinta(a, lw): g.plot(ax=a, color=col, edgecolor=ec, linewidth=.12); e.boundary.plot(ax=a, color="#111", linewidth=lw); a.axis("off")
    pinta(ax, .45); ax.set(xlim=(1.05e6, 4.1e6), ylim=(g.total_bounds[1] - 2e4, g.total_bounds[3] + 2e4)); ax.legend(handles=[Patch(fc=c, ec="#777", lw=.4, label=t) for c, t in [(P2[1], f"P1, lower severity ({int((d.km2 == 1).sum()):,})"), (P2[2], f"P2, higher severity ({int((d.km2 == 2).sum())})"), (EX, f"Excluded, 1–29 cases ({int((n < 30).sum())})"), (SD, f"No confirmed cases ({int(n.isna().sum())})")]], loc="lower left", fontsize=7.2, facecolor="white", framealpha=1, edgecolor="none", labelspacing=.35)
    y0 = g.total_bounds[1]; ax.plot([2.2e6, 2.7e6], [y0 + 5e4] * 2, color="#111", lw=2); ax.text(2.45e6, y0 + 8e4, "500 km", ha="center", fontsize=7); ax.annotate("", (3.75e6, g.total_bounds[3] - 2e5), (3.75e6, g.total_bounds[3] - 4.6e5), arrowprops=dict(arrowstyle="-|>", color="#111", lw=1.2)); ax.text(3.75e6, g.total_bounds[3] - 1.8e5, "N", ha="center", fontsize=9, weight="bold")
    ent = {"a": ("Michoacán", ["16"]), "b": ("Puebla and Veracruz", ["21", "30"]), "c": ("Oaxaca", ["20"])}
    for i, (l, (t, E)) in enumerate(ent.items()):
        b = g[g.cvegeo.str[:2].isin(E)].total_bounds; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; m = max((b[2] - b[0]) / 1.0, (b[3] - b[1]) / 1.05) * .53; a = fig.add_axes([.005 + i * .335, .0, .32, .325]); pinta(a, .5); a.set(xlim=(cx - m, cx + m), ylim=(cy - m * 1.05, cy + m * 1.05)); a.axis("on"); a.set(xticks=[], yticks=[], xlabel="", ylabel=""); a.spines[:].set(visible=True, lw=.6); a.set_title(f"({l}) {t}", fontsize=8, pad=3); ax.add_patch(plt.Rectangle((cx - m, cy - m * 1.05), 2 * m, 2.1 * m, fill=False, ec=RO, lw=.9)); ax.text(cx - m + 1.5e4, cy + m * 1.05 + 1.5e4, l, color=RO, fontsize=8, weight="bold")
    fig.savefig(SALIDA / "mapa_k2.png", dpi=450, bbox_inches=None); plt.close(); print("excluidos", int((n < 30).sum()), "sin casos", int(n.isna().sum()))


def marginacion():
    q = pd.read_csv(A / "m5_marginacion.csv"); L = ["Very low", "Low", "Medium", "High", "Very high"]; fig, ax = plt.subplots(1, 3, figsize=(ANCHO, 2.1), layout="constrained")
    for a, c, t, f in ((ax[0], "p2_pct", "Municipalities in P2 (%)", "{:.0f}"), (ax[1], "mediana_inc", "Median confirmed incidence\n(per 100,000)", "{:,.0f}"), (ax[2], "def_100k", "Confirmed deaths\n(per 100,000)", "{:.0f}")):
        a.bar(range(5), q[c], .72, color=AZ); a.set_xticks(range(5), L, fontsize=6.6, rotation=35, ha="right"); a.set_title(t, fontsize=7.6); a.tick_params(axis="y", labelsize=7); a.set_ylim(0, q[c].max() * 1.13); [a.text(k, v + q[c].max() * .02, f.format(v), ha="center", fontsize=6.6) for k, v in enumerate(q[c])]
    fig.supxlabel("Degree of marginalization, 2020", fontsize=7.8); guardar("marginacion")


def entidades():
    q = pd.read_csv(A / "entidades.csv"); q["ent"] = q.ent.replace({"Veracruz de Ignacio de la Llave": "Veracruz", "Michoacán de Ocampo": "Michoacán", "Coahuila de Zaragoza": "Coahuila", "México": "State of Mexico"}); q = q[q.pct > 0].sort_values("pct"); nac = 100 * (d.km2 == 2).mean()
    fig, ax = plt.subplots(figsize=(ANCHO, 3.9), layout="constrained"); ax.barh(q.ent, q.pct, .72, color=[AZ if v >= nac else "#a9bfcd" for v in q.pct]); ax.axvline(nac, color=RO, lw=1); ax.text(nac + .8, 1, f"National: {nac:.1f}%", color=RO, fontsize=7.5, va="center")
    for y, (v, a, b) in enumerate(zip(q.pct, q.p2, q.n)): ax.text(v + .8, y, f"{v:.0f}%  ({a}/{b})", va="center", fontsize=6.8, color="#333") if not nac - 14 < v < nac else ax.text(v + .8, y, f"{v:.0f}%  ({a}/{b})", va="center", fontsize=6.8, color="#333", bbox=dict(fc="white", ec="none", pad=.6))
    ax.set(xlabel="Municipalities in profile P2 (%)", xlim=(0, 82)); ax.tick_params(axis="y", labelsize=7.4, length=0); ax.margins(y=.01); guardar("entidades")


def cuartiles():
    q = pd.read_csv(A / "cuartil_perfil.csv"); fig, ax = plt.subplots(1, 2, figsize=(ANCHO, 2.45), layout="constrained")
    for a, c, t, y, f in ((ax[0], "letalidad", "Case-fatality", "Deaths per 100 confirmed cases", "{:.1f}"), (ax[1], "def_100k", "Population mortality", "Confirmed deaths per 100,000", "{:.0f}")):
        for p, o, col in ((1, -.2, "#e9b949"), (2, .2, P2[2])):
            v = q[q.perfil == p].sort_values("cuartil_inc")[c].to_numpy(); a.bar(np.arange(4) + o, v, .38, color=col, label=f"P{p}"); [a.text(k + o, x + q[c].max() * .015, f.format(x), ha="center", fontsize=6.8) for k, x in enumerate(v)]
        a.set_xticks(range(4), ["Q1", "Q2", "Q3", "Q4"]); a.set(title=t, xlabel="Quartile of confirmed incidence", ylim=(0, q[c].max() * 1.12)); a.set_ylabel(y, fontsize=7.8); a.tick_params(labelsize=7.8)
    ax[0].legend(fontsize=7.5, frameon=False); guardar("cuartiles")


def anios():
    """Validación por año: proporción en P2, persistencia de PC1 y razón de letalidad estandarizada."""
    y = pd.read_csv(A / "m1_por_anio.csv"); e = pd.read_csv(A / "m1_persistencia.csv").query("minimo == 30"); m = pd.read_csv(A / "m1_estandarizada_modelos.csv"); m = m[m.perfiles.str.startswith("Main")].set_index("modelo"); CL = "#e9b949"
    fig, ax = plt.subplots(1, 3, figsize=(ANCHO, 2.5), layout="constrained", width_ratios=[1, 1, 1.15])
    for o, c, col, t in ((-.2, "p2_propio", AZ, "Own scale"), (.2, "p2_comun", CL, "Common scale")):
        v = (100 * y[c] / y.elegibles).to_numpy(); ax[0].bar(np.arange(3) + o, v, .38, color=col, label=t); [ax[0].text(k + o, q + 1.2, f"{q:.0f}", ha="center", fontsize=6.8) for k, q in enumerate(v)]
    ax[0].set_xticks(range(3), y.anio); ax[0].set(ylim=(0, 88)); ax[0].set_title("(a) Municipalities\nin P2 (%)", fontsize=8); ax[0].legend(fontsize=6.6, frameon=False, loc="upper right", handlelength=1.1)
    for o, c, col, t in ((-.2, "rho_pc1", AZ, "Observed"), (.2, "rho_sin_cambio", "#c3ced5", "If nothing changed")):
        v = e[c].to_numpy(); ax[1].bar(np.arange(3) + o, v, .38, color=col, label=t); [ax[1].text(k + o, q + .015, f"{q:.2f}", ha="center", fontsize=6.4) for k, q in enumerate(v)]
    ax[1].set_xticks(range(3), [f"{a}–\n{b}" for a, b in zip(e.de, e.a)]); ax[1].set(ylim=(0, 1.38)); ax[1].set_yticks([0, .5, 1]); ax[1].set_title("(b) Correlation of PC1\nbetween years", fontsize=8); ax[1].legend(fontsize=6.6, frameon=False, loc="upper right", handlelength=1.1)
    L = [("Crude", "Crude"), ("Standardized by year", "By year"), ("Standardized by year and age", "By year\nand age"), ("+ testing and population", "+ testing,\npopulation")]
    for k, (n, t) in enumerate(L): x = m.loc[n]; ax[2].plot([x.li_ent, x.ls_ent], [3 - k] * 2, color=AZ, lw=1.5); ax[2].plot(x.razon, 3 - k, "o", color=AZ, ms=4.5); ax[2].text(max(x.razon, 1.4), 3.17 - k, f"{x.razon:.2f}", ha="center", fontsize=6.8)
    ax[2].axvline(1, color=RO, lw=.9, ls="--"); ax[2].set_yticks([3, 2, 1, 0], [t for _, t in L]); ax[2].set(xlim=(.7, 5), ylim=(-.4, 3.55)); ax[2].set_title("(c) Case-fatality ratio,\nP2 against P1", fontsize=8); [a.tick_params(labelsize=7) for a in ax]; guardar("anios")


if __name__ == "__main__":
    # los cuatro algoritmos: mejor de 200 arranques
    from benchmark import ALG
    P = d[["pc1", "pc2"]].to_numpy(); o = {"cvegeo": d.cvegeo}
    for n, f in ALG.items():
        g = min((f(P, 2, np.random.default_rng(s)) for s in range(200)), key=lambda r: r[1])[0]; L = [d.total_defunciones[g == j].sum() / d.total_casos[g == j].sum() for j in (0, 1)]; o[n] = np.where(g == int(np.argmax(L)), 2, 1)
    pd.DataFrame(o).to_csv(A / "cuatro_algoritmos.csv", index=False); print({n: int((v == 2).sum()) for n, v in o.items() if n != "cvegeo"})
    for f in (flujo, registros, pacientes, comorbilidades, histogramas, correlacion, cargas, seleccion, plano, perfiles, deteccion, mapas, entidades, cuartiles, mapa_detalle, marginacion, anios): f(); print(f.__name__)
