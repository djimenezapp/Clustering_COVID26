"""Figuras de la tercera revisión. Uso: python scripts/figuras_revision3.py [salida]"""
import sys
SALIDA_ = sys.argv[1] if len(sys.argv) > 1 else "figuras"
sys.argv = [sys.argv[0], SALIDA_]
from figuras import *
from figuras import ANCHO
from matplotlib.colors import TwoSlopeNorm, to_hex
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from revision3_datos import T
CM = LinearSegmentedColormap.from_list("sev", ["#0b3c5d", "#3d7ea6", "#a9cfe0", "#f7f5ef", "#f2b98a", "#cf5c36", "#7a1f1f"]); EX, SD = "#c9cfd4", "#ffffff"; NORM = TwoSlopeNorm(0, -4, 7)


def base_mapa():
    g, e = geometria(); g, e = g.to_crs(6372), e.to_crs(6372); r1 = pd.read_csv(R / "r1.csv", dtype={"cvegeo": str}).set_index("cvegeo").total_casos; return g, e, g.cvegeo.map(r1)


def pinta(a, g, e, v, n, lw, gris=EX):
    col = [to_hex(CM(NORM(np.clip(x, -4, 7)))) if x == x else (gris if c > 0 else SD) for x, c in zip(v, n.fillna(0))]; ec = [c if c != SD else "#999999" for c in col]; g.plot(ax=a, color=col, edgecolor=ec, linewidth=.12); e.boundary.plot(ax=a, color="#111", linewidth=lw); a.axis("off")


def limites(a, g): a.set(xlim=(1.05e6, 4.1e6), ylim=(g.total_bounds[1] - 2e4, g.total_bounds[3] + 2e4))


def barra(fig, caja, t="PC1 (0 = national mean of the municipalities)"):
    c = fig.add_axes(caja); q = fig.colorbar(plt.cm.ScalarMappable(NORM, CM), cax=c, orientation="horizontal", ticks=[-4, -2, 0, 2, 4, 7]); q.ax.set_xticklabels(["≤ −4", "−2", "0", "2", "4", "≥ 7"]); q.ax.tick_params(labelsize=6.8, length=2); q.set_label(t, fontsize=7.2, labelpad=2); q.outline.set_linewidth(.4)


def mapa_pc1():
    g, e, n = base_mapa(); v = g.cvegeo.map(d.set_index("cvegeo").pc1); fig = plt.figure(figsize=(ANCHO, 5.35)); ax = fig.add_axes([0, .37, 1, .63]); pinta(ax, g, e, v, n, .45); limites(ax, g); barra(fig, [.03, .475, .36, .016])
    ax.legend(handles=[Patch(fc=EX, ec="#777", lw=.4, label=f"Excluded, 1–29 cases ({int((n < 30).sum())})"), Patch(fc=SD, ec="#777", lw=.4, label=f"No confirmed cases ({int(n.isna().sum())})")], loc="lower left", bbox_to_anchor=(.02, .215), fontsize=6.8, frameon=False, labelspacing=.3)
    y0 = g.total_bounds[1]; ax.plot([2.35e6, 2.85e6], [y0 + 5e4] * 2, color="#111", lw=2); ax.text(2.6e6, y0 + 8e4, "500 km", ha="center", fontsize=7); Yt = g.total_bounds[3]; ax.annotate("", (3.75e6, Yt - 2e5), (3.75e6, Yt - 4.6e5), arrowprops=dict(arrowstyle="-|>", color="#111", lw=1.2)); ax.text(3.75e6, Yt - 1.8e5, "N", ha="center", fontsize=9, weight="bold")
    for i, (l, (t, E)) in enumerate({"a": ("Michoacán", ["16"]), "b": ("Puebla and Veracruz", ["21", "30"]), "c": ("Oaxaca", ["20"])}.items()):
        b = g[g.cvegeo.str[:2].isin(E)].total_bounds; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; m = max(b[2] - b[0], (b[3] - b[1]) / 1.05) * .53; a = fig.add_axes([.005 + i * .335, 0, .32, .325]); pinta(a, g, e, v, n, .5); a.set(xlim=(cx - m, cx + m), ylim=(cy - m * 1.05, cy + m * 1.05)); a.axis("on"); a.set(xticks=[], yticks=[], xlabel="", ylabel=""); a.spines[:].set(visible=True, lw=.6); a.set_title(f"({l}) {t}", fontsize=8, pad=3); ax.add_patch(plt.Rectangle((cx - m, cy - m * 1.05), 2 * m, 2.1 * m, fill=False, ec="#111", lw=.9)); ax.text(cx - m + 1.5e4, cy + m * 1.05 + 1.5e4, l, fontsize=8, weight="bold")
    fig.savefig(SALIDA / "mapa_pc1.png", dpi=450, bbox_inches=None); plt.close()


