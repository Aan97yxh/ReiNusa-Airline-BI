
from pathlib import Path
import pandas as pd

# ============================================
# 1. KONFIGURASI DATASET
# ============================================

# Gunakan lokasi dataset dari script awalmu.
# Ganti path di bawah dengan lokasi folder CSV asli.
DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\BI_Airline\data"
)

FILES = [
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_1.csv",
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_2.csv",
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_3.csv",
]

KEYS = ["ORIGIN", "DEST", "AIRCRAFT_TYPE", "CLASS"]

NUMERIC_COLUMNS = [
    "DEPARTURES_PERFORMED",
    "AIR_TIME",
    "RAMP_TO_RAMP",
]

# ============================================
# 2. MEMBACA DATA ABX
# ============================================

frames = []

for month, file_path in enumerate(FILES, start=1):

    if not file_path.exists():
        raise FileNotFoundError(
            f"File tidak ditemukan: {file_path}"
        )

    df = pd.read_csv(file_path)

    abx = df[
        df["UNIQUE_CARRIER"] == "ABX"
    ].copy()

    for column in NUMERIC_COLUMNS:
        abx[column] = pd.to_numeric(
            abx[column],
            errors="raise"
        )

    abx["MONTH"] = month

    frames.append(abx)

    print(
        f"Bulan {month}: {len(abx):,} baris ABX"
    )

data = pd.concat(frames, ignore_index=True)

# ============================================
# 3. AGREGASI PER KOMBINASI SEGMENT
# ============================================

grouped = (
    data.groupby(
        KEYS + ["MONTH"],
        dropna=False
    )
    .agg(
        DEPARTURES=("DEPARTURES_PERFORMED", "sum"),
        AIR_TIME=("AIR_TIME", "sum"),
        RAMP_TO_RAMP=("RAMP_TO_RAMP", "sum"),
    )
    .reset_index()
)

grouped["AIR_PER_DEPARTURE"] = (
    grouped["AIR_TIME"]
    .div(grouped["DEPARTURES"].replace(0, float("nan")))
)

grouped["RAMP_PER_DEPARTURE"] = (
    grouped["RAMP_TO_RAMP"]
    .div(grouped["DEPARTURES"].replace(0, float("nan")))
)

# ============================================
# 4. IDENTIFIKASI ANOMALI FEBRUARI
# ============================================

february = grouped[
    (grouped["MONTH"] == 2)
    & (grouped["AIR_PER_DEPARTURE"] > 1000)
].copy()

anomaly_keys = february[
    KEYS
].drop_duplicates()

# ============================================
# 5. PERBANDINGAN JANUARI - MARET
# ============================================

comparison = grouped.merge(
    anomaly_keys,
    on=KEYS,
    how="inner"
)

comparison = comparison.pivot(
    index=KEYS,
    columns="MONTH",
    values=[
        "AIR_PER_DEPARTURE",
        "RAMP_PER_DEPARTURE",
        "DEPARTURES",
    ]
)

metrics = [
    "AIR_PER_DEPARTURE",
    "RAMP_PER_DEPARTURE",
    "DEPARTURES",
]

expected_columns = pd.MultiIndex.from_product(
    [metrics, [1, 2, 3]]
)

comparison = comparison.reindex(
    columns=expected_columns
)

comparison.columns = [
    f"{metric}_MONTH_{month}"
    for metric, month in comparison.columns
]

comparison = comparison.reset_index()

# ============================================
# 6. MENAMPILKAN HASIL
# ============================================

print("\n" + "=" * 110)
print("PERBANDINGAN RUTE ABX ANOMALI FEBRUARI 2025")
print("=" * 110)

print(
    "Jumlah kombinasi anomali Februari:",
    len(comparison)
)

columns = KEYS + [
    "AIR_PER_DEPARTURE_MONTH_1",
    "AIR_PER_DEPARTURE_MONTH_2",
    "AIR_PER_DEPARTURE_MONTH_3",
    "RAMP_PER_DEPARTURE_MONTH_1",
    "RAMP_PER_DEPARTURE_MONTH_2",
    "RAMP_PER_DEPARTURE_MONTH_3",
    "DEPARTURES_MONTH_1",
    "DEPARTURES_MONTH_2",
    "DEPARTURES_MONTH_3",
]

print(
    comparison[columns]
    .sort_values(
        "AIR_PER_DEPARTURE_MONTH_2",
        ascending=False
    )
    .to_string(index=False)
)
