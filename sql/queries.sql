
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
