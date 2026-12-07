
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
    "ArrTime",
    "ArrDelay",
    "ArrDelayMinutes",
    "Cancelled",
    "Diverted",
    "DivAirportLandings",
    "AirTime",
    "Distance",
]

for filename in FILES:
    print("\n" + "=" * 80)
    print(f"FILE: {filename}")

    sample = pd.read_csv(
        DATA_DIR / filename,
        usecols=COLUMNS,
        nrows=1000
    )

    print("\nTipe data:")
    print(sample.dtypes.to_string())

    print("\nContoh nilai:")
    for column in COLUMNS:
        print(f"\n{column}:")
        print(sample[column].dropna().head(5).tolist())
