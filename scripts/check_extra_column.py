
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

COLUMN = "Unnamed: 109"

for filename in FILES:
    path = DATA_DIR / filename

    print(f"\n{'=' * 55}")
    print(f"FILE: {filename}")

    total_rows = 0
    non_empty = 0
    samples = set()

    for chunk in pd.read_csv(
        path,
        usecols=[COLUMN],
        dtype="string",
        chunksize=100_000
    ):
        total_rows += len(chunk)

        values = chunk[COLUMN].dropna().str.strip()
        values = values[values != ""]

        non_empty += len(values)

        for value in values.unique()[:10]:
            if len(samples) < 10:
                samples.add(value)

    print(f"Jumlah baris diperiksa: {total_rows:,}")
    print(f"Jumlah nilai terisi: {non_empty:,}")
    print(f"Contoh nilai: {samples if samples else 'Tidak ada'}")

    if non_empty == 0:
        print("KESIMPULAN: Kolom kosong.")
    else:
        print("KESIMPULAN: Kolom memiliki data, perlu diperiksa.")
