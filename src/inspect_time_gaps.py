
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
    df = pd.read_csv(DATASET_DIR / filename, low_memory=False)

    raw = df["created_at"].astype("string").str.strip()
    cleaned = raw.str.replace(r"\s+CET$", "", regex=True)

    timestamps = pd.to_datetime(
        cleaned,
        format="%Y-%m-%d %H:%M:%S",
        errors="coerce"
    )

    missing = timestamps.isna()

    timestamps.loc[missing] = pd.to_datetime(
        cleaned.loc[missing],
        format="%d/%m/%Y",
        errors="coerce"
    )

    valid = timestamps.dropna().sort_values()
    intervals = valid.diff().dropna().dt.total_seconds()

    print("\n" + "=" * 55)
    print("FILE:", filename)

    print("Duplicate timestamps:", valid.duplicated().sum())
    print("Gaps over 1 minute:", (intervals > 60).sum())
    print("Gaps over 5 minutes:", (intervals > 300).sum())
    print("Gaps over 1 hour:", (intervals > 3600).sum())

    print("\nLargest 5 gaps:")

    largest = intervals.nlargest(5)

    for index, seconds in largest.items():
        previous_time = valid.iloc[index - 1]
        current_time = valid.iloc[index]

        print(
            f"{previous_time} -> {current_time} "
            f"| Gap: {seconds / 3600:.2f} hours"
        )

print("\nGAP INSPECTION COMPLETED")
