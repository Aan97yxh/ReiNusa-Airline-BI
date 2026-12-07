
from pathlib import Path
import pandas as pd

# ==========================================================
# 1. KONFIGURASI
# ==========================================================

# GANTI dengan DATA_DIR dari script sebelumnya yang berhasil.
DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\BI_Airline\data"
)

FILES = [
    DATA_DIR / f"T_T100D_SEGMENT_US_CARRIER_ONLY_{m}.csv"
    for m in [1, 2, 3]
]

KEYS = [
    "YEAR",
    "MONTH",
    "UNIQUE_CARRIER",
    "ORIGIN",
    "DEST",
    "AIRCRAFT_TYPE",
    "CLASS",
]

ADDITIVE_MEASURES = [
    "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED",
    "SEATS",
    "PASSENGERS",
    "FREIGHT",
    "RAMP_TO_RAMP",
    "AIR_TIME",
]

NUMERIC_COLUMNS = ADDITIVE_MEASURES + ["DISTANCE"]

# Folder output hanya berisi hasil pemeriksaan
OUTPUT_DIR = Path("reports")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================================
# 2. MEMBACA DATASET
# ==========================================================

print("=" * 90)
print("VALIDASI AGREGASI FACT_TRAFFIC - T-100 JAN-MAR 2025")
print("=" * 90)

frames = []

for month, file_path in enumerate(FILES, start=1):

    if not file_path.is_file():
        raise FileNotFoundError(
            f"File tidak ditemukan: {file_path}"
        )

    df = pd.read_csv(file_path, low_memory=False)

    # Validasi periode
    if not (
        (df["YEAR"] == 2025) &
        (df["MONTH"] == month)
    ).all():
        raise ValueError(
            f"Periode tidak sesuai: {file_path.name}"
        )

    df["_SOURCE_FILE"] = file_path.name
    df["_SOURCE_ROW"] = range(2, len(df) + 2)

    frames.append(df)

    print(f"Bulan {month}: {len(df):,} baris")

data = pd.concat(frames, ignore_index=True)

source_rows = len(data)

print(f"\nTotal baris sumber: {source_rows:,}")

# ==========================================================
# 3. VALIDASI GRAIN DAN TIPE DATA
# ==========================================================

if data[KEYS].isna().any().any():
    raise ValueError(
        "Ditemukan NULL pada kandidat grain."
    )

# Periksa konversi numerik sebelum agregasi.
# Pemeriksaan sebelumnya menunjukkan nilai numerik T-100
# tidak mengandung pecahan.
for col in NUMERIC_COLUMNS:

    numeric = pd.to_numeric(
        data[col],
        errors="raise"
    )

    if numeric.isna().any():
        raise ValueError(
            f"Nilai kosong pada {col}"
        )

    if not (numeric % 1 == 0).all():
        raise ValueError(
            f"Nilai pecahan ditemukan pada {col}"
        )

    # Konversi integer agar rekonsiliasi SUM eksak
    # untuk rentang nilai data yang sudah diperiksa.
    data[col] = numeric.astype("int64")

# ==========================================================
# 4. PEMERIKSAAN KONSISTENSI DISTANCE
# ==========================================================

print("\n" + "-" * 90)
print("PEMERIKSAAN KONSISTENSI DISTANCE")
print("-" * 90)

distance_check = (
    data.groupby(KEYS, dropna=False)["DISTANCE"]
    .nunique()
    .reset_index(name="DISTANCE_VARIANTS")
)

distance_conflicts = distance_check[
    distance_check["DISTANCE_VARIANTS"] > 1
]

print(
    "Kelompok dengan DISTANCE berbeda:",
    len(distance_conflicts)
)

distance_ok = distance_conflicts.empty

if not distance_ok:
    distance_conflicts.to_csv(
        OUTPUT_DIR / "t100_distance_conflicts.csv",
        index=False
    )
    print("Konflik DISTANCE ditemukan.")
    print("Agregasi tidak boleh disetujui dahulu.")

# ==========================================================
# 5. AGREGASI BERDASARKAN KANDIDAT GRAIN
# ==========================================================

aggregation_rules = {
    col: "sum"
    for col in ADDITIVE_MEASURES
}

# DISTANCE hanya boleh diambil satu nilainya
# apabila sudah diverifikasi konsisten.
aggregation_rules["DISTANCE"] = "first"

grouped = data.groupby(
    KEYS,
    dropna=False
)

aggregated = (
    grouped
    .agg(aggregation_rules)
    .reset_index()
)

# Jumlah baris asli yang membentuk setiap kelompok
source_counts = (
    grouped.size()
    .reset_index(name="SOURCE_ROW_COUNT")
)

aggregated = aggregated.merge(
    source_counts,
    on=KEYS,
    how="left",
    validate="one_to_one"
)

# ==========================================================
# 6. VALIDASI JUMLAH BARIS
# ==========================================================

print("\n" + "-" * 90)
print("VALIDASI JUMLAH BARIS")
print("-" * 90)

aggregated_rows = len(aggregated)
represented_rows = int(
    aggregated["SOURCE_ROW_COUNT"].sum()
)

source_unique_keys = len(
    data[KEYS].drop_duplicates()
)

print(f"Baris sumber              : {source_rows:,}")
print(f"Baris setelah agregasi     : {aggregated_rows:,}")
print(f"Kombinasi grain unik       : {source_unique_keys:,}")
print(f"Baris sumber terwakili     : {represented_rows:,}")
print(f"Selisih jumlah baris       : {source_rows - aggregated_rows:,}")

