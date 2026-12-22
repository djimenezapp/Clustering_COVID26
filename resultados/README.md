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
| K-means | Silueta, Davies–Bouldin, Calinski–Harabasz | K = 2 |
| K-means | Brecha (gap) máxima | K = 3 (la regla de un error estándar acepta K = 1) |
| Fuzzy C-means | Xie–Beni, silueta difusa, coeficiente de partición, coeficiente modificado, entropía | c = 2 |
| Fuzzy C-means | Fukuyama–Sugeno | c = 10, el extremo del rango: baja siempre con c y no distingue un óptimo |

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

## Análisis final del artículo

Carpeta `nacional_2020_2022/articulo/` (`scripts/analisis_final.py` y `scripts/figuras.py`):

| Archivo | Contenido |
|---|---|
| `municipios.csv` | Indicadores, perfiles (K = 2 y 3), pertenencia, incidencia y LISA por municipio. Se une a QGIS por `cvegeo` |
| `cuatro_algoritmos.csv` | Perfil de cada municipio con los cuatro algoritmos, K = 2 |
| `perfiles_km2.csv`, `perfiles_km3.csv`, `perfiles_fcm2.csv`, `perfiles_fcm3.csv` | Resumen de cada perfil |
| `moran.csv`, `entidades.csv` | Autocorrelación espacial y resumen por entidad |
| `pca.csv`, `correlaciones.csv` | Componentes y correlaciones |
| `prevalencias.csv`, `pares.csv` | Comorbilidades de los casos confirmados |
| `sin_variable.csv`, `tamano.csv`, `cuartil_perfil.csv`, `momios.csv`, `por_anio.csv` | Efecto de cada variable, tamaño del municipio, detección y periodo |
| `lisa_perfil.csv`, `ll_entidad.csv`, `ambiguos.csv` | Agrupamientos locales y municipios de asignación dudosa |
| `numeros.json`, `adicional.json` | Demás cifras citadas en el texto |

### Por año, desconocidos y pruebas

| Archivo | Contenido |
|---|---|
| `r4.csv.gz` | Municipio × año de inicio de síntomas × grupo de edad, con pruebas y códigos 97, 98 y 99 |
| `r5.csv.gz` | Municipio × mes |
| `r6_lectura.csv` | Registros y fecha de actualización de cada archivo |
| `articulo/m1_por_anio.csv`, `m1_transiciones.csv` | Perfiles por año, en escala propia y común |
| `articulo/m1_persistencia.csv` | Correlación entre años y la esperada si solo hubiera error de muestreo |
| `articulo/m1_estandarizada_modelos.csv` | Razón de letalidad entre perfiles, estandarizada por año y edad |
| `articulo/m1_fuera_de_tiempo.csv` | Perfil de un año contra las defunciones de otro |
| `articulo/m4_desconocidos.csv`, `m4_sensibilidad.csv` | Códigos 98 y 99, y su efecto |
| `articulo/m5_pruebas*.csv` | Personas evaluadas y positividad |

### Tercera revisión (`articulo/r3_*.csv`)

| Archivo | Contenido |
|---|---|
| `r3_tabla.csv`, `r3_grafo.csv` | Tabla municipal de los modelos y descripción del grafo |
| `r3_bym2.csv` | Todos los modelos BYM2, por definición de perfil y medida de vigilancia |
| `r3_coeficientes.csv`, `r3_sensibilidad.csv`, `r3_bloques.csv` | Modelo principal, previas y vecindad, y predicción por bloques |
| `r3_stan.csv` | Comparación con MCMC |
| `r3_temporal.csv` | Datos de un año contra la letalidad del siguiente |
| `r3_simulacion.csv`, `r3_simulacion_supuestos.csv` | Escenarios **simulados** y sus supuestos |
| `r3_pc1_anios.csv` | PC1 por año con el modelo de todo el periodo |
| `r8.csv.gz`, `r9.csv.gz`, `r10_control.csv` (carpeta superior) | Pruebas por municipio y año, defunciones del INEGI y control de lectura |
| `bootstrap_summary.csv`, `municipal_uncertainty.csv` | Bootstrap de pacientes, por réplica y por municipio |
| `m4_comparacion.csv`, `m4_diferencia.csv`, `m4_exceso_municipio.csv` | Exceso de mortalidad por grupo, año y municipio |
| `r3_pruebas_*.csv`, `r3_bym2_pruebas.csv`, `m4_bym2_todas_causas.csv` | Pruebas válidas y modelos con pruebas y con todas las defunciones |
