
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

print("=" * 90)
print("PEMERIKSAAN NILAI DESIMAL DATASET T-100")
print("=" * 90)

for file_path in FILES:
    print("\n" + "=" * 90)
    print(f"FILE: {file_path.name}")

    fractional_counts = {col: 0 for col in NUMERIC_COLUMNS}
    examples = {col: [] for col in NUMERIC_COLUMNS}

    for chunk in pd.read_csv(file_path, chunksize=100_000):
        for col in NUMERIC_COLUMNS:
            values = pd.to_numeric(chunk[col], errors="coerce").dropna()

            fractional = values[
                (values - values.round()).abs() > 0.000001
            ]

            fractional_counts[col] += len(fractional)

            if len(examples[col]) < 5:
                remaining = 5 - len(examples[col])
                examples[col].extend(
                    fractional.head(remaining).tolist()
                )

    print(f"{'Kolom':30} {'Jumlah Desimal':>18}  Contoh")
    print("-" * 75)

    for col in NUMERIC_COLUMNS:
        print(
            f"{col:30} "
            f"{fractional_counts[col]:>18,}  "
            f"{examples[col]}"
        )