def mapa_anios():
    g, e, _ = base_mapa(); m, s, V = T.REF; fig = plt.figure(figsize=(ANCHO, 4.05)); q = []
    for i, a in enumerate((2020, 2021, 2022)):
        x = T.indicadores(T.r[T.r.anio == a]); p = pd.Series((x[T.VARS].to_numpy() - m) / s @ V[0], x.index); n = g.cvegeo.map(T.r[T.r.anio == a].groupby("cvegeo").confirmados.sum()); ax = fig.add_axes([[0, .5, 0][i], [.52, .52, .02][i], .5, .43]); pinta(ax, g, e, g.cvegeo.map(p), n, .25); limites(ax, g); ax.set_title(f"({'abc'[i]}) {a}", fontsize=8.5, pad=2); ax.text(1.1e6, g.total_bounds[1] + 1e4, f"{len(p):,} municipalities\nmedian PC1: {p.median():.1f}".replace("-", "−"), fontsize=6.6, va="bottom"); q.append({"anio": a, "municipios": len(p), "mediana": p.median(), "q25": p.quantile(.25), "q75": p.quantile(.75), "sobre_0_pct": 100 * (p > 0).mean(), "I_1_29": int(((n > 0) & (n < 30)).sum()), "sin_casos": int((n.fillna(0) == 0).sum())})
    barra(fig, [.56, .3, .4, .022], "PC1 (model of the whole period)"); a = fig.add_axes([.56, .05, .4, .12]); a.axis("off"); a.legend(handles=[Patch(fc=EX, ec="#777", lw=.4, label="Fewer than 30 cases in the year"), Patch(fc=SD, ec="#777", lw=.4, label="No confirmed cases in the year")], loc="upper left", fontsize=7, frameon=False); fig.savefig(SALIDA / "mapa_anios.png", dpi=450, bbox_inches=None); plt.close(); pd.DataFrame(q).round(3).to_csv(A / "r3_pc1_anios.csv", index=False); print(pd.DataFrame(q))


def bym2():
    """Razón de letalidad estandarizada por definición de perfil y medida de vigilancia."""
    f = pd.read_csv(A / "r3_bym2.csv").fillna(""); L = [("Year and age only", "BYM2", ""), ("+ confirmed proportion", "BYM2 + surveillance, population", "Confirmed proportion"), ("+ negative records", "BYM2 + surveillance, population", "Negative records"), ("+ non-confirmed records", "BYM2 + surveillance, population", "Non-confirmed records"), ("+ all records evaluated", "BYM2 + surveillance, population", "Records evaluated"), ("Complete, negative records", "BYM2 complete", "Negative records"), ("Complete, all records", "BYM2 complete", "Records evaluated")]
    fig, ax = plt.subplots(1, 3, figsize=(ANCHO, 2.35), layout="constrained", sharey=True)
    for a, (s, t, c) in zip(ax, (("Age and comorbidities", "(a) Age and\ncomorbidities (main)", AZ), ("Without case-fatality", "(b) Without\ncase-fatality", VE), ("Five variables (circular)", "(c) Five variables\n(circular)", "#8a8f94"))):
        for k, (n, m, v) in enumerate(L): x = f[(f.perfiles == s) & (f.modelo == m) & (f.vigilancia == v)].iloc[0]; a.plot([x.li, x.ls], [k, k], color=c, lw=1.6); a.plot(x.razon, k, "o", color=c, ms=4); a.text(1.71, k, f"{x.razon:.2f}", fontsize=6.8, va="center", ha="right")
        a.axvline(1, color=RO, lw=.9, ls="--"); a.set(xlim=(.95, 1.72), ylim=(len(L) - .5, -.6)); a.set_xticks([1, 1.2, 1.4]); a.set_title(t, fontsize=8); a.tick_params(labelsize=7)
    ax[0].set_yticks(range(len(L)), [n for n, *_ in L]); fig.supxlabel("Standardized case-fatality ratio, higher against lower severity", fontsize=7.6); guardar("bym2")


def anios3():
    y = pd.read_csv(A / "m1_por_anio.csv"); e = pd.read_csv(A / "m1_persistencia.csv").query("minimo == 30"); CL = "#e9b949"; fig, ax = plt.subplots(1, 2, figsize=(ANCHO * .82, 2.4), layout="constrained")
    for a, D, xt in ((ax[0], ((-.2, 100 * y.p2_propio / y.elegibles, AZ, "Model of each year"), (.2, 100 * y.p2_comun / y.elegibles, CL, "Model of the whole period")), list(y.anio)), (ax[1], ((-.2, e.rho_pc1, AZ, "Observed"), (.2, e.rho_sin_cambio, "#c3ced5", "Sampling error only")), [f"{a}–{b}" for a, b in zip(e.de, e.a)])):
        f = "{:.0f}" if a is ax[0] else "{:.2f}"; M = 66 if a is ax[0] else 1
        for o, v, c, t in D: a.bar(np.arange(3) + o, v, .38, color=c, label=t); [a.text(k + o, q + M * .015, f.format(q), ha="center", fontsize=6.8) for k, q in enumerate(v)]
        a.set_xticks(range(3), xt); a.set_ylim(0, M * 1.35); a.legend(fontsize=6.8, frameon=False, loc="upper right", handlelength=1.1); a.tick_params(labelsize=7)
    ax[1].set_yticks([0, .5, 1]); ax[0].set_title("(a) Municipalities in P2 (%)", fontsize=8.2); ax[1].set_title("(b) Correlation of PC1 between years", fontsize=8.2); guardar("anios")


