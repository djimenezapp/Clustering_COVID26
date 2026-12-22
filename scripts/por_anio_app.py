"""Lleva a la aplicación el perfil de cada municipio por año. Uso: python scripts/por_anio_app.py (después de revision_m1_m4.py)"""
import json
import sys
import pandas as pd
sys.argv = [sys.argv[0], "resultados/nacional_2020_2022"]
import revision_m1_m4 as T
u = T.D.evaluadas_100k.round(0)
d = {k: "".join(str(int(T.perf[f"{a} propio"].get(k, 0))) for a in (2020, 2021, 2022)) for k in T.todo.index}
m, s_, V = T.REF; pc = {}      # PC1 con el modelo de todo el periodo
for a in (None, 2020, 2021, 2022):
    x = T.todo if a is None else T.indicadores(T.r[T.r.anio == a])
    for k, v in zip(x.index, (x[T.VARS].to_numpy() - m) / s_ @ V[0]): pc.setdefault(k, {})[a or 0] = round(float(v), 2)
fr = pd.read_csv("resultados/nacional_2020_2022/articulo/municipal_uncertainty.csv", dtype={"cvegeo": str}); fr = fr[fr.perfiles == "cinco"].set_index("cvegeo").frecuencia_conserva
open("data/anios.js", "w").write("// Generado por scripts/por_anio_app.py. Perfil propio de 2020, 2021 y 2022 (0: menos de 30 casos ese año) y registros evaluados por 100 mil habitantes PC1 (periodo, 2020, 2021 y 2022) y porcentaje de réplicas del bootstrap que conservan el perfil.\nconst ANIOS = " + json.dumps({k: [v, None if pd.isna(u[k]) else int(u[k]), [pc[k].get(a) for a in (0, 2020, 2021, 2022)], int(100 * fr[k])] for k, v in d.items()}, separators=(",", ":")) + ";\n")
