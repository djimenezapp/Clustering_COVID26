"""Revisión M5: perfiles y marginación municipal 2020 (CONAPO). Uso: python scripts/revision_m5.py

datos_externos/marginacion_2020.csv sale de la base oficial del CONAPO (paquete IM2020, github.com/indicemx/IMx2020).
Se lee antes por clave municipal; el índice (IM_2020) es mayor cuando hay MENOS marginación, así que aquí se invierte.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import revision_m2_m3_m6 as R

A, h, z, ajustar = R.A, R.h, R.z, R.ajustar; q = pd.read_csv("datos_externos/marginacion_2020.csv", dtype={"cvegeo": str}); N = {"sin_dato": int((~h.cvegeo.isin(q.cvegeo)).sum())}
b = h.merge(q, on="cvegeo", how="left"); assert b.marginacion.notna().all() and (b.cvegeo == h.cvegeo).all(); N["pob_igual"] = int((b["pob"] == b.pob_conapo).sum()); b["imarg"] = -b.marginacion
G = ["Muy bajo", "Bajo", "Medio", "Alto", "Muy alto"]; f = lambda t: pd.Series({"municipios": len(t), "p2_pct": 100 * (t.km2 == 2).mean(), "letalidad": 100 * t.total_defunciones.sum() / t.total_casos.sum(), "mediana_inc": t.incidencia.median(), "def_100k": 1e5 * t.total_defunciones.sum() / t["pob"].sum(), "mediana_pc1": t.pc1.median()})
b.groupby("grado").apply(f).loc[G].round(3).to_csv(A / "m5_marginacion.csv"); print(pd.read_csv(A / "m5_marginacion.csv"))
b["def100"] = 1e5 * b.total_defunciones / b["pob"]; V = {"imarg": "marginacion", "analf": "analfabetismo", "loc5000": "pob_localidades_menores_5000", "sin_basica": "sin_educacion_basica", "ingreso": "ingreso_bajo"}
C = pd.DataFrame({n: b[[k, "pc1", "incidencia", "p_defuncion", "def100"]].corr("spearman").iloc[0, 1:] for k, n in V.items()}).T; C.round(3).to_csv(A / "m5_correlaciones.csv"); print(C.round(2))
F = []
for i, n in enumerate(R.SETS):
    X = [(b[f"g{i}"] == 2).astype(float), *R.CTRL["Adjusted for incidence and population"], z(b.imarg), z(b.loc5000)]; r, m, _ = ajustar(X); F.append({"perfiles": n, "modelo": "Adjusted for incidence, population, marginalization, and rurality", **r, "or_marg": float(np.exp(m.params[4])), "or_rural": float(np.exp(m.params[5]))})
pd.DataFrame(F).round(4).to_csv(A / "m5_regresion.csv", index=False); print(pd.DataFrame(F).round(3).T); (A / "m5.json").write_text(json.dumps(N)); print(N)
