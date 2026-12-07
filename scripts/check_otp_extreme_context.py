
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
    "FlightDate",
    "Reporting_Airline",
    "Flight_Number_Reporting_Airline",
    "Origin",
    "Dest",
    "CRSDepTime",
    "DepTime",
    "DepDelay",
    "CRSArrTime",
    "ArrTime",
    "ArrDelay",
    "Cancelled",
    "CancellationCode",
    "Diverted",
    "WheelsOff",
    "WheelsOn",
    "Tail_Number",
    "AirTime",
    "Distance",
]

for filename in FILES:
    print("\n" + "=" * 100)
    print(f"FILE: {filename}")

    top = pd.DataFrame()

    for chunk in pd.read_csv(
        DATA_DIR / filename,
        usecols=COLUMNS,
        chunksize=100_000,
    ):
        chunk["ArrDelay"] = pd.to_numeric(
            chunk["ArrDelay"], errors="coerce"
        )

        candidates = chunk.nlargest(5, "ArrDelay")

        top = (
            pd.concat([top, candidates])
            .nlargest(5, "ArrDelay")
        )

    print("\n--- 5 penerbangan dengan ArrDelay terbesar ---")
    print(top.to_string(index=False))
