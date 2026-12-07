
from pathlib import Path
import pandas as pd

# ==================================================
# 1. KONFIGURASI
# ==================================================

# Gunakan DATA_DIR yang sama dengan script ABX
# yang berhasil dijalankan sebelumnya.
DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\BI_Airline\data"
)

FILES = [
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_1.csv",
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_2.csv",
    DATA_DIR / "T_T100D_SEGMENT_US_CARRIER_ONLY_3.csv",
]

# Kandidat grain berdasarkan kode
KEY_CODE = [
    "YEAR",
    "MONTH",
    "UNIQUE_CARRIER",
    "ORIGIN",
    "DEST",
    "AIRCRAFT_TYPE",
    "CLASS",
]

# Kandidat grain berdasarkan ID
KEY_ID = [
    "YEAR",
    "MONTH",
    "AIRLINE_ID",
    "ORIGIN_AIRPORT_ID",
    "DEST_AIRPORT_ID",
    "AIRCRAFT_TYPE",
    "CLASS",
]

EXPECTED_COLUMNS = [
    "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED",
    "SEATS",
    "PASSENGERS",
    "FREIGHT",
    "DISTANCE",
    "RAMP_TO_RAMP",
    "AIR_TIME",
    "UNIQUE_CARRIER",
    "AIRLINE_ID",
    "UNIQUE_CARRIER_NAME",
    "ORIGIN_AIRPORT_ID",
    "ORIGIN",
    "DEST_AIRPORT_ID",
    "DEST",
    "AIRCRAFT_TYPE",
    "YEAR",
    "MONTH",
    "CLASS",
]

# ==================================================
# 2. MEMBACA DATASET
# ==================================================

frames = []

print("=" * 80)
print("PEMERIKSAAN DUPLIKASI DAN GRAIN DATASET T-100")
print("=" * 80)

for month, file_path in enumerate(FILES, start=1):

    if not file_path.exists():
        raise FileNotFoundError(
            f"File tidak ditemukan: {file_path}"
        )

    df = pd.read_csv(
        file_path,
        low_memory=False
    )

    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(
            f"Struktur kolom tidak sesuai: {file_path.name}"
        )

    invalid_period = (
        (pd.to_numeric(df["YEAR"], errors="coerce") != 2025)
        |
        (pd.to_numeric(df["MONTH"], errors="coerce") != month)
    )

    if invalid_period.any():
        raise ValueError(
            f"Periode tidak sesuai pada {file_path.name}: "
            f"{invalid_period.sum()} baris"
        )

    # Hanya untuk pelacakan asal file
    df["_SOURCE_FILE"] = file_path.name

    frames.append(df)

    print(
        f"Bulan {month}: "
        f"{len(df):,} baris"
    )

data = pd.concat(
    frames,
    ignore_index=True
)

print(f"\nTotal baris: {len(data):,}")

# ==================================================
# 3. FUNGSI PEMERIKSAAN DUPLIKASI
# ==================================================

def check_duplicates(df, keys, label):

    print("\n" + "-" * 80)
    print(label)
    print("-" * 80)

    # Semua baris yang termasuk kelompok duplikat
    duplicate_mask = df.duplicated(
        subset=keys,
        keep=False
    )

    duplicated_rows = df.loc[
        duplicate_mask
    ].copy()

    # Baris tambahan di luar satu baris per kombinasi
    extra_rows = df.duplicated(
        subset=keys,
        keep="first"
    ).sum()

    unique_combinations = df[keys].drop_duplicates()

    print(
        f"Jumlah kombinasi unik: "
        f"{len(unique_combinations):,}"
    )

    print(
        f"Baris dalam kelompok duplikat: "
        f"{len(duplicated_rows):,}"
    )

    print(
        f"Baris duplikat tambahan: "
        f"{extra_rows:,}"
    )

    if duplicated_rows.empty:
        print("Hasil: Tidak ditemukan duplikasi.")
        return

    group_counts = (
        duplicated_rows
        .groupby(keys, dropna=False)
        .size()
        .reset_index(name="JUMLAH_BARIS")
        .sort_values(
            "JUMLAH_BARIS",
            ascending=False
        )
    )

    print(
        f"Jumlah kombinasi yang berulang: "
        f"{len(group_counts):,}"
    )

    print("\nContoh 10 kombinasi berulang:")

    print(
        group_counts.head(10).to_string(
            index=False
        )
    )


# ==================================================
# 4. DUPLIKASI BARIS IDENTIK
# ==================================================

# Kolom pelacakan file tidak termasuk data asli
original_columns = EXPECTED_COLUMNS

check_duplicates(
    data,
    original_columns,
    "PEMERIKSAAN A: DUPLIKASI SELURUH 19 KOLOM"
)

# ==================================================
# 5. DUPLIKASI BERDASARKAN KODE
# ==================================================

check_duplicates(
    data,
    KEY_CODE,
    "PEMERIKSAAN B: KANDIDAT GRAIN BERDASARKAN KODE"
)

# ==================================================
# 6. DUPLIKASI BERDASARKAN ID
# ==================================================

check_duplicates(
    data,
    KEY_ID,
    "PEMERIKSAAN C: KANDIDAT GRAIN BERDASARKAN ID"
)

# ==================================================
# 7. PEMERIKSAAN PER BULAN
# ==================================================

print("\n" + "=" * 80)
print("RINGKASAN DUPLIKASI PER BULAN")
print("=" * 80)

results = []

for month in [1, 2, 3]:

    subset = data[
        data["MONTH"] == month
    ]

    results.append({
        "MONTH": month,
        "TOTAL_ROWS": len(subset),
        "EXACT_DUPLICATES": subset.duplicated(
            subset=original_columns
        ).sum(),
        "CODE_KEY_DUPLICATES": subset.duplicated(
            subset=KEY_CODE
        ).sum(),
        "ID_KEY_DUPLICATES": subset.duplicated(
            subset=KEY_ID
        ).sum(),
    })

summary = pd.DataFrame(results)

print(
    summary.to_string(index=False)
)

# ==================================================
# 8. PEMERIKSAAN NULL PADA KANDIDAT KEY
# ==================================================

print("\n" + "=" * 80)
print("PEMERIKSAAN NULL PADA KANDIDAT GRAIN")
print("=" * 80)

all_keys = list(dict.fromkeys(
    KEY_CODE + KEY_ID
))

null_counts = data[
    all_keys
].isna().sum()

print(null_counts.to_string())

# ==================================================
# 9. KESIMPULAN AWAL
# ==================================================

code_duplicates = data.duplicated(
    subset=KEY_CODE
).sum()

id_duplicates = data.duplicated(
    subset=KEY_ID
).sum()

print("\n" + "=" * 80)
print("KESIMPULAN AWAL")
print("=" * 80)

if code_duplicates == 0 and id_duplicates == 0:
    print(
        "Kedua kandidat grain unik pada dataset "
        "yang diperiksa."
    )
else:
    print(
        "Ditemukan kombinasi berulang pada "
        "setidaknya satu kandidat grain."
    )
    print(
        "Perlu investigasi sebelum menentukan "
        "unique constraint FACT_TRAFFIC."
    )

print("\nPemeriksaan selesai.")
print("Dataset sumber tidak dimodifikasi.")
