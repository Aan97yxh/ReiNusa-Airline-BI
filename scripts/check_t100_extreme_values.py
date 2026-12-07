
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = sorted(DATA_DIR.glob("T_T100D_SEGMENT_US_CARRIER_ONLY_*.csv"))

TARGET_COLUMNS = ["RAMP_TO_RAMP", "AIR_TIME"]

IDENTITY_COLUMNS = [
    "UNIQUE_CARRIER",
    "UNIQUE_CARRIER_NAME",
    "ORIGIN",
    "DEST",
    "AIRCRAFT_TYPE",
    "YEAR",
    "MONTH",
    "CLASS",
]

print("=" * 100)
print("PEMERIKSAAN NILAI EKSTREM DATASET T-100")
print("=" * 100)

for file_path in FILES:
    df = pd.read_csv(file_path)

    print("\n" + "=" * 100)
    print(f"FILE: {file_path.name}")

    for target in TARGET_COLUMNS:
        print(f"\n5 NILAI TERBESAR: {target}")
        print("-" * 100)

        columns = IDENTITY_COLUMNS + [
            "DEPARTURES_SCHEDULED",
            "DEPARTURES_PERFORMED",
            "SEATS",
            "PASSENGERS",
            "FREIGHT",
            "DISTANCE",
            "RAMP_TO_RAMP",
            "AIR_TIME",
        ]

        result = (
            df.nlargest(5, target)[columns]
            .reset_index(drop=True)
        )

        print(result.to_string(index=False))
