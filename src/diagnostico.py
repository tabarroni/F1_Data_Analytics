
import json
from pathlib import Path
import pandas as pd

# =====================================
# CONFIGURACION
# =====================================

ROOT_DIR = Path(__file__).resolve().parent.parent

archivo = ROOT_DIR / "data" / "raw" / "resultados_f1_2025.json"

# =====================================
# CARGAR DATOS
# =====================================

with open(archivo, "r", encoding="utf-8") as f:
    datos = json.load(f)

print("\nDATOS CARGADOS CORRECTAMENTE")
print("=" * 45)
print("Temporada:", datos["season"])
print("Carreras:", datos["total_races"])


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
# 2. ANALIZAR ESTADOS DE FINALIZACION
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
    df["estado"].value_counts(dropna=False)
)


# =====================================
# 3. ANALIZAR TIEMPOS FALTANTES
# =====================================

print("\n3. TIEMPOS FALTANTES POR ESTADO")
print("=" * 45)

resumen = df.groupby(
    "estado",
    dropna=False
).agg(
    total_registros=("tiempo", "size"),
    tiempos_disponibles=("tiempo", "count"),
    tiempos_faltantes=("tiempo", lambda x: x.isna().sum())
)

print(resumen)

# Comprobar los totales generales

print("\nRESUMEN GENERAL")
print("-" * 45)

print("Total de registros:", len(df))
print("Tiempos disponibles:", df["tiempo"].count())
print("Tiempos faltantes:", df["tiempo"].isna().sum())


# =====================================
# 4. ANALIZAR VELOCIDAD PROMEDIO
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

            average_speed = fastest_lap.get(
                "AverageSpeed", {}
            )

            if average_speed.get("speed") is not None:
                total_average_speed += 1

print("Registros con FastestLap:", total_fastest_lap)

print("Registros con AverageSpeed:", total_average_speed)

print(
    "Registros sin AverageSpeed:",
    total_fastest_lap - total_average_speed
)


# =====================================
# 5. RESUMEN DE CALIDAD DE DATOS
# =====================================

print("\n5. RESUMEN DE CALIDAD DE DATOS")
print("=" * 45)

print("Filas:", len(df))
print("Columnas:", len(df.columns))

print("\nValores nulos por columna:")

print(df.isnull().sum())

print("\nDuplicados:", df.duplicated().sum())


# =====================================
# FINALIZACION
# =====================================

print("\n" + "=" * 45)
print("DIAGNOSTICO FINALIZADO")
print("=" * 45)
