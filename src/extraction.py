
from pathlib import Path
import json
import time
import requests

# =====================================
# CONFIGURACION DEL PROYECTO
# =====================================

BASE_URL = "https://api.jolpi.ca/ergast/f1"

# Comenzamos con una sola temporada
TEMPORADAS = [2025]

# Directorio donde guardaremos los datos originales
ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"

RAW_DIR.mkdir(parents=True, exist_ok=True)

# Jolpica requiere identificar nuestra aplicacion
HEADERS = {
    "User-Agent": "F1DataAnalytics/1.0"
}

session = requests.Session()
session.headers.update(HEADERS)


# =====================================
# FUNCION PARA CONSULTAR LA API
# =====================================

def consultar_api(url, params=None):

    respuesta = session.get(
        url,
        params=params,
        timeout=30
    )

    respuesta.raise_for_status()

    return respuesta.json()


# =====================================
# EXTRACCION DE UNA TEMPORADA
# =====================================

def extraer_temporada(temporada):

    print(f"\nExtrayendo temporada {temporada}...")

    # Primero obtenemos el calendario
    url_calendario = f"{BASE_URL}/{temporada}/races.json"

    datos_calendario = consultar_api(
        url_calendario,
        params={"limit": 100}
    )

    carreras = datos_calendario["MRData"]["RaceTable"]["Races"]

    resultados_temporada = []

    print(f"Carreras encontradas: {len(carreras)}")

    # Consultamos los resultados de cada carrera
    for carrera in carreras:

        numero_carrera = carrera["round"]

        url_resultados = (
            f"{BASE_URL}/{temporada}/"
            f"{numero_carrera}/results.json"
        )

        datos_resultados = consultar_api(
            url_resultados,
            params={"limit": 100}
        )

        carreras_resultados = (
            datos_resultados["MRData"]["RaceTable"]["Races"]
        )

        if carreras_resultados:
            resultados_temporada.append(
                carreras_resultados[0]
            )

        print(
            f"Carrera {numero_carrera}: "
            f"{carrera['raceName']} - OK"
        )

        # Pausa prudente entre consultas
        time.sleep(0.3)

    # =================================
    # GUARDAR LOS DATOS EN JSON
    # =================================

    archivo_salida = RAW_DIR / f"resultados_f1_{temporada}.json"

    datos_finales = {
        "season": temporada,
        "total_races": len(resultados_temporada),
        "races": resultados_temporada
    }

    with open(archivo_salida, "w", encoding="utf-8") as archivo:
        json.dump(
            datos_finales,
            archivo,
            ensure_ascii=False,
            indent=4
        )

    print("\nExtraccion completada.")
    print(f"Carreras guardadas: {len(resultados_temporada)}")
    print(f"Archivo generado: {archivo_salida}")


# =====================================
# EJECUCION PRINCIPAL
# =====================================

if __name__ == "__main__":

    for temporada in TEMPORADAS:
        extraer_temporada(temporada)

    print("\nProceso ETL - Fase Extract finalizado.")
