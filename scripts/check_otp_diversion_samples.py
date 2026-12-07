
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
    "Div1Airport",
    "Div2Airport",
    "DepDelay",
    "ArrDelay",
]

for filename in FILES:
    path = DATA_DIR / filename
    print("\n" + "=" * 80)
    print(f"FILE: {filename}")

    samples_div1 = []
    samples_div2 = []

    for chunk in pd.read_csv(
        path, usecols=COLUMNS, dtype="string", chunksize=100_000
    ):
        diverted = pd.to_numeric(chunk["Diverted"], errors="coerce")

        div1_filled = (
            chunk["Div1Airport"].notna()
            & chunk["Div1Airport"].str.strip().ne("").fillna(False)
        )
        div2_filled = (
            chunk["Div2Airport"].notna()
            & chunk["Div2Airport"].str.strip().ne("").fillna(False)
        )

        condition_div1 = (diverted == 0) & div1_filled
        condition_div2 = (diverted == 0) & div2_filled

        if len(samples_div1) < 10 and condition_div1.any():
            remaining = 10 - len(samples_div1)
            samples_div1.extend(
                chunk.loc[condition_div1, COLUMNS]
                .head(remaining)
                .to_dict("records")
            )

        if len(samples_div2) < 10 and condition_div2.any():
            remaining = 10 - len(samples_div2)
            samples_div2.extend(
                chunk.loc[condition_div2, COLUMNS]
                .head(remaining)
                .to_dict("records")
            )

    print("\n--- Diverted=0 tetapi Div1Airport terisi ---")
    print(pd.DataFrame(samples_div1).to_string(index=False))

    print("\n--- Diverted=0 tetapi Div2Airport terisi ---")
    print(pd.DataFrame(samples_div2).to_string(index=False))
