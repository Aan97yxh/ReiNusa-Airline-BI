
from pathlib import Path
import pandas as pd

# Gunakan path yang sama dengan script sebelumnya
DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\BI_Airline\data"
)

FILES = [
    DATA_DIR / f"T_T100D_SEGMENT_US_CARRIER_ONLY_{m}.csv"
    for m in [1, 2, 3]
]

KEYS = [
    "YEAR", "MONTH", "UNIQUE_CARRIER",
    "ORIGIN", "DEST", "AIRCRAFT_TYPE", "CLASS"
]

frames = []

for file_path in FILES:
    if not file_path.exists():
        raise FileNotFoundError(file_path)

    frames.append(pd.read_csv(file_path))

data = pd.concat(frames, ignore_index=True)

duplicates = data[
    data.duplicated(KEYS, keep=False)
].copy()

numeric_cols = [
    "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED",
]

for col in numeric_cols:
    duplicates[col] = pd.to_numeric(
        duplicates[col],
        errors="raise"
    )

duplicates["ZERO_SCHEDULED_PERFORMED"] = (
    (duplicates["DEPARTURES_SCHEDULED"] == 0)
    & (duplicates["DEPARTURES_PERFORMED"] > 0)
)

duplicates["SCHEDULED_POSITIVE"] = (
    duplicates["DEPARTURES_SCHEDULED"] > 0
)

print("=" * 80)
print("POLA OPERASIONAL KELOMPOK GRAIN BERULANG T-100")
print("=" * 80)

print(f"Total baris: {len(duplicates)}")

print(
    "Baris scheduled=0, performed>0:",
    duplicates["ZERO_SCHEDULED_PERFORMED"].sum()
)

print(
    "Baris scheduled>0:",
    duplicates["SCHEDULED_POSITIVE"].sum()
)

groups = duplicates.groupby(KEYS, dropna=False)

results = []

for key, group in groups:
    results.append({
        "JUMLAH_BARIS": len(group),
        "ADA_ZERO_SCHEDULED": (
            group["ZERO_SCHEDULED_PERFORMED"].any()
        ),
        "ADA_SCHEDULED_POSITIVE": (
            group["SCHEDULED_POSITIVE"].any()
        ),
        "SEMUA_ZERO_SCHEDULED": (
            group["DEPARTURES_SCHEDULED"] == 0
        ).all(),
    })

summary = pd.DataFrame(results)

print("\nRINGKASAN POLA PER KELOMPOK:")

print(
    summary.groupby(
        [
            "ADA_ZERO_SCHEDULED",
            "ADA_SCHEDULED_POSITIVE",
            "SEMUA_ZERO_SCHEDULED",
        ],
        dropna=False
    )
    .size()
    .reset_index(name="JUMLAH_KELOMPOK")
    .to_string(index=False)
)

print("\nPemeriksaan selesai.")
