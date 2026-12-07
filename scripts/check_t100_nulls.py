
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = sorted(DATA_DIR.glob("T_T100D_SEGMENT_US_CARRIER_ONLY_*.csv"))

print("=" * 90)
print("PEMERIKSAAN NILAI KOSONG DATASET T-100")
print("=" * 90)

for file_path in FILES:
    print("\n" + "=" * 90)
    print(f"FILE: {file_path.name}")

    df = pd.read_csv(file_path)

    null_count = df.isnull().sum()
    null_percent = (null_count / len(df)) * 100

    result = pd.DataFrame({
        "Jumlah_NULL": null_count,
        "Persentase_NULL": null_percent.round(2)
    })

    result = result[result["Jumlah_NULL"] > 0]

    if result.empty:
        print("Tidak ditemukan nilai NULL.")
    else:
        print(result.to_string())

    print(f"\nTotal baris: {len(df):,}")
    print(f"Total sel NULL: {df.isnull().sum().sum():,}")
