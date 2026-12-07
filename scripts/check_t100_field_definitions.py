from pathlib import Path
import pandas as pd

DATA_DIR = Path(
    r"C:\Users\mansh\OneDrive\Documents\# SEMESTER 5\Kecerdasan Bisnis (BI)\5. UTS\#Processed Dataset"
)

FILE = DATA_DIR / "Documentation.csv"

df = pd.read_csv(FILE)

fields_to_check = [
    "DEPARTURES_SCHEDULED",
    "DEPARTURES_PERFORMED",
    "DISTANCE",
    "RAMP_TO_RAMP",
    "AIR_TIME",
]

result = df[df["SYS_FIELD_NAME"].isin(fields_to_check)]

print("=" * 90)
print("DOKUMENTASI FIELD T-100")
print("=" * 90)

print(result.to_string(index=False))