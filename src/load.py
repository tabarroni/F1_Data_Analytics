import getpass
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, URL, text


# =====================================================
# 1. CONFIGURACION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"


# =====================================================
# 2. CONEXION POSTGRESQL
# =====================================================

def crear_conexion():

    password = getpass.getpass(
        "Contraseña de PostgreSQL: "
    )

    url = URL.create(
        drivername="postgresql+psycopg",
        username="postgres",
        password=password,
        host="localhost",
        port=5432,
        database="f1_data_warehouse"
    )

    return create_engine(url)


# =====================================================
# 3. FUNCIONES AUXILIARES
# =====================================================

def convertir_fecha(valor):

    if pd.isna(valor):
        return None

    return pd.to_datetime(valor).date()


def convertir_hora(valor):

    if pd.isna(valor):
        return None

    valor = str(valor).replace("Z", "+00:00")

    return datetime.fromisoformat(
        f"1970-01-01T{valor}"
    ).timetz()


def cargar_csv(nombre):

    ruta = PROCESSED_DIR / nombre

    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontro el archivo: {ruta}"
        )

    return pd.read_csv(
        ruta,
        encoding="utf-8-sig"
    )


# =====================================================
# 4. LEER Y PREPARAR LOS CSV
# =====================================================

def preparar_datos():

    print("\nLeyendo archivos CSV...")

    tablas = {
        "dim_escuderias": cargar_csv(
            "dim_escuderias.csv"
        ),

        "dim_pilotos": cargar_csv(
            "dim_pilotos.csv"
        ),

        "dim_escuderias_temporada": cargar_csv(
            "dim_escuderias_temporada.csv"
        ),

        "dim_carreras": cargar_csv(
            "dim_carreras.csv"
        ),

        "fact_resultados": cargar_csv(
            "fact_resultados.csv"
        )
    }

    # Fechas

    tablas["dim_pilotos"]["fecha_nacimiento"] = (
        tablas["dim_pilotos"]["fecha_nacimiento"]
        .apply(convertir_fecha)
    )

    tablas["dim_carreras"]["fecha"] = (
        tablas["dim_carreras"]["fecha"]
        .apply(convertir_fecha)
    )

    tablas["fact_resultados"]["fecha_carrera"] = (
        tablas["fact_resultados"]["fecha_carrera"]
        .apply(convertir_fecha)
    )

    # Horas

    tablas["dim_carreras"]["hora"] = (
        tablas["dim_carreras"]["hora"]
        .apply(convertir_hora)
    )

    print("\nRegistros preparados:")

    for nombre, df in tablas.items():
        print(f"{nombre}: {len(df)}")

    return tablas


# =====================================================
# 5. CREAR TABLAS TEMPORALES
# =====================================================

def crear_tablas_temporales(connection):

    nombres = [
        "dim_escuderias",
        "dim_pilotos",
        "dim_escuderias_temporada",
        "dim_carreras",
        "fact_resultados"
    ]

    for nombre in nombres:

        connection.execute(
            text(
                f"""
                CREATE TEMP TABLE stg_{nombre}
                AS SELECT * FROM public.{nombre}
                WITH NO DATA
                """
            )
        )

    print("\nTablas temporales creadas.")


# =====================================================
# 6. CARGAR CSV EN TABLAS TEMPORALES
# =====================================================

def cargar_tablas_temporales(connection, tablas):

    for nombre, df in tablas.items():

        df.to_sql(
            name=f"stg_{nombre}",
            con=connection,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=500
        )

        print(
            f"Temporal {nombre}: "
            f"{len(df)} registros preparados."
        )


# =====================================================
# 7. INSERTAR DIMENSIONES
# =====================================================

def insertar_dimensiones(connection):

    orden = [
        "dim_escuderias",
        "dim_pilotos",
        "dim_escuderias_temporada",
        "dim_carreras"
    ]

    for nombre in orden:

        columnas = {
            "dim_escuderias": """
                escuderia_id,
                nombre,
                nacionalidad
            """,

            "dim_pilotos": """
                piloto_id,
                numero_permanente,
                codigo,
                nombre,
                apellido,
                fecha_nacimiento,
                nacionalidad
            """,

            "dim_escuderias_temporada": """
                escuderia_temporada_id,
                escuderia_id,
                temporada,
                nombre,
                nacionalidad
            """,

            "dim_carreras": """
                carrera_id,
                temporada,
                ronda,
                nombre_carrera,
                fecha,
                hora,
                circuito_id,
                nombre_circuito,
                localidad,
                pais
            """
        }

        resultado = connection.execute(
            text(
                f"""
                INSERT INTO public.{nombre} (
                    {columnas[nombre]}
                )
                SELECT
                    {columnas[nombre]}
                FROM stg_{nombre}
                ON CONFLICT DO NOTHING
                """
            )
        )

        print(
            f"{nombre}: "
            f"{resultado.rowcount} registros nuevos."
        )


