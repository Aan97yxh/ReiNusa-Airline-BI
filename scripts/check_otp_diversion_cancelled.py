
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
    "FlightDate", "Reporting_Airline",
    "Flight_Number_Reporting_Airline",
    "Origin", "Dest", "Cancelled", "Diverted",
    "Div1Airport", "Div2Airport"
]

for filename in FILES:
    print("\n" + "=" * 75)
    print(f"FILE: {filename}")

    counts = {
        "Div1 terisi, Cancelled=1": 0,
        "Div1 terisi, Cancelled=0": 0,
        "Div2 terisi, Cancelled=1": 0,
        "Div2 terisi, Cancelled=0": 0,
    }
    noncancelled_samples = []

    for chunk in pd.read_csv(
        DATA_DIR / filename,
        usecols=COLUMNS,
        dtype="string",
        chunksize=100_000
    ):
        cancelled = pd.to_numeric(chunk["Cancelled"], errors="coerce")
        diverted = pd.to_numeric(chunk["Diverted"], errors="coerce")

        div1 = (
            chunk["Div1Airport"].notna()
            & chunk["Div1Airport"].str.strip().ne("").fillna(False)
        )
        div2 = (
            chunk["Div2Airport"].notna()
            & chunk["Div2Airport"].str.strip().ne("").fillna(False)
        )

        cond1 = (diverted == 0) & div1
        cond2 = (diverted == 0) & div2

        counts["Div1 terisi, Cancelled=1"] += int((cond1 & (cancelled == 1)).sum())
        counts["Div1 terisi, Cancelled=0"] += int((cond1 & (cancelled == 0)).sum())
        counts["Div2 terisi, Cancelled=1"] += int((cond2 & (cancelled == 1)).sum())
        counts["Div2 terisi, Cancelled=0"] += int((cond2 & (cancelled == 0)).sum())

        unusual = cond1 & (cancelled == 0)
        if len(noncancelled_samples) < 5 and unusual.any():
            noncancelled_samples.extend(
                chunk.loc[unusual, COLUMNS]
                .head(5 - len(noncancelled_samples))
                .to_dict("records")
            )

    for label, count in counts.items():
        print(f"{label}: {count:,} baris")

    print("\nContoh Div1 terisi tetapi Cancelled=0:")
    if noncancelled_samples:
        print(pd.DataFrame(noncancelled_samples).to_string(index=False))
    else:
        print("Tidak ditemukan.")