def exceso():
    """Mortalidad en exceso (INEGI) contra defunciones certificadas y confirmadas, por perfil y marginación."""
    m = pd.read_csv(A / "m4_comparacion.csv"); m = m[m.periodo == "2020-2022"].set_index("grupo"); fig, ax = plt.subplots(1, 2, figsize=(ANCHO, 2.65), layout="constrained", width_ratios=[1.15, 1]); K = ["Cinco variables P1", "Cinco variables P2"]
    for o, c, col, t in ((-.27, "exceso_100k", "#8a8f94", "Excess, all causes"), (0, "certificadas_100k", "#e9b949", "Certified as COVID-19"), (.27, "confirmadas_100k", AZ, "Confirmed by surveillance")):
        v = m.loc[K, c].to_numpy(); ax[0].bar(np.arange(2) + o, v, .25, color=col, label=t); [ax[0].text(k + o, q + (62 if o < -.1 else 12), f"{q:.0f}", ha="center", fontsize=7) for k, q in enumerate(v)]
        if o < -.1: ax[0].errorbar(np.arange(2) + o, v, [v - m.loc[K, "li"], m.loc[K, "ls"] - v], fmt="none", ecolor="#222", lw=.9, capsize=2)
    ax[0].set_xticks([0, 1], ["P1, lower severity", "P2, higher severity"]); ax[0].set(ylim=(0, 900)); ax[0].set_title("(a) Deaths per 100,000, 2020–2022", fontsize=8.2); ax[0].legend(fontsize=6.8, frameon=False, loc="upper left", handlelength=1.1)
    G = [f"Marginación Q{k}" for k in range(1, 6)]; v = m.loc[G]; ax[1].bar(range(5), v.exceso_por_confirmada, .62, color=[plt.cm.Blues(.35 + .13 * k) for k in range(5)]); ax[1].errorbar(range(5), v.exceso_por_confirmada, [v.exceso_por_confirmada - v.epc_li, v.epc_ls - v.exceso_por_confirmada], fmt="none", ecolor="#222", lw=.9, capsize=2); [ax[1].text(k, x.epc_ls + .1, f"{x.exceso_por_confirmada:.1f}", ha="center", fontsize=7) for k, x in enumerate(v.itertuples())]
    ax[1].set_xticks(range(5), ["1\n(lowest)", "2", "3", "4", "5\n(highest)"]); ax[1].set(ylim=(0, 7)); ax[1].set_xlabel("Quintile of marginalization", fontsize=7.4); ax[1].set_title("(b) Excess deaths per confirmed death", fontsize=8.2); [a.tick_params(labelsize=7) for a in ax]; guardar("exceso")


def mapa_incertidumbre():
    """Frecuencia con la que cada municipio conserva su perfil al remuestrear pacientes."""
    from matplotlib.colors import ListedColormap
    g, e, n = base_mapa(); u = pd.read_csv(A / "municipal_uncertainty.csv", dtype={"cvegeo": str}); u = u[u.perfiles == "cinco"].set_index("cvegeo").frecuencia_conserva; B = [0, .6, .8, .95, .99, 1.01]; C = ["#7a1f1f", "#e08a4f", "#f1dfa8", "#9cc3d5", "#1f5f86"]; T_ = ["< 60%", "60–79%", "80–94%", "95–98%", "≥ 99%"]; k = pd.cut(u, B, right=False, labels=False); v = g.cvegeo.map(k); fig = plt.figure(figsize=(ANCHO, 3.75)); ax = fig.add_axes([0, 0, 1, 1])
    g.plot(ax=ax, color=[C[int(x)] if x == x else (EX if c > 0 else SD) for x, c in zip(v, n.fillna(0))], edgecolor="#8b9298", linewidth=.08); e.boundary.plot(ax=ax, color="#111", linewidth=.4); limites(ax, g); ax.axis("off")
    ax.legend(handles=[Patch(fc=c, ec="#777", lw=.4, label=f"{t} ({int((k == i).sum())})") for i, (c, t) in enumerate(zip(C, T_))] + [Patch(fc=EX, ec="#777", lw=.4, label="Fewer than 30 cases"), Patch(fc=SD, ec="#777", lw=.4, label="No confirmed cases")], title="Replicates that keep\nthe profile", title_fontsize=7.2, loc="lower left", fontsize=6.9, frameon=False, labelspacing=.3); fig.savefig(SALIDA / "mapa_incertidumbre.png", dpi=450); plt.close()


if __name__ == "__main__":
    for f in (anios3, bym2, mapa_pc1, mapa_anios, exceso, mapa_incertidumbre): f(); print(f.__name__)
