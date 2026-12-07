
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = sorted(DATA_DIR.glob("T_T100D_SEGMENT_US_CARRIER_ONLY_*.csv"))

COLUMNS = [
    "UNIQUE_CARRIER",
    "UNIQUE_CARRIER_NAME",
    "ORIGIN",
    "DEST",
    "AIRCRAFT_TYPE",
    "YEAR",
    "MONTH",
    "CLASS",
    "DEPARTURES_PERFORMED",
    "RAMP_TO_RAMP",
    "AIR_TIME",
]

for file_path in FILES:
    df = pd.read_csv(file_path)

    print("\n" + "=" * 110)
    print(f"FILE: {file_path.name}")
    print("=" * 110)

    # Pastikan kolom numerik dapat dihitung
    for col in ["DEPARTURES_PERFORMED", "RAMP_TO_RAMP", "AIR_TIME"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Hitung hanya untuk baris dengan keberangkatan lebih dari nol
    valid = df[df["DEPARTURES_PERFORMED"] > 0].copy()

    valid["RAMP_PER_DEPARTURE"] = (
        valid["RAMP_TO_RAMP"] / valid["DEPARTURES_PERFORMED"]
    )

    valid["AIR_PER_DEPARTURE"] = (
        valid["AIR_TIME"] / valid["DEPARTURES_PERFORMED"]
    )

    # Periksa hubungan waktu ramp dan waktu airborne
    ramp_less_than_air = (
        valid["RAMP_TO_RAMP"] < valid["AIR_TIME"]
    ).sum()

    print(f"Baris dengan DEPARTURES_PERFORMED > 0 : {len(valid):,}")
    print(f"RAMP_TO_RAMP < AIR_TIME               : {ramp_less_than_air:,}")

    for metric in ["RAMP_PER_DEPARTURE", "AIR_PER_DEPARTURE"]:
        print(f"\n10 NILAI TERBESAR: {metric}")
        print("-" * 110)

        result = valid.nlargest(10, metric)[
            COLUMNS + [metric]
        ]

        print(result.to_string(index=False))
