
from pathlib import Path
import json
import time
import requests

# =====================================
# CONFIGURACION
# =====================================

BASE_URL = "https://api.jolpi.ca/ergast/f1"
TEMPORADAS = [2025,2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015]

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

            # Limite de solicitudes
            if respuesta.status_code == 429:

                if intento == MAX_REINTENTOS:
                    respuesta.raise_for_status()

                retry_after = respuesta.headers.get("Retry-After")

                try:
                    espera = float(retry_after)
                except (TypeError, ValueError):
                    espera = min(15 * (2 ** intento), 120)

                print(
                    f"API ocupada (429). "
                    f"Reintento {intento + 1}/{MAX_REINTENTOS} "
                    f"en {espera:.1f} segundos..."
                )

                time.sleep(espera)
                continue

            # Errores temporales del servidor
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

            print(f"Error de conexion. Esperando {espera} segundos...")
            time.sleep(espera)

    raise RuntimeError("No fue posible consultar la API.")


# =====================================
# EXTRAER TEMPORADA COMPLETA
# =====================================

def extraer_temporada(temporada):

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

        # Agrupar los resultados por carrera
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
            f"Pagina {pagina} procesada | "
            f"Carreras acumuladas: {len(carreras_por_ronda)}"
        )

        offset += limite_real
        pagina += 1

        # Evitar solicitudes demasiado seguidas
        if offset < total:
            time.sleep(1.2)

    # Ordenar las carreras por ronda
    resultados_ordenados = sorted(
        carreras_por_ronda.values(),
        key=lambda carrera: int(carrera["round"])
    )

    total_resultados = sum(
        len(carrera["Results"])
        for carrera in resultados_ordenados
    )

    # =================================
    # GUARDAR JSON
    # =================================

    datos_finales = {
        "season": temporada,
        "total_races": len(resultados_ordenados),
        "total_results": total_resultados,
        "races": resultados_ordenados
    }

    archivo_salida = RAW_DIR / f"resultados_f1_{temporada}.json"
    archivo_temporal = RAW_DIR / f"resultados_f1_{temporada}.tmp"

    with open(archivo_temporal, "w", encoding="utf-8") as archivo:

        json.dump(
            datos_finales,
            archivo,
            ensure_ascii=False,
            indent=4
        )

    # Reemplazar el archivo final al terminar correctamente
    archivo_temporal.replace(archivo_salida)

    print("\nEXTRACCION COMPLETADA")
    print(f"Temporada: {temporada}")
    print(f"Carreras: {len(resultados_ordenados)}")
    print(f"Resultados individuales: {total_resultados}")
    print(f"Archivo: {archivo_salida}")


# =====================================
# EJECUCION PRINCIPAL
# =====================================

if __name__ == "__main__":

    for temporada in TEMPORADAS:
        extraer_temporada(temporada)

    print("\nProceso de extraccion finalizado.")
