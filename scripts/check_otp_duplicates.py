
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

KEY_COLUMNS = [
    "FlightDate",
    "Reporting_Airline",
    "Flight_Number_Reporting_Airline",
    "Origin",
    "Dest",
    "CRSDepTime",
]

for filename in FILES:
    print("\n" + "=" * 85)
    print(f"FILE: {filename}")

    df = pd.read_csv(
        DATA_DIR / filename,
        usecols=KEY_COLUMNS,
        dtype={
            "FlightDate": "string",
            "Reporting_Airline": "string",
            "Origin": "string",
            "Dest": "string",
        },
    )

    total_rows = len(df)

    duplicate_mask = df.duplicated(
        subset=KEY_COLUMNS,
        keep=False,
    )

    duplicates = df[duplicate_mask].sort_values(KEY_COLUMNS)

    print(f"Total baris              : {total_rows:,}")
    print(f"Baris terindikasi duplikat: {len(duplicates):,}")
    print(
        "Jumlah kelompok duplikat : "
        f"{duplicates.groupby(KEY_COLUMNS, dropna=False).ngroups:,}"
    )

    if not duplicates.empty:
        print("\nContoh maksimal 20 baris:")
        print(duplicates.head(20).to_string(index=False))
    else:
        print("\nTidak ditemukan duplikasi berdasarkan kandidat key.")
