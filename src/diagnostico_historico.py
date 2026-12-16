
import json
from pathlib import Path

CARPETA = Path("data/raw")

print("=" * 55)
print("DIAGNÓSTICO DE TEMPORADAS HISTÓRICAS")
print("=" * 55)

for temporada in range(2015, 2026):
    archivo = CARPETA / f"resultados_f1_{temporada}.json"

    if not archivo.exists():
        print(f"{temporada}: ARCHIVO NO ENCONTRADO")
        continue

    try:
        with open(archivo, "r", encoding="utf-8") as f:
            datos = json.load(f)

        carreras = datos["races"]
        total_carreras = len(carreras)
        total_resultados = sum(
            len(carrera.get("Results", []))
            for carrera in carreras
        )

        print(
            f"{temporada}: "
            f"{total_carreras} carreras | "
            f"{total_resultados} resultados"
        )

    except (json.JSONDecodeError, KeyError, TypeError) as error:
        print(f"{temporada}: ERROR - {error}")

print("=" * 55)
