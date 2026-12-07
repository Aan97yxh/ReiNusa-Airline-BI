
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = sorted(DATA_DIR.glob("T_T100D_SEGMENT_US_CARRIER_ONLY_*.csv"))

NUMERIC_COLUMNS = [
    "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED",
    "SEATS",
    "PASSENGERS",
    "FREIGHT",
    "DISTANCE",
    "RAMP_TO_RAMP",
    "AIR_TIME",
]

print("=" * 100)
print("PEMERIKSAAN RENTANG NILAI DATASET T-100")
print("=" * 100)

for file_path in FILES:
    print("\n" + "=" * 100)
    print(f"FILE: {file_path.name}")

    stats = {
        col: {
            "min": float("inf"),
            "max": float("-inf"),
            "negative": 0,
            "zero": 0,
            "count": 0,
        }
        for col in NUMERIC_COLUMNS
    }

    for chunk in pd.read_csv(file_path, chunksize=100_000):
        for col in NUMERIC_COLUMNS:
            values = pd.to_numeric(chunk[col], errors="coerce").dropna()

            if values.empty:
                continue

            stats[col]["min"] = min(
                stats[col]["min"], values.min()
            )
            stats[col]["max"] = max(
                stats[col]["max"], values.max()
            )
            stats[col]["negative"] += int((values < 0).sum())
            stats[col]["zero"] += int((values == 0).sum())
            stats[col]["count"] += len(values)

    print(
        f"{'Kolom':27} {'Minimum':>12} {'Maksimum':>12} "
        f"{'Negatif':>12} {'Nol':>12}"
    )
    print("-" * 85)

    for col, result in stats.items():
        print(
            f"{col:27} "
            f"{result['min']:>12,.0f} "
            f"{result['max']:>12,.0f} "
            f"{result['negative']:>12,} "
            f"{result['zero']:>12,}"
        )
