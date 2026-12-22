"""Tercera revisión, M2-A y M4: pruebas de laboratorio y antígeno (r8) y mortalidad por todas las causas (r9) en modelos BYM2.

Uso: python scripts/revision3_pruebas.py   (después de mortalidad_exceso.py)
"""
import sys
sys.argv = [sys.argv[0]]
PARTE = "ninguna"
exec(open("scripts/revision3_bym2.py").read().split('if PARTE == "principal"')[0].replace('PARTE = sys.argv[1] if len(sys.argv) > 1 else "principal"', 'PARTE = "ninguna"'))
q = pd.read_csv(A.parent / "r8.csv.gz", dtype={"cvegeo": str}); q["conf"] = q.clasificacion.isin([1, 2, 3])
lab, ant = q.resultado_lab.isin([1, 2]), q.resultado_antigeno.isin([1, 2]); q["valida"], q["pos"] = lab | ant, (q.resultado_lab == 1) | (q.resultado_antigeno == 1); s = lambda m: q[m].groupby("cvegeo").n.sum()
d = tabla(); P = d.pob_conapo; t = pd.DataFrame({"valida": s(q.valida), "positiva": s(q.pos), "lab": s(lab), "lab_pos": s(q.resultado_lab == 1), "antigeno": s(ant), "antigeno_pos": s(q.resultado_antigeno == 1), "conf_sin_prueba_pos": s(q.conf & ~q.pos), "conf": s(q.conf), "registros": q.groupby("cvegeo").n.sum()}).reindex(d.index).fillna(0); d = d.join(t.add_prefix("t_"))
d["l_val"], d["l_vneg"], d["l_lab"], d["pospru"] = np.log((t.valida + 1) / P), np.log((t.valida - t.positiva + 1) / P), np.log((t.lab + 1) / P), t.positiva / t.valida
n = lambda m: float(q[m].n.sum()); T1 = []
for a in (2020, 2021, 2022, "2020-2022"):
    y_ = q.anio.eq(a) if a != "2020-2022" else q.anio > 0; T1.append({"anio": a, "registros": n(y_), "lab_valida": n(y_ & lab), "lab_pos_pct": 100 * n(y_ & (q.resultado_lab == 1)) / n(y_ & lab), "ant_valida": n(y_ & ant), "ant_pos_pct": 100 * n(y_ & (q.resultado_antigeno == 1)) / max(n(y_ & ant), 1), "alguna_valida_pct": 100 * n(y_ & q.valida) / n(y_), "conf_laboratorio_pct": 100 * n(y_ & (q.clasificacion == 3)) / n(y_ & q.conf), "conf_asociacion_pct": 100 * n(y_ & (q.clasificacion == 1)) / n(y_ & q.conf), "conf_dictamen_pct": 100 * n(y_ & (q.clasificacion == 2)) / n(y_ & q.conf)})
pd.DataFrame(T1).round(3).to_csv(A / "r3_pruebas_anio.csv", index=False); print(pd.DataFrame(T1).round(2).to_string())
G = []
for c in ("g_cinco", "g_edadcom"):
    for g in (0, 1): i = d[c] == g; u = t[i]; G.append({"perfiles": c[2:], "perfil": g + 1, "validas_100k": 1e5 * np.median(u.valida / P[i]), "lab_100k": 1e5 * np.median(u.lab / P[i]), "positividad_mediana": 100 * d.pospru[i].median(), "positividad_agregada": 100 * u.positiva.sum() / u.valida.sum(), "conf_sin_prueba_pos_pct": 100 * u.conf_sin_prueba_pos.sum() / u.conf.sum()})
pd.DataFrame(G).round(3).to_csv(A / "r3_pruebas_perfil.csv", index=False); print(pd.DataFrame(G).round(1).to_string())
W = grafo(d.index); R = estructura(W)[0]; g, lp, MR, F = d.g_edadcom, z(d.l_pob), [z(d.marg), z(d.rural)], []
for n_, v in (("Valid tests", "l_val"), ("Valid negative tests", "l_vneg"), ("Valid laboratory tests", "l_lab"), ("Test positivity", "pospru")):
    F.append(fit({"modelo": "BYM2 + surveillance, population", "vigilancia": n_}, d.defunciones, d.E, [g, z(d[v]), lp], R, W, d)[0]); F.append(fit({"modelo": "BYM2 complete", "vigilancia": n_}, d.defunciones, d.E, [g, z(d[v]), lp, *MR], R, W, d)[0])
pd.DataFrame(F).round(5).to_csv(A / "r3_bym2_pruebas.csv", index=False)
x = pd.read_csv(A / "m4_exceso_municipio.csv", index_col=0, dtype={0: str}); x.index = x.index.astype(str).str.zfill(5); x = x.loc[d.index]; F = []
for n_, X in (("Profile", [g]), ("Complete", [g, lp, *MR]), ("Gradient, complete", [z(d.pc_edadcom), lp, *MR]), ("Five variables, complete", [d.g_cinco, lp, *MR]), ("Negative records, complete", [z(d.l_neg), lp, *MR])): F.append(fit({"desenlace": "Todas las causas, 2020-2022", "modelo": n_}, x.observadas, x.esperadas, X, R, W, d)[0])
pd.DataFrame(F).round(5).to_csv(A / "m4_bym2_todas_causas.csv", index=False)
