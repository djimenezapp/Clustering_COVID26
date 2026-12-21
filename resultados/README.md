# Resultados guardados

Resultados ya calculados, para no repetir la lectura de los archivos de la DGE (19,150,685 registros en 2020–2022).

| Carpeta | Contenido | Estado |
|---|---|---|
| `oaxaca_2020_2022/` | 152,226 casos confirmados, 551 municipios | Listo |
| `nacional_2020_2022/` | Todo el país | Pendiente: sale del notebook de Colab |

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

## Definiciones

- Solo casos confirmados (`CLASIFICACION_FINAL` 1, 2 o 3). Los códigos 97, 98 y 99 cuentan como «no».
- Severidad: neumonía + UCI + intubación (0 a 3). Alta severidad: índice de 2 o más.
- Comorbilidades: suma de nueve condiciones.
- El modelo usa municipios con al menos 30 casos. Los perfiles se numeran de menor a mayor letalidad.

## Repetir solo el modelo

```
node scripts/calcular_modelo.js resultados/oaxaca_2020_2022 30
node scripts/actualizar_app.js
```

Tarda segundos, porque parte de `r1.csv` y no de los registros originales.
