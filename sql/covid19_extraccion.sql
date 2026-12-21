/* =====================================================================
   Extracción para el artículo desde la base SIGES (SQL Server 2016 o posterior)
   Usa: dbo.COVID19MEXICO2020, 2021, 2022 y 2023.

   No usa dbo.200602COVID19MEXICO (corte del 2 de junio de 2020: repetiría
   casos de 2020) ni las tablas de SISVER CDMX (otra fuente).

   1. Elige el alcance en los parámetros (nacional o solo Oaxaca).
   2. Ejecuta TODO el script de una vez. Devuelve 5 resultados. El primero es
      informativo; guarda los otros cuatro como CSV con encabezados y punto decimal:
        2.o -> r0.csv     3.o -> r1.csv     4.o -> r2.csv     5.o -> r3.csv
   Solo lee tus tablas; trabaja en una tabla temporal.
   Los resultados son conteos y promedios. Ojo: en un municipio con 1 solo caso,
   el renglón de r1 equivale a ese registro (la fuente es de datos abiertos).

   Catálogo DGE: 1 = Sí, 2 = No, 97/98/99 = no aplica / se ignora / no especificado.
   Aquí 97/98/99 cuentan como "No".
   ===================================================================== */
SET NOCOUNT ON;

DECLARE @entidad int  = NULL;          -- NULL = nacional; 20 = Oaxaca
DECLARE @inicio  date = '2020-01-01';  -- por fecha de inicio de síntomas
DECLARE @fin     date = '2023-12-31';  -- para 2020-2022 usa '2022-12-31'

/* ---------- Informativo: tamaño de todas las tablas de COVID ----------
   Busca aquí 14,732,296, 2,759,677 y 58,497. */
SELECT t.name AS tabla, SUM(p.rows) AS registros
FROM sys.tables AS t
JOIN sys.partitions AS p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
WHERE t.name LIKE '%covid%'
GROUP BY t.name
ORDER BY registros DESC;

/* ---------- Paso 1. Base limpia por registro (tabla temporal) ---------- */
DROP TABLE IF EXISTS #p;
CREATE TABLE #p (
    anio int, ent int, mun int, edad int,
    confirmado int, hosp int, neum int, uci int, intub int, defun int,
    dia int, epoc int, asma int, inmu int, hta int, cardio int, obes int, renal int, tabaco int,
    n_comorb  AS (dia + epoc + asma + inmu + hta + cardio + obes + renal + tabaco),
    severidad AS (neum + uci + intub)
);

DECLARE @anio int = 2020, @tabla nvarchar(200), @clasif nvarchar(60), @sql nvarchar(max);
WHILE @anio <= 2023
BEGIN
    SET @tabla = N'dbo.COVID19MEXICO' + CAST(@anio AS nvarchar(4));
    IF OBJECT_ID(@tabla) IS NULL
        PRINT 'No existe ' + @tabla;
    ELSE
    BEGIN
        -- En los archivos recientes la DGE cambió el nombre de esta columna
        SET @clasif = CASE WHEN COL_LENGTH(@tabla, 'CLASIFICACION_FINAL') IS NOT NULL
                           THEN N'CLASIFICACION_FINAL' ELSE N'CLASIFICACION_FINAL_COVID' END;
        SET @sql = N'
        INSERT INTO #p (anio, ent, mun, edad, confirmado, hosp, neum, uci, intub, defun,
                        dia, epoc, asma, inmu, hta, cardio, obes, renal, tabaco)
        SELECT @a,
            TRY_CONVERT(int, ENTIDAD_RES), TRY_CONVERT(int, MUNICIPIO_RES), TRY_CONVERT(int, EDAD),
            CASE WHEN TRY_CONVERT(int, ' + @clasif + N') IN (1, 2, 3) THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, TIPO_PACIENTE)  = 2 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, NEUMONIA)       = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, UCI)            = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, INTUBADO)       = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(date, FECHA_DEF) BETWEEN ''2020-01-01'' AND ''2026-12-31'' THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, DIABETES)       = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, EPOC)           = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, ASMA)           = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, INMUSUPR)       = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, HIPERTENSION)   = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, CARDIOVASCULAR) = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, OBESIDAD)       = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, RENAL_CRONICA)  = 1 THEN 1 ELSE 0 END,
            CASE WHEN TRY_CONVERT(int, TABAQUISMO)     = 1 THEN 1 ELSE 0 END
        FROM ' + @tabla + N'
        WHERE TRY_CONVERT(int, EDAD) BETWEEN 0 AND 120
          AND TRY_CONVERT(int, ENTIDAD_RES) BETWEEN 1 AND 32
          AND TRY_CONVERT(int, MUNICIPIO_RES) BETWEEN 1 AND 996
          AND TRY_CONVERT(date, FECHA_SINTOMAS) BETWEEN @i AND @f
          AND (@e IS NULL OR TRY_CONVERT(int, ENTIDAD_RES) = @e);';
        EXEC sp_executesql @sql, N'@a int, @i date, @f date, @e int', @anio, @inicio, @fin, @entidad;
    END;
    SET @anio += 1;
END;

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
