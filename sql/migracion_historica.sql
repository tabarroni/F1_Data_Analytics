
-- =====================================================
-- F1 DATA ANALYTICS
-- MIGRACION PARA TEMPORADAS 2015-2025
-- =====================================================

BEGIN;

-- 1. Crear dimension historica de escuderias

CREATE TABLE IF NOT EXISTS dim_escuderias_temporada (
    escuderia_temporada_id VARCHAR(150) PRIMARY KEY,
    escuderia_id VARCHAR(100) NOT NULL,
    temporada INTEGER NOT NULL,
    nombre VARCHAR(150) NOT NULL,
    nacionalidad VARCHAR(100),

    CONSTRAINT uq_escuderia_temporada
        UNIQUE (escuderia_id, temporada),

    CONSTRAINT fk_escuderia_temporada
        FOREIGN KEY (escuderia_id)
        REFERENCES dim_escuderias(escuderia_id)
);

-- 2. Agregar referencia historica a resultados

ALTER TABLE fact_resultados
ADD COLUMN IF NOT EXISTS escuderia_temporada_id VARCHAR(150);

-- 3. Crear los registros historicos de 2025
-- utilizando los datos que ya existen.

INSERT INTO dim_escuderias_temporada (
    escuderia_temporada_id,
    escuderia_id,
    temporada,
    nombre,
    nacionalidad
)
SELECT
    e.escuderia_id || '_' || c.temporada,
    e.escuderia_id,
    c.temporada,
    e.nombre,
    e.nacionalidad
FROM fact_resultados f
JOIN dim_carreras c
    ON f.carrera_id = c.carrera_id
JOIN dim_escuderias e
    ON f.escuderia_id = e.escuderia_id
GROUP BY
    e.escuderia_id,
    c.temporada,
    e.nombre,
    e.nacionalidad
ON CONFLICT (escuderia_id, temporada) DO NOTHING;

-- 4. Actualizar los resultados existentes

UPDATE fact_resultados f
SET escuderia_temporada_id =
    f.escuderia_id || '_' || c.temporada
FROM dim_carreras c
WHERE f.carrera_id = c.carrera_id
AND f.escuderia_temporada_id IS NULL;

-- 5. Agregar clave foranea

ALTER TABLE fact_resultados
ADD CONSTRAINT fk_resultados_escuderia_temporada
FOREIGN KEY (escuderia_temporada_id)
REFERENCES dim_escuderias_temporada(
    escuderia_temporada_id
);

COMMIT;
