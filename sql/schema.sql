
-- =====================================================
-- PROYECTO: F1 DATA ANALYTICS
-- BASE DE DATOS: f1_data_warehouse
-- MODELO: Esquema dimensional en estrella
-- =====================================================

BEGIN;

-- -----------------------------------------------------
-- 1. DIMENSION: ESCUDERIAS
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS dim_escuderias (
    escuderia_id VARCHAR(100) PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    nacionalidad VARCHAR(100)
);

-- -----------------------------------------------------
-- 2. DIMENSION: PILOTOS
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS dim_pilotos (
    piloto_id VARCHAR(100) PRIMARY KEY,
    numero_permanente INTEGER NOT NULL,
    codigo VARCHAR(10),
    nombre VARCHAR(100) NOT NULL,
    apellido VARCHAR(100) NOT NULL,
    fecha_nacimiento DATE,
    nacionalidad VARCHAR(100)
);

-- -----------------------------------------------------
-- 3. DIMENSION: CARRERAS
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS dim_carreras (
    carrera_id VARCHAR(50) PRIMARY KEY,
    temporada INTEGER NOT NULL,
    ronda INTEGER NOT NULL,
    nombre_carrera VARCHAR(150) NOT NULL,
    fecha DATE NOT NULL,
    hora TIME WITH TIME ZONE,
    circuito_id VARCHAR(100),
    nombre_circuito VARCHAR(200),
    localidad VARCHAR(100),
    pais VARCHAR(100)
);

-- -----------------------------------------------------
-- 4. TABLA DE HECHOS: RESULTADOS
-- -----------------------------------------------------

CREATE TABLE IF NOT EXISTS fact_resultados (
    carrera_id VARCHAR(50) NOT NULL,
    piloto_id VARCHAR(100) NOT NULL,
    escuderia_id VARCHAR(100) NOT NULL,

    numero_coche INTEGER,
    posicion INTEGER,
    posicion_texto VARCHAR(20),
    puntos NUMERIC(6,2),
    vueltas INTEGER,
    estado VARCHAR(100),
    parrilla_salida INTEGER,

    tiempo_carrera VARCHAR(50),

    rango_vuelta_rapida SMALLINT,
    numero_vuelta_rapida INTEGER,
    tiempo_vuelta_rapida VARCHAR(50),

    fecha_carrera DATE,

    -- Clave primaria compuesta
    CONSTRAINT pk_fact_resultados
        PRIMARY KEY (carrera_id, piloto_id),

    -- Relaciones con las dimensiones
    CONSTRAINT fk_resultados_carrera
        FOREIGN KEY (carrera_id)
        REFERENCES dim_carreras(carrera_id),

    CONSTRAINT fk_resultados_piloto
        FOREIGN KEY (piloto_id)
        REFERENCES dim_pilotos(piloto_id),

    CONSTRAINT fk_resultados_escuderia
        FOREIGN KEY (escuderia_id)
        REFERENCES dim_escuderias(escuderia_id)
);

-- -----------------------------------------------------
-- 5. INDICES PARA CONSULTAS
-- -----------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_resultados_piloto
    ON fact_resultados(piloto_id);

CREATE INDEX IF NOT EXISTS idx_resultados_escuderia
    ON fact_resultados(escuderia_id);

CREATE INDEX IF NOT EXISTS idx_carreras_temporada
    ON dim_carreras(temporada);

COMMIT;

-- =====================================================
-- FIN DEL ESQUEMA
-- =====================================================
