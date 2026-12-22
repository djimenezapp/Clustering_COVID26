"""Lleva a la aplicación el perfil de cada municipio por año. Uso: python scripts/por_anio_app.py (después de revision_m1_m4.py)"""
import json
import sys
import pandas as pd
sys.argv = [sys.argv[0], "resultados/nacional_2020_2022"]
import revision_m1_m4 as T
u = T.D.evaluadas_100k.round(0)
d = {k: "".join(str(int(T.perf[f"{a} propio"].get(k, 0))) for a in (2020, 2021, 2022)) for k in T.todo.index}
open("data/anios.js", "w").write("// Generado por scripts/por_anio_app.py. Perfil propio de 2020, 2021 y 2022 (0: menos de 30 casos ese año) y personas evaluadas por 100 mil habitantes.\nconst ANIOS = " + json.dumps({k: [v, None if pd.isna(u[k]) else int(u[k])] for k, v in d.items()}, separators=(",", ":")) + ";\n")
