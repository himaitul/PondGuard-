
from pathlib import Path
import pandas as pd

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

df = pd.read_csv(
    DATASET_DIR / "IoTPond3.csv",
    low_memory=False
)

raw = df["created_at"].astype("string").str.strip()
cleaned = raw.str.replace(r"\s+CET$", "", regex=True)

df["timestamp"] = pd.to_datetime(
    cleaned,
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

df = df.dropna(subset=["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

df["gap_seconds"] = df["timestamp"].diff().dt.total_seconds()
df["segment"] = (df["gap_seconds"] > 300).cumsum()

segment = df[df["segment"] == 31].copy()

segment["hour"] = segment["timestamp"].dt.hour

segment["period"] = segment["hour"].apply(
    lambda h: "Day" if 6 <= h < 18 else "Night"
)

daily_comparison = segment.groupby(
    [segment["timestamp"].dt.date, "period"]
).agg(
    DO_mean=("Dissolved Oxygen(g/ml)", "mean"),
    DO_min=("Dissolved Oxygen(g/ml)", "min"),
    DO_max=("Dissolved Oxygen(g/ml)", "max"),
    readings=("Dissolved Oxygen(g/ml)", "count")
)

print("\nDAY VS NIGHT DO ANALYSIS")
print(daily_comparison.round(3).to_string())

print("\nOVERALL DAY VS NIGHT SUMMARY")

overall = segment.groupby("period")[
    "Dissolved Oxygen(g/ml)"
].agg(["mean", "min", "max", "count"])

print(overall.round(3).to_string())

print("\nDAY NIGHT ANALYSIS COMPLETED")
