from pathlib import Path
import json
import pandas as pd

# ==========================================
# CONFIGURACION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

TEMPORADA = 2025

ARCHIVO_ENTRADA = RAW_DIR / f"resultados_f1_{TEMPORADA}.json"


# ==========================================
# FUNCION DE LECTURA
# ==========================================

def cargar_datos():

    print("Cargando datos originales...")

    with open(ARCHIVO_ENTRADA, "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)

    print(f"Temporada: {datos['season']}")
    print(f"Carreras: {datos['total_races']}")

    return datos


# ==========================================
# TRANSFORMACION
# ==========================================

def transformar_datos(datos):

    print("\nTransformando datos...")

    registros_resultados = []
    registros_pilotos = {}
    registros_escuderias = {}
    registros_carreras = {}

    # Recorrer todas las carreras
    for carrera in datos["races"]:

        temporada = carrera["season"]
        ronda = carrera["round"]

        carrera_id = f"{temporada}_{ronda}"

        circuito = carrera.get("Circuit", {})
        ubicacion = circuito.get("Location", {})

        # ----------------------------------
        # DIMENSION CARRERAS
        # ----------------------------------

        registros_carreras[carrera_id] = {
            "carrera_id": carrera_id,
            "temporada": temporada,
            "ronda": ronda,
            "nombre_carrera": carrera.get("raceName"),
            "fecha": carrera.get("date"),
            "hora": carrera.get("time"),
            "circuito_id": circuito.get("circuitId"),
            "nombre_circuito": circuito.get("circuitName"),
            "localidad": ubicacion.get("locality"),
            "pais": ubicacion.get("country")
        }

        # Recorrer resultados de cada carrera
        for resultado in carrera.get("Results", []):

            piloto = resultado.get("Driver", {})
            escuderia = resultado.get("Constructor", {})

            piloto_id = piloto.get("driverId")
            escuderia_id = escuderia.get("constructorId")

            # ----------------------------------
            # DIMENSION PILOTOS
            # ----------------------------------

            if piloto_id:

                registros_pilotos[piloto_id] = {
                    "piloto_id": piloto_id,
                    "numero_permanente": piloto.get("permanentNumber"),
                    "codigo": piloto.get("code"),
                    "nombre": piloto.get("givenName"),
                    "apellido": piloto.get("familyName"),
                    "fecha_nacimiento": piloto.get("dateOfBirth"),
                    "nacionalidad": piloto.get("nationality")
                }

            # ----------------------------------
            # DIMENSION ESCUDERIAS
            # ----------------------------------

            if escuderia_id:

                registros_escuderias[escuderia_id] = {
                    "escuderia_id": escuderia_id,
                    "nombre": escuderia.get("name"),
                    "nacionalidad": escuderia.get("nationality")
                }

            # ----------------------------------
            # TABLA DE HECHOS
            # ----------------------------------

            vuelta_rapida = resultado.get("FastestLap", {})

            tiempo_vuelta = vuelta_rapida.get("Time", {})

            tiempo_carrera = resultado.get("Time", {})

            registros_resultados.append({

                "carrera_id": carrera_id,
                "piloto_id": piloto_id,
                "escuderia_id": escuderia_id,

                "numero_coche": resultado.get("number"),
                "posicion": resultado.get("position"),
                "posicion_texto": resultado.get("positionText"),

                "puntos": resultado.get("points"),
                "vueltas": resultado.get("laps"),

                "estado": resultado.get("status"),

                "parrilla_salida": resultado.get("grid"),

                "tiempo_carrera": tiempo_carrera.get("time"),

                "rango_vuelta_rapida": vuelta_rapida.get("rank"),
                "numero_vuelta_rapida": vuelta_rapida.get("lap"),
                "tiempo_vuelta_rapida": tiempo_vuelta.get("time")
            })

    # ======================================
    # CREAR DATAFRAMES
    # ======================================

    fact_resultados = pd.DataFrame(registros_resultados)

    dim_pilotos = pd.DataFrame(
        registros_pilotos.values()
    )

    dim_escuderias = pd.DataFrame(
        registros_escuderias.values()
    )

    dim_carreras = pd.DataFrame(
        registros_carreras.values()
    )

    # ======================================
    # LIMPIEZA Y TIPOS DE DATOS
    # ======================================

    columnas_numericas = [
        "posicion",
        "puntos",
        "vueltas",
        "parrilla_salida",
        "rango_vuelta_rapida",
        "numero_vuelta_rapida"
    ]

    for columna in columnas_numericas:

        fact_resultados[columna] = pd.to_numeric(
            fact_resultados[columna],
            errors="coerce"
        )

    # Convertir vueltas rápidas a enteros anulables
    # Int64 permite almacenar enteros y valores nulos

    columnas_enteras_nullable = [
        "rango_vuelta_rapida",
        "numero_vuelta_rapida"
    ]

    for columna in columnas_enteras_nullable:

        fact_resultados[columna] = (
            fact_resultados[columna].astype("Int64")
        )

    # ----------------------------------
    # FECHA DE CADA CARRERA
    # ----------------------------------

    fact_resultados["fecha_carrera"] = pd.to_datetime(
        fact_resultados["carrera_id"].map(
            dim_carreras.set_index("carrera_id")["fecha"]
        ),
        errors="coerce"
    )

    # ----------------------------------
    # FECHAS DE LAS DIMENSIONES
    # ----------------------------------

    dim_carreras["fecha"] = pd.to_datetime(
        dim_carreras["fecha"],
        errors="coerce"
    )

    dim_pilotos["fecha_nacimiento"] = pd.to_datetime(
        dim_pilotos["fecha_nacimiento"],
        errors="coerce"
    )

    # ======================================
    # ORDENAR TABLAS
    # ======================================

    fact_resultados = fact_resultados.sort_values(
        ["carrera_id", "posicion"],
        na_position="last"
    )

    dim_carreras = dim_carreras.sort_values(
        ["temporada", "ronda"]
    )

    # ======================================
    # GUARDAR ARCHIVOS CSV
    # ======================================

    tablas = {
        "fact_resultados": fact_resultados,
        "dim_pilotos": dim_pilotos,
        "dim_escuderias": dim_escuderias,
        "dim_carreras": dim_carreras
    }

    for nombre, dataframe in tablas.items():

        ruta = PROCESSED_DIR / f"{nombre}.csv"

        dataframe.to_csv(
            ruta,
            index=False,
            encoding="utf-8-sig"
        )

        print(
            f"{nombre}: {len(dataframe)} registros guardados."
        )

    return tablas


# ==========================================
# VALIDACION
# ==========================================

def validar_datos(tablas):

    print("\nVALIDACION DE DATOS")
    print("=" * 40)

    for nombre, dataframe in tablas.items():

        print(f"\nTabla: {nombre}")

        print(f"Filas: {len(dataframe)}")
        print(f"Columnas: {len(dataframe.columns)}")

        print(
            "Valores nulos:",
            dataframe.isnull().sum().sum()
        )

        print(
            "Duplicados:",
            dataframe.duplicated().sum()
        )

        # ----------------------------------
        # ANALISIS DETALLADO DE VALORES NULOS
        # ----------------------------------

        if nombre == "fact_resultados":

            print("\nDETALLE DE VALORES NULOS")

            nulos = dataframe.isnull().sum()

            porcentaje = (
                dataframe.isnull().mean() * 100
            ).round(2)

            resumen_nulos = pd.DataFrame({
                "valores_nulos": nulos,
                "porcentaje": porcentaje
            })

            resumen_nulos = resumen_nulos[
                resumen_nulos["valores_nulos"] > 0
            ]

            print(
                resumen_nulos.sort_values(
                    by="valores_nulos",
                    ascending=False
                )
            )


# ==========================================
# EJECUCION PRINCIPAL
# ==========================================

if __name__ == "__main__":

    datos = cargar_datos()

    tablas = transformar_datos(datos)

    validar_datos(tablas)

    print("\nTRANSFORMACION FINALIZADA")
