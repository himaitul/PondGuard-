
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

FILE = (
    BASE_DIR / "outputs" /
    "early_warning_corrected_details.csv"
)

print("\nLOADING EARLY WARNING DETAILS...")

df = pd.read_csv(FILE)

print("\nTOTAL ROWS:", len(df))

print("\nCOLUMN NAMES:")
for column in df.columns:
    print("-", column)

print("\nDATA TYPES:")
print(df.dtypes.to_string())

print("\nFIRST 5 ROWS:")
print(df.head().to_string(index=False))

print("\nEARLY WARNING FILE INSPECTION COMPLETED")
