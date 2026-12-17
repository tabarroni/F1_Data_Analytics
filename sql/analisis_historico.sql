-- ==========================================
-- ANALISIS 1: CAMPEONATO DE PILOTOS
-- Periodo: 2015-2025
-- ==========================================
-- Pegar aqui la consulta de pilotos
SELECT
    c.temporada,
    p.nombre || ' ' || p.apellido AS piloto,
    SUM(f.puntos) AS puntos_totales,
    COUNT(*) FILTER (WHERE f.posicion = 1) AS victorias
FROM fact_resultados f
JOIN dim_carreras c
    ON f.carrera_id = c.carrera_id
JOIN dim_pilotos p
    ON f.piloto_id = p.piloto_id
GROUP BY
    c.temporada,
    p.piloto_id,
    p.nombre,
    p.apellido
ORDER BY
    c.temporada,
    puntos_totales DESC;
-- ==========================================
-- ANALISIS 2: CAMPEONATO DE CONSTRUCTORES
-- Periodo: 2015-2025
-- ==========================================
-- Pegar aqui la consulta de constructores
SELECT
    c.temporada,
    e.nombre AS escuderia,
    SUM(f.puntos) AS puntos_totales,
    COUNT(*) FILTER (WHERE f.posicion = 1) AS victorias
FROM fact_resultados f
JOIN dim_carreras c
    ON f.carrera_id = c.carrera_id
JOIN dim_escuderias_temporada e
    ON f.escuderia_temporada_id = e.escuderia_temporada_id
GROUP BY
    c.temporada,
    e.escuderia_temporada_id,
    e.nombre
ORDER BY
    c.temporada,
    puntos_totales DESC;
    -- ==========================================
-- ANALISIS 3: PILOTOS CON MAS VICTORIAS
-- Periodo: 2015-2025
-- ==========================================

SELECT
    p.nombre || ' ' || p.apellido AS piloto,
    COUNT(*) AS victorias_totales,
    SUM(f.puntos) AS puntos_totales
FROM fact_resultados f
JOIN dim_pilotos p
    ON f.piloto_id = p.piloto_id
WHERE f.posicion = 1
GROUP BY
    p.piloto_id,
    p.nombre,
    p.apellido
ORDER BY
    victorias_totales DESC,
    puntos_totales DESC;
    -- ==========================================
-- ANALISIS 4: PODIOS POR PILOTO
-- Periodo: 2015-2025
-- ==========================================

SELECT
    p.nombre || ' ' || p.apellido AS piloto,

    COUNT(*) FILTER (
        WHERE f.posicion = 1
    ) AS primeros_lugares,

    COUNT(*) FILTER (
        WHERE f.posicion = 2
    ) AS segundos_lugares,

    COUNT(*) FILTER (
        WHERE f.posicion = 3
    ) AS terceros_lugares,

    COUNT(*) FILTER (
        WHERE f.posicion IN (1, 2, 3)
    ) AS podios_totales

FROM fact_resultados f

JOIN dim_pilotos p
    ON f.piloto_id = p.piloto_id

WHERE f.posicion IN (1, 2, 3)

GROUP BY
    p.piloto_id,
    p.nombre,
    p.apellido

ORDER BY
    podios_totales DESC;
    -- ==========================================
-- ANALISIS 5: EVOLUCION DE PUNTOS POR PILOTO
-- Periodo: 2015-2025
-- ==========================================

SELECT
    c.temporada,
    p.nombre || ' ' || p.apellido AS piloto,
    SUM(f.puntos) AS puntos_totales

FROM fact_resultados f

JOIN dim_carreras c
    ON f.carrera_id = c.carrera_id

JOIN dim_pilotos p
    ON f.piloto_id = p.piloto_id

GROUP BY
    c.temporada,
    p.piloto_id,
    p.nombre,
    p.apellido

ORDER BY
    piloto,
    c.temporada;
-- ==========================================
-- ANALISIS 6: PUNTOS TOTALES POR ESCUDERIA
-- Periodo: 2015-2025
-- ==========================================

