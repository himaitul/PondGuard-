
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

    print("\n" + "=" * 50)
    print("FILE:", filename)

    if "created_at" not in df.columns:
        print("Timestamp column not found")
        continue

    timestamps = pd.to_datetime(
        df["created_at"],
        errors="coerce",
        utc=True
    ).dropna().sort_values()

    intervals = timestamps.diff().dt.total_seconds().dropna()

    print("Valid timestamps:", len(timestamps))

    if len(intervals) > 0:
        print("Average interval (seconds):", round(intervals.mean(), 2))
        print("Median interval (seconds):", round(intervals.median(), 2))
        print("Minimum interval:", intervals.min())
        print("Maximum interval:", intervals.max())

        print("Intervals <= 5 seconds:", (intervals <= 5).sum())
        print("Intervals > 5 seconds:", (intervals > 5).sum())

print("\nTIME INTERVAL CHECK COMPLETED")
