# Perfiles clínicos municipales de COVID-19 en México

Aplicación web de apoyo al artículo *Unsupervised Clinical Clustering for Spatial Stratification of COVID-19 Severity in Mexico* (D. Jiménez-Alcantar, S. V. Chapa-Vergara y S. Mendoza, Cinvestav).

Versión archivada: v.1.0.0, https://doi.org/10.5281/zenodo.25539620

## Cómo abrirla

En línea: https://djimenezapp.github.io/Clustering_COVID26/

También puedes descargar el repositorio. Abre `index.html` en el navegador. No necesita servidor, instalación ni conexión a internet.

## Secciones

| Sección | Contenido |
|---|---|
| Inicio | Resumen y mapa de los perfiles |
| Datos | Selección de registros, distribuciones, prevalencias y diccionario |
| Modelo | PCA, perfiles, detección de casos, Moran, LISA y entidades |
| Elegir K | Índices de validez por algoritmo |
| Benchmark | K-means, K-means++, C-means y Fuzzy C-means |
| Mapa | Capas por municipio, con búsqueda y filtro por entidad |
| Laboratorio | Repite el análisis con los CSV y muestra la consulta para SQL Server |
| Figuras | Figuras del artículo |

## Recalcular con datos nuevos

1. Calcula los indicadores por una de estas vías:
   - `notebooks/Indicadores_Nacionales_COVID.ipynb` en Colab, con los archivos anuales de la DGE (2020 a 2022).
   - `sql/covid19_extraccion.sql` en SQL Server, con las tablas COVID19MEXICO2020 a 2023.
2. Obtendrás cuatro CSV: r0, r1, r2 y r3.
3. Cárgalos en **Laboratorio**. Los archivos se leen en el navegador y no se envían a ningún lado.

## Resultados guardados

La carpeta [`resultados/`](resultados/) tiene los indicadores y el modelo ya calculados. La aplicación los abre directamente; no hay que volver a leer los archivos de la DGE.

## Estructura

- `js/modelo.js`: PCA, K-means, Fuzzy C-means e índices de validez, sin librerías.
- `js/mapa.js`: mapa municipal en canvas.
- `js/app.js`: interfaz.
- `js/visitas.js`: contador de visitas del sitio público (GoatCounter, sin cookies).
- `data/`: base municipal nacional, resultados que abre la aplicación, contornos, cifras del artículo y consulta SQL.

## Repetir el análisis del artículo

Desde la carpeta del repositorio, con Python (`pip install -r requirements.txt`) y Node:

1. `python scripts/evaluar_k.py`: número de grupos.
2. `python scripts/benchmark.py`: comparación de los cuatro algoritmos.
3. `python scripts/analisis_final.py`: perfiles, detección, Moran y LISA.
4. `python scripts/analisis_adicional.py`: efecto de cada variable, tamaño, detección, periodo y LISA.
5. `python scripts/revision_m2_m3_m6.py`: regresión sin circularidad, residuos espaciales, gradiente e incertidumbre.
6. `python scripts/revision_m5.py`: marginación y ruralidad.
7. `python scripts/figuras.py figuras`: figuras y mapas del artículo.
8. `node scripts/actualizar_app.js`: datos de la aplicación.

### Validación por año, datos desconocidos y pruebas

1. `notebooks/Extraccion_Temporal_y_Faltantes_COVID.ipynb` en Colab genera `r4.csv.gz`, `r5.csv.gz` y `r6_lectura.csv`. Ya están en `resultados/nacional_2020_2022/`.
2. `python scripts/revision_m1_m4.py resultados/nacional_2020_2022`: perfiles por año, códigos 98 y 99, y personas evaluadas.
3. `python scripts/revision_m1_detalle.py`: persistencia entre años, letalidad estandarizada por año y edad, y prueba fuera de tiempo.
4. `python scripts/por_anio_app.py`: perfil por año para la aplicación.

Córrelos antes de `figuras.py`. `resultados/oaxaca_2020_2022/articulo/` guarda la prueba inicial con Oaxaca.

### Tercera revisión: BYM2, vigilancia y simulación

Después de los pasos anteriores:

1. `python scripts/revision3_bym2.py principal`, `temporal` y `bloques`: modelos BYM2, sensibilidad, año siguiente y predicción por bloques (unos 40 minutos). El modelo está en `scripts/bym2.py`.
2. `python scripts/bym2_stan.py <carpeta de CmdStan>`: comprobación por MCMC. Necesita `cmdstanpy` 1.2.5 y CmdStan 2.36.
3. `python scripts/revision3_simulacion.py`: escenarios simulados. No son datos reales.
4. `python scripts/figuras_revision3.py figuras`: mapas de PC1, por año y gráfica de los modelos.

Con las salidas de `notebooks/Extraccion_Pacientes_y_Defunciones_INEGI.ipynb`:

5. `python scripts/bootstrap_pacientes.py <carpeta con r7_*.csv.gz> 1000`: bootstrap de pacientes con todo el análisis repetido (minuto y medio). Los archivos `r7` no se publican aquí porque tienen un renglón por combinación de paciente; el notebook los genera.
6. `python scripts/mortalidad_exceso.py resultados/nacional_2020_2022/r9.csv.gz` y `python scripts/mortalidad_comparacion.py`: mortalidad en exceso con las defunciones registradas del INEGI.
7. `python scripts/revision3_pruebas.py`: modelos con pruebas de laboratorio y antígeno, y con todas las defunciones.

El exceso de mortalidad de 2020 a 2022 es casi igual en los dos perfiles: 560 y 567 muertes por 100 mil habitantes. Las confirmadas son 279 y 162.

## Cómo leer los perfiles

Describen la severidad de los casos **confirmados**, no el riesgo de la población. El perfil de mayor letalidad tiene menos casos confirmados y menos defunciones confirmadas por habitante, lo que es compatible con poca detección. Con perfiles hechos solo con edad y comorbilidades, la razón de letalidad baja de 2.88 a 1.09 (intervalo creíble de 95 %: 1.05 a 1.13) en un modelo espacial BYM2 que considera año, edad, registros negativos, población, marginación y ruralidad.

También son de un periodo: la correlación de PC1 es de 0.57 entre 2020 y 2021, y de 0.27 entre 2020 y 2022. No son una característica permanente del municipio.

## Fuentes

- Datos abiertos de COVID-19, Dirección General de Epidemiología, Secretaría de Salud.
- Marco Geoestadístico 2020.
- Marginación municipal 2020: Consejo Nacional de Población, [IM2020](https://github.com/indicemx/IMx2020).
- Población: Censo de Población y Vivienda 2020, INEGI.
