
from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILES = sorted(DATA_DIR.glob("T_T100D_SEGMENT_US_CARRIER_ONLY_*.csv"))

print("=" * 90)
print("PEMERIKSAAN TIPE DATASET T-100")
print("=" * 90)

for file_path in FILES:
    print("\n" + "=" * 90)
    print(f"FILE: {file_path.name}")

    df = pd.read_csv(file_path, nrows=1000)

    print(f"{'Kolom':30} {'Tipe Data':15}")
    print("-" * 50)

    for column, dtype in df.dtypes.items():
        print(f"{column:30} {str(dtype):15}")
