
from pathlib import Path
from collections import Counter
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = [
    "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_1.csv",
    "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_2.csv",
    "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_3.csv",
]

NUMERIC_COLUMNS = [
    "DepDelay",
    "ArrDelay",
    "ArrDelayMinutes",
    "AirTime",
    "Distance",
    "DivAirportLandings",
]

TIME_COLUMNS = [
    "CRSDepTime",
    "DepTime",
    "ArrTime",
]

for filename in FILES:
    print("\n" + "=" * 85)
    print(f"FILE: {filename}")

    stats = {
        col: {
            "min": None,
            "max": None,
            "negative": 0,
            "null": 0,
        }
        for col in NUMERIC_COLUMNS
    }

    flag_values = {
        "Cancelled": Counter(),
        "Diverted": Counter(),
    }

    time_stats = {
        col: {
            "min": None,
            "max": None,
            "null": 0,
            "invalid": 0,
            "2400": 0,
        }
        for col in TIME_COLUMNS
    }

    for chunk in pd.read_csv(
        DATA_DIR / filename,
        usecols=NUMERIC_COLUMNS + TIME_COLUMNS + ["Cancelled", "Diverted"],
        chunksize=100_000,
    ):
        # Pemeriksaan kolom numerik
        for col in NUMERIC_COLUMNS:
            values = pd.to_numeric(chunk[col], errors="coerce")
            valid = values.dropna()

            stats[col]["null"] += int(values.isna().sum())
            stats[col]["negative"] += int((valid < 0).sum())

            if not valid.empty:
                current_min = valid.min()
                current_max = valid.max()

                if stats[col]["min"] is None or current_min < stats[col]["min"]:
                    stats[col]["min"] = current_min

                if stats[col]["max"] is None or current_max > stats[col]["max"]:
                    stats[col]["max"] = current_max

        # Pemeriksaan status biner
        for col in ["Cancelled", "Diverted"]:
            values = pd.to_numeric(chunk[col], errors="coerce")
            flag_values[col].update(values.dropna().value_counts().to_dict())

        # Pemeriksaan format waktu HHMM
        for col in TIME_COLUMNS:
            values = pd.to_numeric(chunk[col], errors="coerce")
            valid = values.dropna()

            time_stats[col]["null"] += int(values.isna().sum())

            if not valid.empty:
                current_min = valid.min()
                current_max = valid.max()

                if time_stats[col]["min"] is None or current_min < time_stats[col]["min"]:
                    time_stats[col]["min"] = current_min

                if time_stats[col]["max"] is None or current_max > time_stats[col]["max"]:
                    time_stats[col]["max"] = current_max

                integer_values = valid[valid % 1 == 0]
                hour = (integer_values // 100)
                minute = (integer_values % 100)

                is_2400 = integer_values == 2400
                is_valid = (
                    (integer_values >= 0)
                    & (integer_values <= 2359)
                    & (hour <= 23)
                    & (minute < 60)
                ) | is_2400

                time_stats[col]["2400"] += int(is_2400.sum())
                time_stats[col]["invalid"] += int(
                    (~is_valid).sum() + (valid % 1 != 0).sum()
                )

    print("\n--- Rentang nilai numerik ---")
    for col, result in stats.items():
        print(
            f"{col}: min={result['min']}, max={result['max']}, "
            f"negatif={result['negative']:,}, NULL={result['null']:,}"
        )

    print("\n--- Distribusi status ---")
    for col, values in flag_values.items():
        print(f"\n{col}:")
        for value, count in sorted(values.items()):
            print(f"  {value}: {count:,}")

    print("\n--- Pemeriksaan waktu HHMM ---")
    for col, result in time_stats.items():
        print(
            f"{col}: min={result['min']}, max={result['max']}, "
            f"2400={result['2400']:,}, "
            f"nilai tidak valid={result['invalid']:,}, "
            f"NULL={result['null']:,}"
        )
