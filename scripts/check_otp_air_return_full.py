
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
    "Div2Airport",
]

for filename in FILES:
    print("\n" + "=" * 80)
    print(f"FILE: {filename}")

    distributions = {
        "Div1 terisi": {},
        "Div2 terisi": {},
    }
    oo4066 = []

    for chunk in pd.read_csv(
        DATA_DIR / filename,
        usecols=COLUMNS,
        dtype="string",
        chunksize=100_000
    ):
        cancelled = pd.to_numeric(chunk["Cancelled"], errors="coerce")
        diverted = pd.to_numeric(chunk["Diverted"], errors="coerce")
        landings = pd.to_numeric(
            chunk["DivAirportLandings"], errors="coerce"
        )

        div1_filled = (
            chunk["Div1Airport"].notna()
            & chunk["Div1Airport"].str.strip().ne("").fillna(False)
        )
        div2_filled = (
            chunk["Div2Airport"].notna()
            & chunk["Div2Airport"].str.strip().ne("").fillna(False)
        )

        conditions = {
            "Div1 terisi": (diverted == 0) & div1_filled,
            "Div2 terisi": (diverted == 0) & div2_filled,
        }

        for label, condition in conditions.items():
            values = landings[condition].value_counts(dropna=False)
            for value, count in values.items():
                key = "KOSONG" if pd.isna(value) else str(value)
                distributions[label][key] = (
                    distributions[label].get(key, 0) + int(count)
                )

        target = (
            (chunk["FlightDate"] == "2025-01-01")
            & (chunk["Reporting_Airline"] == "OO")
            & (chunk["Flight_Number_Reporting_Airline"] == "4066")
        )

        if target.any():
            oo4066.extend(chunk.loc[target, COLUMNS].to_dict("records"))

    for label, distribution in distributions.items():
        print(f"\nDistribusi DivAirportLandings — {label}:")
        for value, count in sorted(distribution.items()):
            print(f"  {value}: {count:,} baris")

    if oo4066:
        print("\nPemeriksaan khusus penerbangan OO 4066:")
        print(pd.DataFrame(oo4066).to_string(index=False))
