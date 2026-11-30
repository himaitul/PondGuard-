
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

    print("\n" + "=" * 55)
    print("FILE:", filename)

    raw = df["created_at"].astype("string").str.strip()

    # Remove CET text
    cleaned = raw.str.replace(r"\s+CET$", "", regex=True)

    # First timestamp format
    timestamps = pd.to_datetime(
        cleaned,
        format="%Y-%m-%d %H:%M:%S",
        errors="coerce"
    )

    # Try the second format for remaining values
    missing = timestamps.isna()

    timestamps.loc[missing] = pd.to_datetime(
        cleaned.loc[missing],
        format="%d/%m/%Y",
        errors="coerce"
    )

    valid = timestamps.dropna().sort_values()
    intervals = valid.diff().dt.total_seconds().dropna()

    print("Total rows:", len(df))
    print("Valid timestamps:", len(valid))
    print("Invalid timestamps:", timestamps.isna().sum())

    if len(intervals) > 0:
        print("Median interval (seconds):", intervals.median())
        print("Average interval (seconds):", round(intervals.mean(), 2))
        print("Minimum interval:", intervals.min())
        print("Maximum interval:", intervals.max())

        print("Intervals <= 5 seconds:", (intervals <= 5).sum())
        print("Intervals > 5 seconds:", (intervals > 5).sum())

print("\nTIMESTAMP CHECK COMPLETED")
