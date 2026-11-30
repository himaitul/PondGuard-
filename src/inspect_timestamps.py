
from pathlib import Path
import pandas as pd

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

ponds = [
    "IoTpond1.csv",
    "IoTPond2.csv",
    "IoTPond3.csv",
    "IoTPond4.csv",
]

for filename in ponds:
    path = DATASET_DIR / filename
    df = pd.read_csv(path, low_memory=False)

    print("\n" + "=" * 60)
    print("FILE:", filename)

    if "created_at" not in df.columns:
        print("created_at column not found")
        continue

    timestamps = df["created_at"]

    print("Total rows:", len(df))
    print("Non-empty timestamps:", timestamps.notna().sum())
    print("Empty timestamps:", timestamps.isna().sum())

    print("\nFirst 10 original timestamps:")
    print(timestamps.head(10).to_string(index=False))

    print("\nLast 5 original timestamps:")
    print(timestamps.tail(5).to_string(index=False))

print("\nTIMESTAMP INSPECTION COMPLETED")
