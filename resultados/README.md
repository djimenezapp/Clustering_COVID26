# Resultados guardados

Resultados ya calculados, para no repetir la lectura de los archivos de la DGE (19,150,685 registros en 2020–2022).

| Carpeta | Contenido | Estado |
|---|---|---|
| `nacional_2020_2022/` | 7,267,388 casos confirmados, 2,450 municipios | Listo |
| `oaxaca_2020_2022/` | 152,226 casos confirmados, 551 municipios | Listo |

## Archivos de cada carpeta

| Archivo | Contenido |
|---|---|
| `r0.csv` | Tamaño y medias de cada población |
| `r1.csv` | Indicadores por municipio, con decimales |
| `r2.csv` | Distribución de edad, comorbilidades y severidad |
| `r3.csv` | Combinaciones de comorbilidades |
| `pca_varianza.csv` | Varianza y cargas de cada componente |
| `seleccion_k.csv` | Índices de validez y estabilidad, K de 2 a 10 |
| `perfiles.csv` | Medias de cada perfil para cada K |
| `fuzzy_cmeans.csv` | Coeficiente de partición y pertenencias, m = 2 |
| `asignaciones.csv` | Perfil y pertenencia de cada municipio para cada K (se une a QGIS por `cvegeo`) |

## Resumen del modelo nacional

1,883 municipios con al menos 30 casos. PC1 + PC2 explican 86.1 % de la varianza.

Número de grupos elegido por cada índice (`scripts/evaluar_k.py`):

| Algoritmo | Índice | Óptimo |
|---|---|---|
| K-medias | Silueta, Davies–Bouldin, Calinski–Harabasz | K = 2 |
| K-medias | Brecha (gap) máxima | K = 3 (la regla de un error estándar acepta K = 1) |
| Fuzzy C-Means | Xie–Beni, silueta difusa, coeficiente de partición, coeficiente modificado, entropía | c = 2 |
| Fuzzy C-Means | Fukuyama–Sugeno | c = 10, el extremo del rango: baja siempre con c y no distingue un óptimo |

Detalle en `k_kmedias.csv`, `k_fcm.csv`, `k_fcm_por_m.csv` y `k_sensibilidad.csv`.

## Benchmark

`benchmark.csv` compara K-means, K-means++, C-means y Fuzzy C-means con K de 2 a 10: mismos datos, un arranque por corrida y 200 semillas (`scripts/benchmark.py`, unos 5 minutos). C-means y K-means minimizan la misma función; solo cambia el arranque. Los tiempos dependen de la computadora.

## Definiciones

- Solo casos confirmados (`CLASIFICACION_FINAL` 1, 2 o 3). Los códigos 97, 98 y 99 cuentan como «no».
- Severidad: neumonía + UCI + intubación (0 a 3). Alta severidad: índice de 2 o más.
- Comorbilidades: suma de nueve condiciones.
- De los 19,150,685 registros se descartaron 111,906 sin edad, entidad o municipio válido. Hay 4 `ID_REGISTRO` repetidos, que no se quitaron.
- El modelo usa municipios con al menos 30 casos. Los perfiles se numeran de menor a mayor letalidad.

## Repetir solo el modelo

```
node scripts/calcular_modelo.js resultados/nacional_2020_2022 30
python scripts/evaluar_k.py resultados/nacional_2020_2022
node scripts/actualizar_app.js
```

Tarda unos minutos como máximo, porque parte de `r1.csv` y no de los registros originales.
