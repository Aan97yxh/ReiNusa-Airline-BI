
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILE = DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_2.csv"

df = pd.read_csv(FILE)

numeric_columns = [
    "DEPARTURES_PERFORMED",
    "AIR_TIME",
    "RAMP_TO_RAMP",
]

for column in numeric_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

valid = df[df["DEPARTURES_PERFORMED"] > 0].copy()

valid["AIR_PER_DEPARTURE"] = (
    valid["AIR_TIME"] / valid["DEPARTURES_PERFORMED"]
)

valid["RAMP_PER_DEPARTURE"] = (
    valid["RAMP_TO_RAMP"] / valid["DEPARTURES_PERFORMED"]
)

print("=" * 100)
print("PERBANDINGAN AIR_TIME MASKAPAI - FEBRUARI 2025")
print("=" * 100)

summary = (
    valid.groupby("UNIQUE_CARRIER")
    .agg(
        jumlah_baris=("AIR_TIME", "size"),
        total_departures=("DEPARTURES_PERFORMED", "sum"),
        rata_air_per_departure=("AIR_PER_DEPARTURE", "mean"),
        maksimum_air_per_departure=("AIR_PER_DEPARTURE", "max"),
        jumlah_anomali=("AIR_PER_DEPARTURE",
                        lambda x: (x > 1000).sum()),
    )
    .sort_values("maksimum_air_per_departure", ascending=False)
)

print(summary.to_string())

print("\nMASKAPAI DENGAN ANOMALI > 1.000 MENIT:")
print(
    summary[summary["jumlah_anomali"] > 0].to_string()
)