SELECT
    e.nombre AS escuderia,
    SUM(f.puntos) AS puntos_totales,
    COUNT(*) FILTER (
        WHERE f.posicion = 1
    ) AS victorias,
    COUNT(*) FILTER (
        WHERE f.posicion IN (1, 2, 3)
    ) AS podios

FROM fact_resultados f

JOIN dim_escuderias_temporada e
    ON f.escuderia_temporada_id = e.escuderia_temporada_id

GROUP BY
    e.escuderia_id,
    e.nombre

ORDER BY
    puntos_totales DESC;
-- ==========================================
-- ANALISIS 7: EVOLUCION DE ESCUDERIAS
-- Periodo: 2015-2025
-- ==========================================

SELECT
    c.temporada,
    e.nombre AS escuderia,
    SUM(f.puntos) AS puntos_totales,

    COUNT(*) FILTER (
        WHERE f.posicion = 1
    ) AS victorias,

    COUNT(*) FILTER (
        WHERE f.posicion IN (1, 2, 3)
    ) AS podios

FROM fact_resultados f

JOIN dim_carreras c
    ON f.carrera_id = c.carrera_id

JOIN dim_escuderias_temporada e
    ON f.escuderia_temporada_id = e.escuderia_temporada_id

GROUP BY
    c.temporada,
    e.escuderia_temporada_id,
    e.nombre

ORDER BY
    c.temporada,
    puntos_totales DESC;

-- ==========================================
-- ANALISIS 8: MEJORES RESULTADOS POR CARRERA
-- Periodo: 2015-2025
-- ==========================================

SELECT
    c.temporada,
    c.nombre_carrera,
    p.nombre || ' ' || p.apellido AS piloto,
    e.nombre AS escuderia,
    f.posicion,
    f.puntos

FROM fact_resultados f

JOIN dim_carreras c
    ON f.carrera_id = c.carrera_id

JOIN dim_pilotos p
    ON f.piloto_id = p.piloto_id

JOIN dim_escuderias_temporada e
    ON f.escuderia_temporada_id = e.escuderia_temporada_id

WHERE f.puntos > 0

ORDER BY
    f.puntos DESC,
    c.temporada,
    c.ronda

LIMIT 20;
-- ==========================================
-- ANALISIS 9: CARRERAS DISPUTADAS POR PILOTO
-- Periodo: 2015-2025
-- ==========================================

SELECT
    p.nombre || ' ' || p.apellido AS piloto,

    COUNT(*) AS carreras_registradas,

    COUNT(*) FILTER (
        WHERE f.posicion IS NOT NULL
    ) AS resultados_con_posicion,

    SUM(f.puntos) AS puntos_totales,

    ROUND(
        AVG(f.puntos),
        2
    ) AS promedio_puntos

FROM fact_resultados f

JOIN dim_pilotos p
    ON f.piloto_id = p.piloto_id

GROUP BY
    p.piloto_id,
    p.nombre,
    p.apellido

ORDER BY
    carreras_registradas DESC;
    -- ==========================================
-- ANALISIS 10: PORCENTAJE DE CARRERAS CON PUNTOS
-- Periodo: 2015-2025
-- ==========================================

SELECT
    p.nombre || ' ' || p.apellido AS piloto,

    COUNT(*) AS carreras_registradas,

    COUNT(*) FILTER (
        WHERE f.puntos > 0
    ) AS carreras_con_puntos,

    ROUND(
        COUNT(*) FILTER (
            WHERE f.puntos > 0
        ) * 100.0 / COUNT(*),
        2
    ) AS porcentaje_carreras_con_puntos

FROM fact_resultados f

JOIN dim_pilotos p
    ON f.piloto_id = p.piloto_id

GROUP BY
    p.piloto_id,
    p.nombre,
    p.apellido

ORDER BY
    porcentaje_carreras_con_puntos DESC,
    carreras_registradas DESC;