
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
    "DepTime",
    "DepDelay",
    "ArrTime",
    "ArrDelay",
    "ArrDelayMinutes",
    "Cancelled",
    "Diverted",
    "AirTime",
    "Distance",
]

for filename in FILES:
    print("\n" + "=" * 100)
    print(f"FILE: {filename}")

    top_dep = pd.DataFrame()
    top_arr = pd.DataFrame()

    for chunk in pd.read_csv(
        DATA_DIR / filename,
        usecols=COLUMNS,
        chunksize=100_000,
    ):
        chunk["DepDelay"] = pd.to_numeric(chunk["DepDelay"], errors="coerce")
        chunk["ArrDelay"] = pd.to_numeric(chunk["ArrDelay"], errors="coerce")

        top_dep = pd.concat([
            top_dep,
            chunk.nlargest(10, "DepDelay")
        ]).nlargest(10, "DepDelay")

        top_arr = pd.concat([
            top_arr,
            chunk.nlargest(10, "ArrDelay")
        ]).nlargest(10, "ArrDelay")

    print("\n--- 10 keterlambatan keberangkatan terbesar ---")
    print(top_dep.to_string(index=False))

    print("\n--- 10 keterlambatan kedatangan terbesar ---")
    print(top_arr.to_string(index=False))
