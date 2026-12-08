
import json
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent

archivo = ROOT_DIR / "data" / "raw" / "resultados_f1_2025.json"

with open(archivo, "r", encoding="utf-8") as f:
    datos = json.load(f)

# =====================================
# 1. INSPECCIONAR VUELTAS RAPIDAS
# =====================================

print("\n1. ESTRUCTURA DE FASTEST LAP")
print("=" * 45)

for carrera in datos["races"]:

    for resultado in carrera["Results"]:

        fastest_lap = resultado.get("FastestLap")

        if fastest_lap:
            print("\nGran Premio:", carrera["raceName"])
            print("Piloto:", resultado["Driver"]["familyName"])
            print("FastestLap:", fastest_lap)
            break

    else:
        continue

    break


# =====================================
# 2. ANALIZAR TIEMPOS DE CARRERA
# =====================================

registros = []

for carrera in datos["races"]:

    for resultado in carrera["Results"]:

        registros.append({
            "piloto": resultado["Driver"]["familyName"],
            "estado": resultado.get("status"),
            "tiempo": resultado.get("Time", {}).get("time"),
            "vueltas": resultado.get("laps")
        })

df = pd.DataFrame(registros)

print("\n2. ESTADOS DE FINALIZACION")
print("=" * 45)

print(
    df["estado"].value_counts(dropna=False).head(20)
)

print("\n3. TIEMPOS FALTANTES POR ESTADO")
print("=" * 45)

print(
    df.groupby("estado", dropna=False)["tiempo"]
    .agg(
        total="count",
        faltantes=lambda x: x.isna().sum()
    )
    .sort_values("faltantes", ascending=False)
    .head(20)
)

# =====================================
# 4. VELOCIDAD PROMEDIO
# =====================================

print("\n4. DISPONIBILIDAD DE VELOCIDAD")
print("=" * 45)

total_fastest_lap = 0
total_average_speed = 0

for carrera in datos["races"]:

    for resultado in carrera["Results"]:

        fastest_lap = resultado.get("FastestLap", {})

        if fastest_lap:

            total_fastest_lap += 1

            if fastest_lap.get("AverageSpeed", {}).get("speed"):
                total_average_speed += 1

print("Registros con FastestLap:", total_fastest_lap)
print("Registros con AverageSpeed:", total_average_speed)

print("\nDIAGNOSTICO FINALIZADO")
