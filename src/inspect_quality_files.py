
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

FILES = [
    "sensor_quality_flags.csv",
    "validated_persistent_low_do_candidates.csv"
]

for filename in FILES:

    file_path = OUTPUT_DIR / filename

    print("\n" + "=" * 60)
    print(filename)
    print("=" * 60)

    if not file_path.exists():
        print("FILE NOT FOUND")
        continue

    df = pd.read_csv(file_path)

    print("\nRows:", len(df))
    print("\nColumns:")
    print(df.columns.tolist())

    print("\nFirst 5 rows:")
    print(df.head().to_string(index=False))

    print("\nData types:")
    print(df.dtypes.to_string())

print("\nFILE INSPECTION COMPLETED")
