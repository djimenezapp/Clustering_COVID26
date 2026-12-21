# Perfiles clínicos municipales de COVID-19 en México

Aplicación web de apoyo al artículo *Unsupervised Clinical Clustering for Spatial Stratification of COVID-19 Risk in Mexico* (D. Jiménez-Alcantar, S. V. Chapa-Vergara y S. Mendoza, Cinvestav).

## Cómo abrirla

Abre `index.html` en el navegador. No necesita servidor, instalación ni conexión a internet.

## Secciones

| Sección | Contenido |
|---|---|
| Inicio | Resumen y mapa de los perfiles |
| Datos | Poblaciones usadas, variables, prevalencias y diccionario |
| Modelo | PCA, selección de K, perfiles y Fuzzy C-Means |
| Mapa | Capas por municipio, con búsqueda y filtro por entidad |
| Laboratorio | Repite el análisis con los CSV de la consulta SQL |
| Figuras | Figuras del manuscrito y su estado |
| Pendientes | Lista de trabajo y consulta para SQL Server |

## Recalcular con datos nuevos

1. Calcula los indicadores por una de estas vías:
   - `notebooks/Indicadores_Nacionales_COVID.ipynb` en Colab, con los archivos anuales de la DGE (2020 a 2022).
   - `sql/covid19_extraccion.sql` en SQL Server, con las tablas COVID19MEXICO2020 a 2023.
2. Obtendrás cuatro CSV: r0, r1, r2 y r3.
3. Cárgalos en **Laboratorio**. Los archivos se leen en el navegador y no se envían a ningún lado.

## Resultados guardados

La carpeta [`resultados/`](resultados/) tiene los indicadores y el modelo ya calculados. La aplicación los abre directamente; no hay que volver a leer los archivos de la DGE.

## Estructura

- `js/modelo.js`: PCA, K-medias, Fuzzy C-Means e índices de validez, sin librerías.
- `js/mapa.js`: mapa municipal en canvas.
- `js/app.js`: interfaz.
- `data/`: base municipal nacional, resultados que abre la aplicación, contornos, cifras del artículo y consulta SQL.

## Fuentes

- Datos abiertos de COVID-19, Dirección General de Epidemiología, Secretaría de Salud.
- Marco Geoestadístico 2020.

La base municipal nacional incluida tiene promedios truncados a enteros. Sus resultados son provisionales hasta repetir la consulta.