# =====================================================
# 8. INSERTAR TABLA DE HECHOS
# =====================================================

def insertar_resultados(connection):

    resultado = connection.execute(
        text(
            """
            INSERT INTO public.fact_resultados (
                carrera_id,
                piloto_id,
                escuderia_id,
                escuderia_temporada_id,
                numero_coche,
                posicion,
                posicion_texto,
                puntos,
                vueltas,
                estado,
                parrilla_salida,
                tiempo_carrera,
                rango_vuelta_rapida,
                numero_vuelta_rapida,
                tiempo_vuelta_rapida,
                fecha_carrera
            )
            SELECT
                carrera_id,
                piloto_id,
                escuderia_id,
                escuderia_temporada_id,
                numero_coche,
                posicion,
                posicion_texto,
                puntos,
                vueltas,
                estado,
                parrilla_salida,
                tiempo_carrera,
                rango_vuelta_rapida,
                numero_vuelta_rapida,
                tiempo_vuelta_rapida,
                fecha_carrera
            FROM stg_fact_resultados
            ON CONFLICT (carrera_id, piloto_id)
            DO NOTHING
            """
        )
    )

    print(
        "\nResultados nuevos insertados:",
        resultado.rowcount
    )


# =====================================================
# 9. VERIFICAR RESULTADOS
# =====================================================

def verificar_carga(connection):

    print("\n" + "=" * 50)
    print("VERIFICACION DEL DATA WAREHOUSE")
    print("=" * 50)

    tablas = [
        "dim_escuderias",
        "dim_pilotos",
        "dim_escuderias_temporada",
        "dim_carreras",
        "fact_resultados"
    ]

    for nombre in tablas:

        cantidad = connection.execute(
            text(
                f"SELECT COUNT(*) FROM public.{nombre}"
            )
        ).scalar_one()

        print(f"{nombre}: {cantidad}")

    # Resultados por temporada

    print("\nResultados por temporada:")

    filas = connection.execute(
        text(
            """
            SELECT
                c.temporada,
                COUNT(*) AS resultados
            FROM fact_resultados f
            JOIN dim_carreras c
                ON f.carrera_id = c.carrera_id
            GROUP BY c.temporada
            ORDER BY c.temporada
            """
        )
    ).fetchall()

    for fila in filas:
        print(
            f"{fila.temporada}: "
            f"{fila.resultados}"
        )

    # Referencias históricas nulas

    nulos = connection.execute(
        text(
            """
            SELECT COUNT(*)
            FROM fact_resultados
            WHERE escuderia_temporada_id IS NULL
            """
        )
    ).scalar_one()

    print(
        "\nReferencias historicas nulas:",
        nulos
    )

    if nulos > 0:
        raise RuntimeError(
            "Existen resultados sin referencia historica."
        )

    # Validar total esperado

    total = connection.execute(
        text(
            "SELECT COUNT(*) FROM fact_resultados"
        )
    ).scalar_one()

    if total != 4698:
        raise RuntimeError(
            f"Se esperaban 4698 resultados y existen {total}."
        )

    print("\nVALIDACION COMPLETADA CORRECTAMENTE.")


# =====================================================
# 10. EJECUCION PRINCIPAL
# =====================================================

def cargar_datos():

    engine = crear_conexion()

    try:

        tablas = preparar_datos()

        print("\nIniciando carga incremental...")

        with engine.begin() as connection:

            crear_tablas_temporales(connection)

            cargar_tablas_temporales(
                connection,
                tablas
            )

            insertar_dimensiones(connection)

            insertar_resultados(connection)

            verificar_carga(connection)

        print(
            "\n¡CARGA HISTORICA COMPLETADA CORRECTAMENTE!"
        )

    except Exception:

        print(
            "\nERROR: la transaccion fue cancelada. "
            "Los cambios de esta carga no se confirmaron."
        )

        raise

    finally:

        engine.dispose()


if __name__ == "__main__":

    cargar_datos()