row_count_ok = (
    represented_rows == source_rows
    and aggregated_rows == source_unique_keys
    and aggregated[KEYS].duplicated().sum() == 0
)

print(
    "Status cakupan baris:",
    "PASS" if row_count_ok else "FAIL"
)

# ==========================================================
# 7. REKONSILIASI TOTAL MEASURE
# ==========================================================

print("\n" + "-" * 90)
print("REKONSILIASI TOTAL MEASURE")
print("-" * 90)

reconciliation = []

for col in ADDITIVE_MEASURES:

    source_total = int(data[col].sum())
    aggregate_total = int(aggregated[col].sum())

    difference = aggregate_total - source_total

    reconciliation.append({
        "MEASURE": col,
        "SOURCE_TOTAL": source_total,
        "AGGREGATED_TOTAL": aggregate_total,
        "DIFFERENCE": difference,
        "STATUS": "PASS" if difference == 0 else "FAIL",
    })

reconciliation_df = pd.DataFrame(reconciliation)

print(
    reconciliation_df.to_string(index=False)
)

measures_ok = (
    reconciliation_df["STATUS"] == "PASS"
).all()

# ==========================================================
# 8. VALIDASI PER BULAN
# ==========================================================

print("\n" + "-" * 90)
print("VALIDASI REKONSILIASI PER BULAN")
print("-" * 90)

monthly_results = []

for month in [1, 2, 3]:

    source_month = data[data["MONTH"] == month]
    aggregate_month = aggregated[
        aggregated["MONTH"] == month
    ]

    record = {
        "MONTH": month,
        "SOURCE_ROWS": len(source_month),
        "AGGREGATED_ROWS": len(aggregate_month),
        "REPRESENTED_ROWS": int(
            aggregate_month["SOURCE_ROW_COUNT"].sum()
        ),
    }

    for col in ADDITIVE_MEASURES:
        record[f"{col}_DIFF"] = (
            int(aggregate_month[col].sum())
            - int(source_month[col].sum())
        )

    monthly_results.append(record)

monthly_df = pd.DataFrame(monthly_results)

monthly_diff_cols = [
    f"{col}_DIFF"
    for col in ADDITIVE_MEASURES
]

monthly_df["STATUS"] = monthly_df.apply(
    lambda row: (
        "PASS"
        if (
            row["SOURCE_ROWS"] == row["REPRESENTED_ROWS"]
            and all(
                row[col] == 0
                for col in monthly_diff_cols
            )
        )
        else "FAIL"
    ),
    axis=1
)

print(
    monthly_df[
        [
            "MONTH",
            "SOURCE_ROWS",
            "AGGREGATED_ROWS",
            "REPRESENTED_ROWS",
            "STATUS",
        ]
    ].to_string(index=False)
)

monthly_ok = (
    monthly_df["STATUS"] == "PASS"
).all()

# ==========================================================
# 9. PEMERIKSAAN KELOMPOK BERULANG
# ==========================================================

print("\n" + "-" * 90)
print("RINGKASAN KELOMPOK BERULANG")
print("-" * 90)

repeated_groups = aggregated[
    aggregated["SOURCE_ROW_COUNT"] > 1
]

print(
    f"Jumlah kelompok berulang : {len(repeated_groups):,}"
)

print(
    "Total baris sumber dalam kelompok berulang:",
    int(repeated_groups["SOURCE_ROW_COUNT"].sum())
)

print(
    "Baris tambahan yang digabung:",
    int(
        (
            repeated_groups["SOURCE_ROW_COUNT"] - 1
        ).sum()
    )
)

# ==========================================================
# 10. MENYIMPAN LAPORAN VALIDASI
# ==========================================================

reconciliation_df.to_csv(
    OUTPUT_DIR / "t100_aggregation_reconciliation.csv",
    index=False
)

monthly_df.to_csv(
    OUTPUT_DIR / "t100_aggregation_monthly.csv",
    index=False
)

repeated_groups.to_csv(
    OUTPUT_DIR / "t100_aggregated_repeated_groups.csv",
    index=False
)

# ==========================================================
# 11. KESIMPULAN
# ==========================================================

all_checks_ok = (
    distance_ok
    and row_count_ok
    and measures_ok
    and monthly_ok
)

print("\n" + "=" * 90)
print("KESIMPULAN VALIDASI AGREGASI")
print("=" * 90)

print(
    "Konsistensi DISTANCE :",
    "PASS" if distance_ok else "FAIL"
)

print(
    "Cakupan baris sumber:",
    "PASS" if row_count_ok else "FAIL"
)

print(
    "Rekonsiliasi measure:",
    "PASS" if measures_ok else "FAIL"
)

print(
    "Rekonsiliasi bulanan:",
    "PASS" if monthly_ok else "FAIL"
)

if all_checks_ok:
    print("\nHASIL: SELURUH PEMERIKSAAN TEKNIS LULUS.")
    print(
        "Agregasi konsisten secara numerik, "
        "namun keputusan semantik ETL tetap "
        "memerlukan validasi aturan bisnis."
    )
else:
    print("\nHASIL: TERDAPAT PEMERIKSAAN GAGAL.")
    print(
        "Tinjau hasil sebelum menetapkan "
        "aturan agregasi FACT_TRAFFIC."
    )

print("\nLaporan disimpan di folder reports/.")
print("CSV sumber tidak dimodifikasi.")
