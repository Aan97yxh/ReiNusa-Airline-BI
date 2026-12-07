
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

for filename in FILES:
    path = DATA_DIR / filename

    print("\n" + "=" * 70)
    print(f"FILE: {filename}")

    columns = pd.read_csv(path, nrows=0).columns.tolist()
    columns = [col for col in columns if col != "Unnamed: 109"]

    missing_counts = pd.Series(0, index=columns, dtype="int64")
    total_rows = 0

    for chunk in pd.read_csv(
        path,
        usecols=columns,
        dtype="string",
        chunksize=100_000
    ):
        total_rows += len(chunk)
        missing_counts += chunk.isna().sum()

    summary = pd.DataFrame({
        "Kolom": missing_counts.index,
        "Jumlah_Kosong": missing_counts.values,
    })

    summary["Persentase_Kosong"] = (
        summary["Jumlah_Kosong"] / total_rows * 100
    )

    fully_empty = summary[
        summary["Persentase_Kosong"] == 100
    ]

    partially_empty = summary[
        (summary["Persentase_Kosong"] > 0)
        & (summary["Persentase_Kosong"] < 100)
    ].sort_values(
        "Persentase_Kosong",
        ascending=False
    )

    print(f"Total baris: {total_rows:,}")
    print(f"Total kolom diperiksa: {len(columns)}")
    print(f"Kolom kosong 100%: {len(fully_empty)}")
    print(f"Kolom kosong sebagian: {len(partially_empty)}")
    print(
        f"Kolom tanpa nilai kosong: "
        f"{len(columns) - len(fully_empty) - len(partially_empty)}"
    )

    print("\n--- KOLOM KOSONG 100% ---")
    if fully_empty.empty:
        print("Tidak ada.")
    else:
        print(", ".join(fully_empty["Kolom"].tolist()))

    print("\n--- KOLOM KOSONG SEBAGIAN ---")
    if partially_empty.empty:
        print("Tidak ada.")
    else:
        print(
            partially_empty.to_string(
                index=False,
                formatters={
                    "Jumlah_Kosong": "{:,.0f}".format,
                    "Persentase_Kosong": "{:.2f}%".format,
                }
            )
        )
