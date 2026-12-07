
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = sorted(DATA_DIR.glob("T_T100D_SEGMENT_US_CARRIER_ONLY_*.csv"))

if not FILES:
    raise FileNotFoundError(
        "File T-100 tidak ditemukan. Periksa DATA_DIR dan nama file."
    )

print("=" * 90)
print("PEMERIKSAAN STRUKTUR DATASET T-100")
print("=" * 90)

all_columns = []
total_rows = 0

for file_path in FILES:
    print("\n" + "=" * 90)
    print(f"FILE: {file_path.name}")

    columns = pd.read_csv(file_path, nrows=0).columns.tolist()
    row_count = 0

    for chunk in pd.read_csv(file_path, chunksize=100_000):
        row_count += len(chunk)

    print(f"Jumlah baris  : {row_count:,}")
    print(f"Jumlah kolom  : {len(columns)}")
    print("\nDaftar kolom:")

    for i, column in enumerate(columns, start=1):
        print(f"{i:02d}. {column}")

    all_columns.append(columns)
    total_rows += row_count

print("\n" + "=" * 90)
print("RINGKASAN")
print("=" * 90)

print(f"Jumlah file ditemukan : {len(FILES)}")
print(f"Total seluruh baris   : {total_rows:,}")

if all(col == all_columns[0] for col in all_columns):
    print("Konsistensi kolom     : SAMA")
else:
    print("Konsistensi kolom     : BERBEDA")

print(f"Jumlah kolom acuan    : {len(all_columns[0])}")
