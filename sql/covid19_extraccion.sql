/* =====================================================================
   Extracción única para rehacer el artículo (SQL Server 2017 o posterior)
   Sustituye a municipal_16_variables.sql.

   1. Cambia el nombre de la tabla en el paso 1 (dbo.COVID19_PACIENTES).
   2. Elige el alcance en los parámetros (nacional o solo Oaxaca).
   3. Ejecuta TODO el script de una vez. Devuelve 4 resultados: guarda cada
      uno como CSV con encabezados y punto decimal:
        R0 -> r0_poblaciones.csv
        R1 -> r1_municipal.csv
        R2 -> r2_distribuciones.csv
        R3 -> r3_patrones.csv
   Los resultados son conteos y promedios. Ojo: en un municipio con 1 solo caso,
   el renglón de R1 equivale a ese registro (la fuente es de datos abiertos).

   Catálogo DGE: 1 = Sí, 2 = No, 97/98/99 = no aplica / se ignora / no especificado.
   Aquí 97/98/99 cuentan como "No".
   ===================================================================== */
SET NOCOUNT ON;

DECLARE @entidad int  = NULL;          -- NULL = nacional; 20 = Oaxaca
DECLARE @inicio  date = '2020-01-01';  -- por fecha de inicio de síntomas
DECLARE @fin     date = '2024-12-31';  -- para 2020-2022 usa '2022-12-31'

/* ---------- Paso 1. Base limpia por registro (tabla temporal) ---------- */
DROP TABLE IF EXISTS #p;

SELECT
    b.ent, b.mun, b.edad,
    b.confirmado, b.hosp, b.neum, b.uci, b.intub, b.defun,
    b.dia, b.epoc, b.asma, b.inmu, b.hta, b.cardio, b.obes, b.renal, b.tabaco,
    b.dia + b.epoc + b.asma + b.inmu + b.hta + b.cardio + b.obes + b.renal + b.tabaco AS n_comorb,
    b.neum + b.uci + b.intub AS severidad
INTO #p
FROM (
    SELECT
        TRY_CONVERT(int, ENTIDAD_RES)   AS ent,
        TRY_CONVERT(int, MUNICIPIO_RES) AS mun,
        TRY_CONVERT(int, EDAD)          AS edad,
        TRY_CONVERT(date, FECHA_SINTOMAS) AS f_sintomas,
        -- En los archivos recientes la columna puede llamarse CLASIFICACION_FINAL_COVID
        CASE WHEN TRY_CONVERT(int, CLASIFICACION_FINAL) IN (1, 2, 3) THEN 1 ELSE 0 END AS confirmado,
        CASE WHEN TRY_CONVERT(int, TIPO_PACIENTE)  = 2 THEN 1 ELSE 0 END AS hosp,
        CASE WHEN TRY_CONVERT(int, NEUMONIA)       = 1 THEN 1 ELSE 0 END AS neum,
        CASE WHEN TRY_CONVERT(int, UCI)            = 1 THEN 1 ELSE 0 END AS uci,
        CASE WHEN TRY_CONVERT(int, INTUBADO)       = 1 THEN 1 ELSE 0 END AS intub,
        -- '9999-99-99' no es fecha válida: TRY_CONVERT la vuelve NULL y cuenta como no defunción
        CASE WHEN TRY_CONVERT(date, FECHA_DEF) BETWEEN '2020-01-01' AND '2026-12-31' THEN 1 ELSE 0 END AS defun,
        CASE WHEN TRY_CONVERT(int, DIABETES)       = 1 THEN 1 ELSE 0 END AS dia,
        CASE WHEN TRY_CONVERT(int, EPOC)           = 1 THEN 1 ELSE 0 END AS epoc,
        CASE WHEN TRY_CONVERT(int, ASMA)           = 1 THEN 1 ELSE 0 END AS asma,
        CASE WHEN TRY_CONVERT(int, INMUSUPR)       = 1 THEN 1 ELSE 0 END AS inmu,
        CASE WHEN TRY_CONVERT(int, HIPERTENSION)   = 1 THEN 1 ELSE 0 END AS hta,
        CASE WHEN TRY_CONVERT(int, CARDIOVASCULAR) = 1 THEN 1 ELSE 0 END AS cardio,
        CASE WHEN TRY_CONVERT(int, OBESIDAD)       = 1 THEN 1 ELSE 0 END AS obes,
        CASE WHEN TRY_CONVERT(int, RENAL_CRONICA)  = 1 THEN 1 ELSE 0 END AS renal,
        CASE WHEN TRY_CONVERT(int, TABAQUISMO)     = 1 THEN 1 ELSE 0 END AS tabaco
    FROM dbo.COVID19_PACIENTES          -- <-- cambia por tu tabla
) AS b
WHERE b.edad BETWEEN 0 AND 120
  AND b.ent BETWEEN 1 AND 32
  AND b.mun BETWEEN 1 AND 998
  AND b.f_sintomas BETWEEN @inicio AND @fin
  AND (@entidad IS NULL OR b.ent = @entidad);

