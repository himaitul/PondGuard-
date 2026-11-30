
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

FILE = (
    BASE_DIR / "outputs" /
    "quality_matched_non_event_comparisons.csv"
)

df = pd.read_csv(FILE)

df["timestamp"] = pd.to_datetime(df["timestamp"])

df = df.sort_values("timestamp").copy()

df["interval_seconds"] = (
    df["timestamp"].diff().dt.total_seconds()
)

print("\n==============================================")
print("NON-EVENT TIMESTAMP INTERVAL ANALYSIS")
print("==============================================")

print("\nINTERVAL STATISTICS:")
print(
    df["interval_seconds"]
    .describe(
        percentiles=[0.25, 0.50, 0.75, 0.90, 0.95, 0.99]
    )
    .to_string()
)

print("\nINTERVAL DISTRIBUTION:")

bins = [0, 30, 60, 120, 180, 300, 600, float("inf")]

labels = [
    "0-30 sec",
    "30-60 sec",
    "60-120 sec",
    "120-180 sec",
    "180-300 sec",
    "300-600 sec",
    "Above 600 sec",
]

df["interval_group"] = pd.cut(
    df["interval_seconds"],
    bins=bins,
    labels=labels,
    right=True
)

print(
    df["interval_group"]
    .value_counts(sort=False)
    .to_string()
)

print("\nFIRST 15 INTERVALS:")
print(
    df[["timestamp", "interval_seconds"]]
    .head(15)
    .to_string(index=False)
)

print("\nINTERVAL ANALYSIS COMPLETED")
