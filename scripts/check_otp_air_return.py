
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
    "Cancelled",
    "Diverted",
    "DivAirportLandings",
    "Div1Airport",
    "Div1WheelsOn",
    "Div1WheelsOff",
    "Div1TailNum",
]

for filename in FILES:
    print("\n" + "=" * 80)
    print(f"FILE: {filename}")

    samples = []

    for chunk in pd.read_csv(
        DATA_DIR / filename,
        usecols=COLUMNS,
        dtype="string",
        chunksize=100_000
    ):
        cancelled = pd.to_numeric(chunk["Cancelled"], errors="coerce")
        diverted = pd.to_numeric(chunk["Diverted"], errors="coerce")

        div1_filled = (
            chunk["Div1Airport"].notna()
            & chunk["Div1Airport"].str.strip().ne("").fillna(False)
        )

        condition = (diverted == 0) & div1_filled

        if condition.any() and len(samples) < 15:
            samples.extend(
                chunk.loc[condition, COLUMNS]
                .head(15 - len(samples))
                .to_dict("records")
            )

    result = pd.DataFrame(samples)

    if not result.empty:
        print(result.to_string(index=False))

        print("\nDistribusi DivAirportLandings:")
        print(result["DivAirportLandings"].value_counts(dropna=False))
    else:
        print("Tidak ditemukan data.")
