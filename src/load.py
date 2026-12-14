
import getpass
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, URL, text


# --------------------------------------------------
# 1. RUTAS DEL PROYECTO
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"


# --------------------------------------------------
# 2. CONFIGURACIÓN DE POSTGRESQL
# --------------------------------------------------

password = getpass.getpass("Contraseña de PostgreSQL: ")

url = URL.create(
    drivername="postgresql+psycopg",
    username="postgres",
    password=password,
    host="localhost",
    port=5432,
    database="f1_data_warehouse"
)

engine = create_engine(url)


# --------------------------------------------------
# 3. FUNCIONES AUXILIARES
# --------------------------------------------------

def convertir_fecha(valor):
    """Convierte una fecha del CSV a una fecha Python."""

    if pd.isna(valor):
        return None

    return pd.to_datetime(valor).date()


def convertir_hora(valor):
    """Convierte una hora ISO 8601 a una hora con zona horaria."""

    if pd.isna(valor):
        return None

    valor = str(valor).replace("Z", "+00:00")

    return datetime.fromisoformat(
        f"1970-01-01T{valor}"
    ).timetz()


def cargar_csv(nombre_archivo):
    """Lee un CSV de la carpeta data/processed."""

    ruta = PROCESSED_DIR / nombre_archivo

    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {ruta}"
        )

    return pd.read_csv(ruta, encoding="utf-8-sig")


# --------------------------------------------------
# 4. CARGA DE DATOS
# --------------------------------------------------

def cargar_datos():

    print("\nLeyendo archivos CSV...")

    escuderias = cargar_csv("dim_escuderias.csv")
    pilotos = cargar_csv("dim_pilotos.csv")
    carreras = cargar_csv("dim_carreras.csv")

    resultados = cargar_csv(
        "fact_resultados.csv",
        )

    print("Archivos CSV leídos correctamente.")

    # Convertir fechas
    pilotos["fecha_nacimiento"] = (
        pilotos["fecha_nacimiento"].apply(convertir_fecha)
    )

    carreras["fecha"] = (
        carreras["fecha"].apply(convertir_fecha)
    )

    resultados["fecha_carrera"] = (
        resultados["fecha_carrera"].apply(convertir_fecha)
    )

    # Convertir hora de las carreras
    carreras["hora"] = (
        carreras["hora"].apply(convertir_hora)
    )

    # Conservar los enteros anulables
    for columna in [
        "rango_vuelta_rapida",
        "numero_vuelta_rapida"
    ]:
        resultados[columna] = resultados[columna].astype("Int64")

    tablas = {
        "dim_escuderias": escuderias,
        "dim_pilotos": pilotos,
        "dim_carreras": carreras,
        "fact_resultados": resultados
    }

    print("\nCantidad de registros preparados:")

    for nombre, df in tablas.items():
        print(f"{nombre}: {len(df)}")


    # --------------------------------------------------
    # 5. VALIDAR Y CARGAR EN UNA TRANSACCIÓN
    # --------------------------------------------------

    print("\nConectando con PostgreSQL...")

    with engine.begin() as connection:

        # Comprobar que las cuatro tablas estén vacías
        for nombre in tablas:

            cantidad = connection.execute(
                text(f"SELECT COUNT(*) FROM {nombre}")
            ).scalar_one()

            if cantidad > 0:
                raise RuntimeError(
                    f"La tabla {nombre} ya contiene "
                    f"{cantidad} registros. Se canceló la carga."
                )

        print("Validación correcta: todas las tablas están vacías.")

        # Cargar primero las dimensiones
        orden_carga = [
            "dim_escuderias",
            "dim_pilotos",
            "dim_carreras",
            "fact_resultados"
        ]

        for nombre in orden_carga:

            df = tablas[nombre]

            df.to_sql(
                name=nombre,
                con=connection,
                if_exists="append",
                index=False,
                method="multi",
                chunksize=500
            )

            print(
                f"Tabla {nombre}: {len(df)} registros cargados."
            )

    print("\n¡Carga ETL completada correctamente!")


# --------------------------------------------------
# 6. EJECUCIÓN PRINCIPAL
# --------------------------------------------------

if __name__ == "__main__":

    try:
        cargar_datos()

    except Exception as error:
        print("\nERROR DURANTE LA CARGA:")
        print(error)

    finally:
        engine.dispose()