/* ---------- R0. ¿De dónde salen las cifras del artículo? ----------
   Compara n con 14,732,296 (Tabla de perfiles), 2,759,677 (figuras de
   comorbilidades) y 58,497 (resumen, histogramas). El renglón correcto de
   58,497 debe dar además edad 59.25, comorbilidades 1.86 y severidad 1.96. */
SELECT
    v.poblacion,
    COUNT(*)                              AS n,
    AVG(CAST(p.edad AS float))            AS edad_media,
    AVG(CAST(p.n_comorb AS float))        AS comorb_media,
    AVG(CAST(p.severidad AS float))       AS severidad_media,
    AVG(CAST(p.defun AS float))           AS p_defuncion,
    SUM(CASE WHEN p.severidad = 0 THEN 1 ELSE 0 END) AS n_sev0,
    SUM(CASE WHEN p.severidad = 1 THEN 1 ELSE 0 END) AS n_sev1,
    SUM(CASE WHEN p.severidad = 2 THEN 1 ELSE 0 END) AS n_sev2,
    SUM(CASE WHEN p.severidad = 3 THEN 1 ELSE 0 END) AS n_sev3
FROM #p AS p
CROSS APPLY (VALUES
    ('01 todos los registros',       1),
    ('02 confirmados',               p.confirmado),
    ('03 todos, hospitalizados',     p.hosp),
    ('04 confirmados, hospitalizados', p.confirmado * p.hosp),
    ('05 todos, UCI',                p.uci),
    ('06 confirmados, UCI',          p.confirmado * p.uci),
    ('07 todos, intubados',          p.intub),
    ('08 confirmados, intubados',    p.confirmado * p.intub),
    ('09 todos, severidad >= 1',     CASE WHEN p.severidad >= 1 THEN 1 ELSE 0 END),
    ('10 confirmados, severidad >= 1', CASE WHEN p.severidad >= 1 THEN p.confirmado ELSE 0 END),
    ('11 confirmados, defunciones',  p.confirmado * p.defun)
) AS v(poblacion, incluido)
WHERE v.incluido = 1
GROUP BY v.poblacion
ORDER BY v.poblacion;

/* ---------- R1. Indicadores municipales, solo confirmados ---------- */
SELECT
    RIGHT('0'  + CAST(ent AS varchar(2)), 2) + RIGHT('00' + CAST(mun AS varchar(3)), 3) AS cvegeo,
    COUNT(*)                         AS total_casos,
    SUM(defun)                       AS total_defunciones,
    AVG(CAST(edad      AS float))    AS edad_media,
    AVG(CAST(n_comorb  AS float))    AS n_comorb_media,
    AVG(CAST(severidad AS float))    AS severidad_media,
    -- "alta severidad" = índice >= 2; cámbialo si tu definición es otra
    AVG(CASE WHEN severidad >= 2 THEN 1.0E0 ELSE 0.0E0 END) AS p_alta_severidad,
    AVG(CAST(defun     AS float))    AS p_defuncion,
    AVG(CAST(hosp      AS float))    AS p_hospitalizado,
    AVG(CAST(neum      AS float))    AS p_neumonia,
    AVG(CAST(uci       AS float))    AS p_uci,
    AVG(CAST(intub     AS float))    AS p_intubado,
    AVG(CAST(dia       AS float))    AS p_diabetes,
    AVG(CAST(epoc      AS float))    AS p_epoc,
    AVG(CAST(asma      AS float))    AS p_asma,
    AVG(CAST(inmu      AS float))    AS p_inmunosupresion,
    AVG(CAST(hta       AS float))    AS p_hipertension,
    AVG(CAST(cardio    AS float))    AS p_cardiovascular,
    AVG(CAST(obes      AS float))    AS p_obesidad,
    AVG(CAST(renal     AS float))    AS p_renal_cronica,
    AVG(CAST(tabaco    AS float))    AS p_tabaquismo
FROM #p
WHERE confirmado = 1
GROUP BY ent, mun
ORDER BY cvegeo;

/* ---------- R2. Distribuciones, solo confirmados (histogramas) ---------- */
SELECT d.variable, d.valor, COUNT(*) AS n
FROM #p AS p
CROSS APPLY (VALUES
    ('edad', p.edad), ('n_comorb', p.n_comorb), ('severidad', p.severidad)
) AS d(variable, valor)
WHERE p.confirmado = 1
GROUP BY d.variable, d.valor
ORDER BY d.variable, d.valor;

/* ---------- R3. Combinaciones de comorbilidades, solo confirmados ----------
   Máximo 512 renglones; de aquí salen prevalencias y pares más frecuentes. */
SELECT dia, epoc, asma, inmu, hta, cardio, obes, renal, tabaco, COUNT(*) AS n
FROM #p
WHERE confirmado = 1
GROUP BY dia, epoc, asma, inmu, hta, cardio, obes, renal, tabaco
ORDER BY n DESC;

DROP TABLE #p;
