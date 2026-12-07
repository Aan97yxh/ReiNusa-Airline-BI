
from pathlib import Path
import pandas as pd

# Lokasi folder dataset asli
DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

# Daftar enam dataset
FILES = {
    "OTP Januari": "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_1.csv",
    "OTP Februari": "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_2.csv",
    "OTP Maret": "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_3.csv",
    "T100 Januari": "T_T100D_SEGMENT_US_CARRIER_ONLY_1.csv",
    "T100 Februari": "T_T100D_SEGMENT_US_CARRIER_ONLY_2.csv",
    "T100 Maret": "T_T100D_SEGMENT_US_CARRIER_ONLY_3.csv",
}

# Pemeriksaan struktur setiap file
structures = {}

for label, filename in FILES.items():
    file_path = DATA_DIR / filename

    print(f"\n{'=' * 60}")
    print(f"DATASET: {label}")
    print(f"FILE: {filename}")

    if not file_path.exists():
        print("STATUS: FILE TIDAK DITEMUKAN")
        continue

    # Baca header saja terlebih dahulu
    columns = pd.read_csv(file_path, nrows=0).columns.tolist()

    # Hitung jumlah baris data tanpa memuat seluruh isi ke memori
    row_count = sum(
        1 for _ in open(file_path, encoding="utf-8-sig")
    ) - 1

    structures[label] = columns

    print(f"STATUS: DITEMUKAN")
    print(f"JUMLAH KOLOM: {len(columns)}")
    print(f"JUMLAH BARIS: {row_count:,}")
    print("DAFTAR KOLOM:")

    for i, column in enumerate(columns, start=1):
        print(f"{i}. {column}")

# Perbandingan struktur antarb​​ulan
print("\n\n========== PERBANDINGAN STRUKTUR ==========")

for group, labels in {
    "OTP": ["OTP Januari", "OTP Februari", "OTP Maret"],
    "T100": ["T100 Januari", "T100 Februari", "T100 Maret"],
}.items():
    available = [label for label in labels if label in structures]

    print(f"\n{group}")

    if len(available) < 2:
        print("Belum cukup file untuk dibandingkan.")
        continue

    reference = structures[available[0]]

    for label in available[1:]:
        current = structures[label]

        if reference == current:
            print(f"{label}: STRUKTUR SAMA")
        else:
            print(f"{label}: STRUKTUR BERBEDA")
            print("Kolom tambahan:", sorted(set(current) - set(reference)))
            print("Kolom hilang:", sorted(set(reference) - set(current)))
