
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = [
    "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_1.csv",
    "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_2.csv",
    "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_3.csv",
]

COLUMNS = [
    "Cancelled", "Diverted",
    "CancellationCode", "Div1Airport", "Div2Airport"
]

for filename in FILES:
    path = DATA_DIR / filename

    print("\n" + "=" * 70)
    print(f"FILE: {filename}")

    counts = {
        "Diverted=0 tetapi Div1Airport terisi": 0,
        "Diverted=0 tetapi Div2Airport terisi": 0,
        "Cancelled=1 dan Diverted=1": 0,
        "Diverted=1 tetapi Div1Airport kosong": 0,
        "Cancelled=1 tetapi CancellationCode kosong": 0,
    }

    for chunk in pd.read_csv(
        path,
        usecols=COLUMNS,
        dtype="string",
        chunksize=100_000
    ):
        cancelled = pd.to_numeric(
            chunk["Cancelled"], errors="coerce"
        )
        diverted = pd.to_numeric(
            chunk["Diverted"], errors="coerce"
        )

        div1_filled = (
            chunk["Div1Airport"].notna()
            & chunk["Div1Airport"].str.strip().ne("").fillna(False)
        )

        div2_filled = (
            chunk["Div2Airport"].notna()
            & chunk["Div2Airport"].str.strip().ne("").fillna(False)
        )

        code_empty = (
            chunk["CancellationCode"].isna()
            | chunk["CancellationCode"].str.strip().eq("").fillna(True)
        )

        conditions = {
            "Diverted=0 tetapi Div1Airport terisi":
                (diverted == 0) & div1_filled,

            "Diverted=0 tetapi Div2Airport terisi":
                (diverted == 0) & div2_filled,

            "Cancelled=1 dan Diverted=1":
                (cancelled == 1) & (diverted == 1),

            "Diverted=1 tetapi Div1Airport kosong":
                (diverted == 1) & ~div1_filled,

            "Cancelled=1 tetapi CancellationCode kosong":
                (cancelled == 1) & code_empty,
        }

        for label, condition in conditions.items():
            counts[label] += int(condition.fillna(False).sum())

    for label, count in counts.items():
        print(f"{label}: {count:,} baris")
