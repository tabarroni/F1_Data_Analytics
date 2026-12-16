
from pathlib import Path
import json
import time
import requests

# =====================================
# CONFIGURACION
# =====================================

BASE_URL = "https://api.jolpi.ca/ergast/f1"

# Temporadas históricas pendientes
TEMPORADAS = list(range(2015, 2024))

LIMIT = 100
MAX_REINTENTOS = 5

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"

RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "F1DataAnalytics/1.0"
}

session = requests.Session()
session.headers.update(HEADERS)


# =====================================
# CONSULTAR API CON REINTENTOS
# =====================================

def consultar_api(url, params=None):

    for intento in range(MAX_REINTENTOS + 1):

        try:
            respuesta = session.get(
                url,
                params=params,
                timeout=30
            )

            if respuesta.status_code == 429:

                if intento == MAX_REINTENTOS:
                    respuesta.raise_for_status()

                retry_after = respuesta.headers.get("Retry-After")

                try:
                    espera = float(retry_after)
                except (TypeError, ValueError):
                    espera = min(15 * (2 ** intento), 120)

                print(f"API ocupada. Esperando {espera} segundos...")
                time.sleep(espera)
                continue

            if respuesta.status_code >= 500:

                if intento == MAX_REINTENTOS:
                    respuesta.raise_for_status()

                espera = min(5 * (2 ** intento), 60)

                print(f"Error del servidor. Esperando {espera} segundos...")
                time.sleep(espera)
                continue

            respuesta.raise_for_status()

            return respuesta.json()

        except requests.exceptions.RequestException:

            if intento == MAX_REINTENTOS:
                raise

            espera = min(5 * (2 ** intento), 60)

            print(f"Error de conexión. Esperando {espera} segundos...")
            time.sleep(espera)

    raise RuntimeError("No fue posible consultar la API.")


# =====================================
# VALIDAR JSON EXISTENTE
# =====================================

def archivo_valido(ruta, temporada):

    if not ruta.exists():
        return False

    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

        carreras = datos["races"]

        total_resultados = sum(
            len(carrera.get("Results", []))
            for carrera in carreras
        )

        return (
            datos["season"] == temporada
            and datos["total_races"] == len(carreras)
            and datos["total_results"] == total_resultados
            and len(carreras) > 0
        )

    except (json.JSONDecodeError, KeyError, TypeError):
        return False


# =====================================
# EXTRAER TEMPORADA
# =====================================

def extraer_temporada(temporada):

    archivo_salida = RAW_DIR / f"resultados_f1_{temporada}.json"
    archivo_temporal = RAW_DIR / f"resultados_f1_{temporada}.tmp"

    # No repetir temporadas válidas
    if archivo_valido(archivo_salida, temporada):

        print(f"\nTemporada {temporada}: archivo válido existente. Se omite.")
        return

    print(f"\nExtrayendo temporada {temporada}...")

    url = f"{BASE_URL}/{temporada}/results.json"

    carreras_por_ronda = {}
    offset = 0
    total = None
    pagina = 1

    while total is None or offset < total:

        params = {
            "limit": LIMIT,
            "offset": offset
        }

        datos = consultar_api(url, params)

        metadata = datos["MRData"]
        carreras = metadata["RaceTable"]["Races"]

        total = int(metadata["total"])
        limite_real = int(metadata["limit"])

        if not carreras:
            break

        for carrera in carreras:

            ronda = carrera["round"]

            if ronda not in carreras_por_ronda:

                nueva_carrera = dict(carrera)
                nueva_carrera["Results"] = list(
                    carrera.get("Results", [])
                )

                carreras_por_ronda[ronda] = nueva_carrera

            else:

                carreras_por_ronda[ronda]["Results"].extend(
                    carrera.get("Results", [])
                )

        print(
            f"Página {pagina} procesada | "
            f"Carreras acumuladas: {len(carreras_por_ronda)}"
        )

        offset += limite_real
        pagina += 1

        if offset < total:
            time.sleep(1.2)

    resultados_ordenados = sorted(
        carreras_por_ronda.values(),
        key=lambda carrera: int(carrera["round"])
    )

    if not resultados_ordenados:
        raise RuntimeError(
            f"No se encontraron carreras para {temporada}."
        )

    total_resultados = sum(
        len(carrera["Results"])
        for carrera in resultados_ordenados
    )

    datos_finales = {
        "season": temporada,
        "total_races": len(resultados_ordenados),
        "total_results": total_resultados,
        "races": resultados_ordenados
    }

    # Guardado temporal
    with open(archivo_temporal, "w", encoding="utf-8") as archivo:

        json.dump(
            datos_finales,
            archivo,
            ensure_ascii=False,
            indent=4
        )

    # Verificar el archivo temporal antes de reemplazar
    if not archivo_valido(archivo_temporal, temporada):
        archivo_temporal.unlink(missing_ok=True)
        raise RuntimeError(
            f"El JSON de {temporada} no superó la validación."
        )

    archivo_temporal.replace(archivo_salida)

    print("\nEXTRACCIÓN COMPLETADA")
    print(f"Temporada: {temporada}")
    print(f"Carreras: {len(resultados_ordenados)}")
    print(f"Resultados: {total_resultados}")
    print(f"Archivo: {archivo_salida}")


# =====================================
# EJECUCION PRINCIPAL
# =====================================

if __name__ == "__main__":

    temporadas_correctas = []
    temporadas_fallidas = []

    for temporada in TEMPORADAS:

        try:
            extraer_temporada(temporada)
            temporadas_correctas.append(temporada)

        except Exception as error:

            print(f"\nERROR en temporada {temporada}: {error}")
            temporadas_fallidas.append(temporada)

    print("\n" + "=" * 45)
    print("RESUMEN DE EXTRACCIÓN")
    print("=" * 45)

    print("Temporadas procesadas:", temporadas_correctas)
    print("Temporadas con errores:", temporadas_fallidas)

    if temporadas_fallidas:
        print("\nRevisa los errores antes de continuar.")
    else:
        print("\nTodas las temporadas fueron procesadas.")
