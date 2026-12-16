from pathlib import Path
import json
import pandas as pd

# =====================================================
# 1. CONFIGURACION
# =====================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

TEMPORADAS = list(range(2015, 2026))


# =====================================================
# 2. LECTURA DE DATOS
# =====================================================

def cargar_datos():

    print("=" * 55)
    print("CARGANDO TEMPORADAS HISTORICAS")
    print("=" * 55)

    datos_temporadas = []

    for temporada in TEMPORADAS:

        archivo = RAW_DIR / f"resultados_f1_{temporada}.json"

        if not archivo.exists():
            raise FileNotFoundError(
                f"No se encontro el archivo: {archivo}"
            )

        with open(archivo, "r", encoding="utf-8") as f:
            datos = json.load(f)

        temporada_archivo = int(datos["season"])

        if temporada_archivo != temporada:
            raise ValueError(
                f"El archivo {archivo.name} contiene "
                f"la temporada {temporada_archivo}."
            )

        print(
            f"Temporada {temporada}: "
            f"{datos['total_races']} carreras"
        )

        datos_temporadas.append(datos)

    print("\nTodas las temporadas fueron leidas correctamente.")

    return datos_temporadas


# =====================================================
# 3. TRANSFORMACION
# =====================================================

def transformar_datos(datos_temporadas):

    print("\nTransformando datos historicos...")

    registros_resultados = []
    registros_pilotos = {}
    registros_escuderias = {}
    registros_escuderias_temporada = {}
    registros_carreras = {}

    # -------------------------------------------------
    # RECORRER TODAS LAS TEMPORADAS
    # -------------------------------------------------

    for datos in datos_temporadas:

        temporada_archivo = int(datos["season"])

        print(f"Procesando temporada {temporada_archivo}...")

        for carrera in datos["races"]:

            temporada = int(carrera["season"])
            ronda = int(carrera["round"])

            if temporada != temporada_archivo:
                raise ValueError(
                    f"Temporada incorrecta en carrera: {carrera}"
                )

            carrera_id = f"{temporada}_{ronda}"

            circuito = carrera.get("Circuit", {})
            ubicacion = circuito.get("Location", {})

            # -----------------------------------------
            # DIMENSION CARRERAS
            # -----------------------------------------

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

            # -----------------------------------------
            # RESULTADOS DE CADA CARRERA
            # -----------------------------------------

            for resultado in carrera.get("Results", []):

                piloto = resultado.get("Driver", {})
                escuderia = resultado.get("Constructor", {})

                piloto_id = piloto.get("driverId")
                escuderia_id = escuderia.get("constructorId")

                if not piloto_id or not escuderia_id:
                    raise ValueError(
                        f"Resultado sin piloto o escuderia: "
                        f"{carrera_id}"
                    )

                # -------------------------------------
                # DIMENSION PILOTOS
                # -------------------------------------

                if piloto_id not in registros_pilotos:

                    registros_pilotos[piloto_id] = {
                        "piloto_id": piloto_id,
                        "numero_permanente": piloto.get(
                            "permanentNumber"
                        ),
                        "codigo": piloto.get("code"),
                        "nombre": piloto.get("givenName"),
                        "apellido": piloto.get("familyName"),
                        "fecha_nacimiento": piloto.get(
                            "dateOfBirth"
                        ),
                        "nacionalidad": piloto.get("nationality")
                    }

                # -------------------------------------
                # DIMENSION ESCUDERIAS
                # -------------------------------------

                # Preferimos la informacion de la temporada
                # mas reciente para conservar los nombres
                # actuales de la dimension original.

                if (
                    escuderia_id not in registros_escuderias
                    or temporada >= registros_escuderias[
                        escuderia_id
                    ]["_temporada"]
                ):

                    registros_escuderias[escuderia_id] = {
                        "escuderia_id": escuderia_id,
                        "nombre": escuderia.get("name"),
                        "nacionalidad": escuderia.get("nationality"),
                        "_temporada": temporada
                    }

                # -------------------------------------
                # DIMENSION ESCUDERIAS POR TEMPORADA
                # -------------------------------------

                escuderia_temporada_id = (
                    f"{escuderia_id}_{temporada}"
                )

                clave_temporada = (
                    escuderia_id,
                    temporada
                )

                registros_escuderias_temporada[
                    clave_temporada
                ] = {
                    "escuderia_temporada_id": (
                        escuderia_temporada_id
                    ),
                    "escuderia_id": escuderia_id,
                    "temporada": temporada,
                    "nombre": escuderia.get("name"),
                    "nacionalidad": escuderia.get("nationality")
                }

                # -------------------------------------
                # TABLA DE HECHOS
                # -------------------------------------

                vuelta_rapida = resultado.get("FastestLap") or {}

                tiempo_vuelta = vuelta_rapida.get("Time") or {}

                tiempo_carrera = resultado.get("Time") or {}

                registros_resultados.append({

                    "carrera_id": carrera_id,
                    "piloto_id": piloto_id,
                    "escuderia_id": escuderia_id,
                    "escuderia_temporada_id": (
                        escuderia_temporada_id
                    ),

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

    # =================================================
    # 4. CREAR DATAFRAMES
    # =================================================

    fact_resultados = pd.DataFrame(registros_resultados)

    dim_pilotos = pd.DataFrame(
        registros_pilotos.values()
    )

    dim_escuderias = pd.DataFrame(
        registros_escuderias.values()
    ).drop(columns=["_temporada"])

    dim_escuderias_temporada = pd.DataFrame(
        registros_escuderias_temporada.values()
    )

    dim_carreras = pd.DataFrame(
        registros_carreras.values()
    )

    tablas = {
        "fact_resultados": fact_resultados,
        "dim_pilotos": dim_pilotos,
        "dim_escuderias": dim_escuderias,
        "dim_escuderias_temporada": dim_escuderias_temporada,
        "dim_carreras": dim_carreras
    }

    # =================================================
    # 5. LIMPIEZA Y TIPOS DE DATOS
    # =================================================

    columnas_numericas = [
        "numero_coche",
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

    columnas_enteras = [
        "numero_coche",
        "posicion",
        "vueltas",
        "parrilla_salida",
        "rango_vuelta_rapida",
        "numero_vuelta_rapida"
    ]

    for columna in columnas_enteras:

        fact_resultados[columna] = (
            fact_resultados[columna].astype("Int64")
        )

    dim_pilotos["numero_permanente"] = pd.to_numeric(
        dim_pilotos["numero_permanente"],
        errors="coerce"
    ).astype("Int64")

    # ---------------------------------------------
    # FECHAS
    # ---------------------------------------------

    dim_carreras["fecha"] = pd.to_datetime(
        dim_carreras["fecha"],
        errors="coerce"
    )

    dim_pilotos["fecha_nacimiento"] = pd.to_datetime(
        dim_pilotos["fecha_nacimiento"],
        errors="coerce"
    )

    mapa_fechas = dim_carreras.set_index(
        "carrera_id"
    )["fecha"]

    fact_resultados["fecha_carrera"] = pd.to_datetime(
        fact_resultados["carrera_id"].map(mapa_fechas),
        errors="coerce"
    )

    # =================================================
    # 6. ORDENAR TABLAS
    # =================================================

    fact_resultados = fact_resultados.sort_values(
        ["carrera_id", "posicion"],
        na_position="last"
    ).reset_index(drop=True)

    dim_carreras = dim_carreras.sort_values(
        ["temporada", "ronda"]
    ).reset_index(drop=True)

    dim_escuderias_temporada = (
        dim_escuderias_temporada.sort_values(
            ["temporada", "nombre"]
        ).reset_index(drop=True)
    )

    # =================================================
    # 7. GUARDAR CSV
    # =================================================

    print("\nGuardando archivos CSV...")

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


# =====================================================
# 8. VALIDACION DE DATOS
# =====================================================

def validar_datos(tablas):

    print("\n" + "=" * 55)
    print("VALIDACION DE DATOS")
    print("=" * 55)

    for nombre, dataframe in tablas.items():

        print(f"\nTabla: {nombre}")
        print(f"Filas: {len(dataframe)}")
        print(f"Columnas: {len(dataframe.columns)}")

        print(
            "Valores nulos:",
            dataframe.isnull().sum().sum()
        )

        print(
            "Duplicados completos:",
            dataframe.duplicated().sum()
        )

    # ---------------------------------------------
    # VALIDAR CLAVES PRIMARIAS
    # ---------------------------------------------

    print("\nVALIDACION DE CLAVES")

    claves = {
        "fact_resultados": ["carrera_id", "piloto_id"],
        "dim_pilotos": ["piloto_id"],
        "dim_escuderias": ["escuderia_id"],
        "dim_escuderias_temporada": [
            "escuderia_id", "temporada"
        ],
        "dim_carreras": ["carrera_id"]
    }

    for nombre, columnas in claves.items():

        duplicados = tablas[nombre].duplicated(
            subset=columnas
        ).sum()

        print(
            f"{nombre}: {duplicados} claves duplicadas"
        )

        if duplicados > 0:
            raise ValueError(
                f"Se encontraron claves duplicadas en {nombre}."
            )

    # ---------------------------------------------
    # VALIDAR REFERENCIAS
    # ---------------------------------------------

    print("\nVALIDACION DE RELACIONES")

    ids_pilotos = set(tablas["dim_pilotos"]["piloto_id"])

    ids_escuderias = set(
        tablas["dim_escuderias"]["escuderia_id"]
    )

    ids_escuderias_temporada = set(
        tablas["dim_escuderias_temporada"][
            "escuderia_temporada_id"
        ]
    )

    ids_carreras = set(
        tablas["dim_carreras"]["carrera_id"]
    )

    fact = tablas["fact_resultados"]

    referencias = {
        "piloto_id": ids_pilotos,
        "escuderia_id": ids_escuderias,
        "escuderia_temporada_id": ids_escuderias_temporada,
        "carrera_id": ids_carreras
    }

    for columna, ids_validos in referencias.items():

        faltantes = (
            ~fact[columna].isin(ids_validos)
        ).sum()

        print(
            f"{columna}: {faltantes} referencias sin correspondencia"
        )

        if faltantes > 0:
            raise ValueError(
                f"Hay referencias invalidas en {columna}."
            )

    # ---------------------------------------------
    # RESUMEN POR TEMPORADA
    # ---------------------------------------------

    print("\nRESULTADOS POR TEMPORADA")

    resumen = (
        fact.merge(
            tablas["dim_carreras"][[
                "carrera_id", "temporada"
            ]],
            on="carrera_id",
            how="left"
        )
        .groupby("temporada")
        .size()
    )

    print(resumen.to_string())

    # ---------------------------------------------
    # VALIDAR NUMEROS PERMANENTES
    # ---------------------------------------------

    nulos_numeros = (
        tablas["dim_pilotos"]["numero_permanente"].isna().sum()
    )

    print(
        "\nPilotos sin numero permanente:",
        nulos_numeros
    )

    if nulos_numeros > 0:
        print(
            "ADVERTENCIA: revisaremos estos registros "
            "antes de cargar PostgreSQL, porque la columna "
            "numero_permanente actualmente es NOT NULL."
        )

    print("\nVALIDACION FINALIZADA")


# =====================================================
# 9. EJECUCION PRINCIPAL
# =====================================================

if __name__ == "__main__":

    datos = cargar_datos()

    tablas = transformar_datos(datos)

    validar_datos(tablas)

    print("\nTRANSFORMACION HISTORICA FINALIZADA")
