
from pathlib import Path
import pandas as pd

# Project folders
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_DIR / "datasets"

print("=" * 55)
print("       PONDGUARD - DATASET CHECK")
print("=" * 55)

# Check dataset folder
if not DATASET_DIR.exists():
    print("ERROR: Dataset folder not found!")
    raise SystemExit

# Find CSV and Excel files
files = list(DATASET_DIR.glob("*.csv"))
excel_files = list(DATASET_DIR.glob("*.xlsx"))

print(f"\nCSV files found: {len(files)}")
print(f"Excel files found: {len(excel_files)}")

# Check CSV files
for file in sorted(files):
    print(f"\nChecking: {file.name}")

    try:
        df = pd.read_csv(file, nrows=5)
        print("Status: Successfully read")
        print("Columns:", list(df.columns))
        print("First 5 rows:")
        print(df.head())

    except Exception as e:
        print("ERROR:", e)

# Check Excel files
for file in excel_files:
    print(f"\nChecking: {file.name}")

    try:
        df = pd.read_excel(file, nrows=5)
        print("Status: Successfully read")
        print("Columns:", list(df.columns))
        print(df.head())

    except Exception as e:
        print("ERROR:", e)

print("\n" + "=" * 55)
print("       DATASET CHECK COMPLETED")
print("=" * 55)
