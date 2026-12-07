
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = [
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_1.csv",
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_2.csv",
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_3.csv",
]

results = []

for file_path in FILES:
    df = pd.read_csv(file_path)

    abx = df[df["UNIQUE_CARRIER"] == "ABX"].copy()

    numeric_columns = [
        "DEPARTURES_SCHEDULED",
        "DEPARTURES_PERFORMED",
        "AIR_TIME",
        "RAMP_TO_RAMP",
    ]

    for column in numeric_columns:
        abx[column] = pd.to_numeric(abx[column], errors="coerce")

    valid = abx[abx["DEPARTURES_PERFORMED"] > 0].copy()

    valid["AIR_PER_DEPARTURE"] = (
        valid["AIR_TIME"] / valid["DEPARTURES_PERFORMED"]
    )

    valid["RAMP_PER_DEPARTURE"] = (
        valid["RAMP_TO_RAMP"] / valid["DEPARTURES_PERFORMED"]
    )

    results.append({
        "Bulan": file_path.stem.split("_")[-1],
        "Jumlah Baris ABX": len(abx),
        "Baris Keberangkatan > 0": len(valid),
        "Total Keberangkatan": valid["DEPARTURES_PERFORMED"].sum(),
        "Rata-rata AIR per Keberangkatan": valid["AIR_PER_DEPARTURE"].mean(),
        "Maksimum AIR per Keberangkatan": valid["AIR_PER_DEPARTURE"].max(),
        "Rata-rata RAMP per Keberangkatan": valid["RAMP_PER_DEPARTURE"].mean(),
        "Anomali > 1.000 Menit": (
            valid["AIR_PER_DEPARTURE"] > 1000
        ).sum(),
    })

summary = pd.DataFrame(results)

print("=" * 110)
print("PERBANDINGAN DATA ABX JANUARI–MARET 2025")
print("=" * 110)

print(summary.to_string(index=False))
