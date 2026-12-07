
from pathlib import Path
import pandas as pd

# Salin DATA_DIR dari script sebelumnya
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

frames = []

for file_path in FILES:
    if not file_path.is_file():
        raise FileNotFoundError(file_path)

    frames.append(pd.read_csv(file_path, low_memory=False))

data = pd.concat(frames, ignore_index=True)

# Ambil semua baris dalam kelompok kandidat grain berulang
duplicates = data[
    data.duplicated(subset=KEYS, keep=False)
].copy()

duplicates = duplicates.sort_values(KEYS)

# Seluruh kolom selain kandidat grain
other_columns = [
    col for col in data.columns
    if col not in KEYS
]

# Cari kolom yang berbeda dalam setiap kelompok
results = []

for key_values, group in duplicates.groupby(
    KEYS, dropna=False
):
    row = dict(zip(KEYS, key_values))
    row["JUMLAH_BARIS"] = len(group)

    differing_columns = []

    for col in other_columns:
        if group[col].nunique(dropna=False) > 1:
            differing_columns.append(col)

    row["KOLOM_BERBEDA"] = ", ".join(differing_columns)
    results.append(row)

summary = pd.DataFrame(results)

# Frekuensi setiap kolom yang memiliki perbedaan
column_counts = {
    col: sum(
        col in item.split(", ")
        for item in summary["KOLOM_BERBEDA"]
    )
    for col in other_columns
}

frequency = pd.Series(
    column_counts,
    name="JUMLAH_KELOMPOK"
).sort_values(ascending=False)

frequency = frequency[frequency > 0]

print("=" * 80)
print("INVESTIGASI KELOMPOK DUPLIKAT T-100")
print("=" * 80)

print(f"Total kelompok berulang: {len(summary)}")
print(f"Total baris terlibat: {len(duplicates)}")

print("\nFREKUENSI KOLOM YANG BERBEDA:")
print(frequency.to_string())

print("\nCONTOH 10 KELOMPOK:")
print(
    summary[
        KEYS + ["JUMLAH_BARIS", "KOLOM_BERBEDA"]
    ].head(10).to_string(index=False)
)

# Contoh detail satu kelompok dengan 3 baris
groups_of_three = duplicates.groupby(
    KEYS, dropna=False
).filter(lambda group: len(group) == 3)

print("\nDETAIL CONTOH KELOMPOK 3 BARIS:")

if not groups_of_three.empty:
    first_key = tuple(
        groups_of_three.iloc[0][KEYS].tolist()
    )

    mask = pd.Series(True, index=duplicates.index)

    for col, value in zip(KEYS, first_key):
        mask &= duplicates[col].eq(value)

    print(
        duplicates.loc[mask].to_string(index=False)
    )
else:
    print("Tidak ada kelompok berisi 3 baris.")

# Simpan hasil investigasi, bukan mengubah data sumber
output_dir = Path("reports")
output_dir.mkdir(exist_ok=True)

summary.to_csv(
    output_dir / "t100_duplicate_group_summary.csv",
    index=False
)

duplicates.to_csv(
    output_dir / "t100_duplicate_group_details.csv",
    index=False
)

print("\nHasil disimpan di folder reports/")
print("Dataset asli tidak dimodifikasi.")
