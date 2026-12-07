from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILE = DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_2.csv"

df = pd.read_csv(FILE)

# Fokus pada ABX Air Inc.
abx = df[df["UNIQUE_CARRIER"] == "ABX"].copy()

numeric_columns = [
    "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED",
    "SEATS",
    "PASSENGERS",
    "FREIGHT",
    "DISTANCE",
    "RAMP_TO_RAMP",
    "AIR_TIME",
]

for column in numeric_columns:
    abx[column] = pd.to_numeric(abx[column], errors="coerce")

# Hitung nilai per keberangkatan
valid = abx[abx["DEPARTURES_PERFORMED"] > 0].copy()

valid["AIR_PER_DEPARTURE"] = (
    valid["AIR_TIME"] / valid["DEPARTURES_PERFORMED"]
)

valid["RAMP_PER_DEPARTURE"] = (
    valid["RAMP_TO_RAMP"] / valid["DEPARTURES_PERFORMED"]
)

valid["RAMP_AIR_RATIO"] = (
    valid["RAMP_TO_RAMP"] / valid["AIR_TIME"].replace(0, pd.NA)
)

print("=" * 100)
print("PEMERIKSAAN SELURUH DATA ABX FEBRUARI 2025")
print("=" * 100)

print(f"Total baris ABX                  : {len(abx):,}")
print(f"Baris dengan keberangkatan > 0   : {len(valid):,}")
print(
    "Baris AIR_TIME per keberangkatan > 1.000 menit:",
    (valid["AIR_PER_DEPARTURE"] > 1000).sum()
)

print("\nRINGKASAN BERDASARKAN AIRCRAFT TYPE DAN CLASS:")
print(
    valid.groupby(
        ["AIRCRAFT_TYPE", "CLASS"],
        dropna=False
    )
    .agg(
        jumlah_baris=("AIR_TIME", "size"),
        total_departures=("DEPARTURES_PERFORMED", "sum"),
        rata_air_time=("AIR_PER_DEPARTURE", "mean"),
        maksimum_air_time=("AIR_PER_DEPARTURE", "max"),
    )
    .sort_values("maksimum_air_time", ascending=False)
    .to_string()
)

print("\nSELURUH BARIS DENGAN AIR_TIME PER KEBERANGKATAN > 1.000:")
anomalies = valid[valid["AIR_PER_DEPARTURE"] > 1000]

columns = [
    "ORIGIN",
    "DEST",
    "CLASS",
    "AIRCRAFT_TYPE",
    "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED",
    "DISTANCE",
    "AIR_TIME",
    "AIR_PER_DEPARTURE",
    "RAMP_TO_RAMP",
    "RAMP_PER_DEPARTURE",
    "RAMP_AIR_RATIO",
]

print(
    anomalies[columns]
    .sort_values("AIR_PER_DEPARTURE", ascending=False)
    .to_string(index=False)
)