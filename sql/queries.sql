-- =====================================================
-- F1 DATA ANALYTICS
-- Análisis de la temporada 2025
-- =====================================================

-- 1. Ranking de pilotos por puntos obtenidos

SELECT
    p.piloto_id,
    p.nombre,
    p.apellido,
    SUM(r.puntos) AS puntos_totales,
    COUNT(*) FILTER (WHERE r.posicion = 1) AS victorias,
    COUNT(*) AS carreras_disputadas

FROM fact_resultados r

INNER JOIN dim_pilotos p
    ON r.piloto_id = p.piloto_id

INNER JOIN dim_carreras c
    ON r.carrera_id = c.carrera_id

WHERE c.temporada = 2025

GROUP BY
    p.piloto_id,
    p.nombre,
    p.apellido

ORDER BY
    puntos_totales DESC;


-- =====================================================
-- 2. Ranking de escuderias por puntos
-- =====================================================

SELECT
    e.nombre AS escuderia,
    SUM(r.puntos) AS puntos_totales,

    COUNT(*) FILTER (
        WHERE r.posicion = 1
    ) AS victorias,

    COUNT(DISTINCT r.piloto_id) AS pilotos_utilizados

FROM fact_resultados r

INNER JOIN dim_escuderias e
    ON r.escuderia_id = e.escuderia_id

INNER JOIN dim_carreras c
    ON r.carrera_id = c.carrera_id

WHERE c.temporada = 2025

GROUP BY
    e.escuderia_id,
    e.nombre

ORDER BY
    puntos_totales DESC,
    victorias DESC;

-- =====================================================
-- 3. Victorias por piloto
-- =====================================================

SELECT
    p.nombre,
    p.apellido,
    COUNT(*) AS victorias

FROM fact_resultados r

INNER JOIN dim_pilotos p
    ON r.piloto_id = p.piloto_id

INNER JOIN dim_carreras c
    ON r.carrera_id = c.carrera_id

WHERE
    c.temporada = 2025
    AND r.posicion = 1

GROUP BY
    p.piloto_id,
    p.nombre,
    p.apellido

ORDER BY
    victorias DESC,
    p.apellido ASC;

-- =====================================================
-- 4. Posicion promedio por piloto
-- =====================================================

SELECT
    p.nombre,
    p.apellido,

    ROUND(
        AVG(r.posicion),
        2
    ) AS posicion_promedio,

    COUNT(r.posicion) AS carreras_con_posicion

FROM fact_resultados r

INNER JOIN dim_pilotos p
    ON r.piloto_id = p.piloto_id

INNER JOIN dim_carreras c
    ON r.carrera_id = c.carrera_id

WHERE
    c.temporada = 2025
    AND r.posicion IS NOT NULL

GROUP BY
    p.piloto_id,
    p.nombre,
    p.apellido

ORDER BY
    posicion_promedio ASC,
    p.apellido ASC;


-- =====================================================
-- 5. Abandonos por piloto
-- =====================================================

SELECT
    p.nombre,
    p.apellido,

    COUNT(*) AS abandonos

FROM fact_resultados r

INNER JOIN dim_pilotos p
    ON r.piloto_id = p.piloto_id

INNER JOIN dim_carreras c
    ON r.carrera_id = c.carrera_id

WHERE
    c.temporada = 2025
    AND r.estado = 'Retired'

GROUP BY
    p.piloto_id,
    p.nombre,
    p.apellido

ORDER BY
    abandonos DESC,
    p.apellido ASC;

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