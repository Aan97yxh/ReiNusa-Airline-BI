
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = sorted(DATA_DIR.glob("T_T100D_SEGMENT_US_CARRIER_ONLY_*.csv"))

for file_path in FILES:
    df = pd.read_csv(file_path)

    df["DEPARTURES_PERFORMED"] = pd.to_numeric(
        df["DEPARTURES_PERFORMED"], errors="coerce"
    )
    df["AIR_TIME"] = pd.to_numeric(
        df["AIR_TIME"], errors="coerce"
    )

    valid = df[df["DEPARTURES_PERFORMED"] > 0].copy()

    valid["AIR_PER_DEPARTURE"] = (
        valid["AIR_TIME"] / valid["DEPARTURES_PERFORMED"]
    )

    anomalies = valid[valid["AIR_PER_DEPARTURE"] > 1000]

    print("\n" + "=" * 90)
    print(f"FILE: {file_path.name}")
    print("=" * 90)

    print(f"Jumlah baris diperiksa       : {len(valid):,}")
    print(f"Baris AIR_TIME > 1.000 menit : {len(anomalies):,}")

    if not anomalies.empty:
        summary = (
            anomalies.groupby(
                ["UNIQUE_CARRIER", "UNIQUE_CARRIER_NAME", "CLASS"],
                dropna=False
            )
            .size()
            .reset_index(name="Jumlah Anomali")
            .sort_values("Jumlah Anomali", ascending=False)
        )

        print("\nRINGKASAN BERDASARKAN MASKAPAI DAN CLASS:")
        print(summary.to_string(index=False))

        print("\nCONTOH BARIS ANOMALI:")
        columns = [
            "UNIQUE_CARRIER",
            "ORIGIN",
            "DEST",
            "CLASS",
            "DEPARTURES_PERFORMED",
            "AIR_TIME",
            "AIR_PER_DEPARTURE",
        ]

        print(
            anomalies.nlargest(10, "AIR_PER_DEPARTURE")[columns]
            .to_string(index=False)
        )
