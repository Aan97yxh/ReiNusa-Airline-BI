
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
    "Cancelled", "Diverted", "CancellationCode",
    "ArrDelay", "DepDelay", "ArrDelayMinutes",
    "CarrierDelay", "WeatherDelay", "NASDelay",
    "SecurityDelay", "LateAircraftDelay",
    "Div1Airport", "Div2Airport",
]

def add_counts(target, group, fields):
    for key, part in group:
        if key not in target:
            target[key] = {
                "rows": 0,
                **{field: 0 for field in fields}
            }

        target[key]["rows"] += len(part)

        for field in fields:
            target[key][field] += part[field].isna().sum()


for filename in FILES:
    path = DATA_DIR / filename

    print("\n" + "=" * 75)
    print(f"FILE: {filename}")

    cancel_stats = {}
    divert_stats = {}
    delay_stats = {}

    for chunk in pd.read_csv(
        path,
        usecols=COLUMNS,
        dtype="string",
        chunksize=100_000
    ):
        # Ubah kolom status dan angka menjadi numerik
        numeric_columns = [
            "Cancelled", "Diverted", "ArrDelay",
            "DepDelay", "ArrDelayMinutes"
        ]

        for col in numeric_columns:
            chunk[col] = pd.to_numeric(
                chunk[col], errors="coerce"
            )

        # 1. Periksa nilai kosong berdasarkan status pembatalan
        cancel_fields = [
            "CancellationCode", "ArrDelay", "DepDelay"
        ]

        add_counts(
            cancel_stats,
            chunk.groupby("Cancelled", dropna=False),
            cancel_fields
        )

        # 2. Periksa nilai kosong berdasarkan status diversion
        divert_fields = [
            "Div1Airport", "Div2Airport",
            "ArrDelay", "DepDelay"
        ]

        add_counts(
            divert_stats,
            chunk.groupby("Diverted", dropna=False),
            divert_fields
        )

        # 3. Periksa lima penyebab delay berdasarkan
        #    kelompok ArrDelayMinutes
        delay_fields = [
            "CarrierDelay", "WeatherDelay", "NASDelay",
            "SecurityDelay", "LateAircraftDelay"
        ]

        delay_group = pd.cut(
            chunk["ArrDelayMinutes"],
            bins=[-float("inf"), 0, 14.999, float("inf")],
            labels=["0 atau kurang", "1-14 menit", "15 menit atau lebih"]
        )

        add_counts(
            delay_stats,
            chunk.groupby(delay_group, observed=False),
            delay_fields
        )

    def print_stats(title, stats):
        print(f"\n--- {title} ---")

        for key, values in stats.items():
            rows = values["rows"]
            print(f"\nKelompok: {key} | Total baris: {rows:,}")

            for field, missing in values.items():
                if field == "rows":
                    continue

                percentage = missing / rows * 100 if rows else 0

                print(
                    f"{field}: {missing:,} kosong "
                    f"({percentage:.2f}%)"
                )

    print_stats("BERDASARKAN CANCELLED", cancel_stats)
    print_stats("BERDASARKAN DIVERTED", divert_stats)
    print_stats("BERDASARKAN KELOMPOK ARRIVAL DELAY", delay_stats)
