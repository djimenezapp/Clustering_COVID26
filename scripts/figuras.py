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
plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left", "savefig.dpi": 300, "savefig.bbox": "tight"})
AZ, VE, RO, GR = "#1b5e8c", "#0f7a44", "#c62832", "#e3e7ea"
P2, P3 = {1: "#fbe08f", 2: "#2c1150"}, {1: "#fbe08f", 2: "#d5505a", 3: "#2c1150"}
NV = ["Mean age", "Mean\ncomorbidities", "Mean\nseverity", "High-severity\nproportion", "Case-\nfatality"]
d = pd.read_csv(A / "municipios.csv", dtype={"cvegeo": str}); r2 = pd.read_csv(R / "r2.csv"); r3 = pd.read_csv(R / "r3.csv")
num = json.loads((A / "numeros.json").read_text()); pca = pd.read_csv(A / "pca.csv"); var = pca.varianza_pct


def guardar(n):
    plt.savefig(SALIDA / f"{n}.png"); plt.close()


def flujo():
    F = [("Data preparation", ["Open data, Ministry of Health", "Confirmed cases, 2020–2022"]), ("Feature engineering", ["Comorbidity count (0–9)", "Severity index (0–3)", "Municipal means, ≥30 cases"]), ("Exploratory analysis", ["Distributions and prevalence", "Correlations"]),
         ("Dimensionality reduction", ["Standardization", "PCA, two components"]), ("Unsupervised clustering", ["K-means, K-means++, C-means", "Fuzzy C-means", "Number of groups by algorithm", "Stability and benchmark"]), ("Spatial integration", ["Profile and membership maps", "Global Moran's I and LISA", "Case-detection analysis"])]
    fig, ax = plt.subplots(figsize=(7.4, 4)); ax.axis("off"); fig.subplots_adjust(0, 0, 1, 1); ax.set(xlim=(0, 3), ylim=(0, 2.05)); C = [AZ, "#2f7f7a", VE, "#8a6a12", RO, "#5a1f69"]
    for i, (t, L) in enumerate(F):
        x, y = i % 3, 1.05 - (i // 3) * 1.03
        ax.add_patch(plt.Rectangle((x + .04, y), .86, .92, fc="white", ec=C[i], lw=1.3)); ax.add_patch(plt.Rectangle((x + .04, y + .68), .86, .24, fc=C[i], ec=C[i]))
        ax.text(x + .47, y + .8, t, color="white", ha="center", va="center", weight="bold", fontsize=9)
        for j, l in enumerate(L): ax.text(x + .08, y + .57 - j * .145, l, va="center", fontsize=8)
        if i % 3 < 2: ax.annotate("", (x + 1.04, y + .46), (x + .9, y + .46), arrowprops=dict(arrowstyle="-|>", color="#444"))
    ax.annotate("", (.47, .945), (2.47, 1.05), arrowprops=dict(arrowstyle="-|>", color="#444", connectionstyle="bar,angle=0,fraction=0", alpha=0))
    ax.plot([2.47, 2.47, .47], [1.05, .995, .995], color="#444", lw=1); ax.annotate("", (.47, .94), (.47, 1.0), arrowprops=dict(arrowstyle="-|>", color="#444")); guardar("metodologia")


def registros():
    P = [("19,150,685", "records read from the annual\nfiles (2020, 2021, 2022)"), ("19,038,779", "records with valid age, state,\nand municipality"), ("7,267,388", "confirmed cases in\n2,450 municipalities"), ("1,883", "municipalities with ≥30 cases\n(7,260,074 cases analyzed)")]
    E = ["111,906 without valid\nage or residence", "11,771,391 not confirmed\n(negative, suspected, other)", "567 municipalities\n(7,314 cases)"]
    fig, ax = plt.subplots(figsize=(7.4, 1.9)); ax.axis("off"); fig.subplots_adjust(0, 0, 1, 1); ax.set(xlim=(0, 3.9), ylim=(0, 1.3))
    for i, (n, t) in enumerate(P):
        ax.add_patch(plt.Rectangle((i + .03, .55), .82, .7, fc=AZ if i < 3 else VE, ec="none")); ax.text(i + .44, 1.06, n, color="white", ha="center", va="center", weight="bold", fontsize=12.5); ax.text(i + .44, .76, t, color="white", ha="center", va="center", fontsize=6.9)
        if i < 3:
            ax.annotate("", (i + 1.03, .9), (i + .85, .9), arrowprops=dict(arrowstyle="-|>", color="#444")); ax.plot([i + .94] * 2, [.9, .42], color="#888", lw=.8); ax.text(i + .94, .36, "Excluded:\n" + E[i], ha="center", va="top", fontsize=6.9, color="#444")
    guardar("flujo_registros")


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
    matriz(ax[0], a, [n for _, n in C], ["P1", "P2"], "{:.1f}", "YlOrRd", (0, 26)); im = matriz(ax[1], b, [n for _, n in C], ["P1", "P2", "P3"], "{:.1f}", "YlOrRd", (0, 26)); ax[0].set_title("Two profiles"); ax[1].set_title("Three profiles"); ax[0].tick_params(labelbottom=False); fig.colorbar(im, ax=ax, label="Prevalence (%)"); guardar("comorbilidades_perfil")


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
    uno("mapa_k3", [P3.get(x, GR) for x in g.km3], [(P3[p], f"P{p} ({int((d.km3 == p).sum())})") for p in (1, 2, 3)] + [(GR, "Fewer than 30 cases")], "K-means, three profiles")
    B, CO = [.5, .6, .7, .8, .9, 1.01], ["#c6e0ee", "#8fc1dd", "#4f97c4", "#2269a3", "#0b355f"]; q = pd.cut(g.mu2, B, right=False, labels=False)
    uno("mapa_pertenencia", [GR if pd.isna(x) else CO[int(x)] for x in q], [(CO[i], f"{B[i]:.1f}–{min(B[i+1],1):.1f} ({int((q == i).sum())})") for i in range(5)] + [(GR, "Fewer than 30 cases")], "Maximum membership")
    LI = {"HH": ("#b2182b", "High–High"), "LL": ("#2166ac", "Low–Low"), "HL": ("#f4a582", "High–Low"), "LH": ("#92c5de", "Low–High"), "NS": ("#f3f1ea", "Not significant")}
    uno("mapa_lisa", [LI.get(x, (GR,))[0] for x in g.lisa], [(c, f"{t} ({int((d.lisa == k).sum()):,})") for k, (c, t) in LI.items()] + [(GR, "Not analyzed")], "LISA of PC1 (FDR 5%)")


if __name__ == "__main__":
    # los cuatro algoritmos: mejor de 200 arranques
    from benchmark import ALG
    P = d[["pc1", "pc2"]].to_numpy(); o = {"cvegeo": d.cvegeo}
    for n, f in ALG.items():
        g = min((f(P, 2, np.random.default_rng(s)) for s in range(200)), key=lambda r: r[1])[0]; L = [d.total_defunciones[g == j].sum() / d.total_casos[g == j].sum() for j in (0, 1)]; o[n] = np.where(g == int(np.argmax(L)), 2, 1)
    pd.DataFrame(o).to_csv(A / "cuatro_algoritmos.csv", index=False); print({n: int((v == 2).sum()) for n, v in o.items() if n != "cvegeo"})
    for f in (flujo, registros, pacientes, comorbilidades, histogramas, correlacion, cargas, seleccion, plano, perfiles, deteccion, mapas): f(); print(f.__name__)
