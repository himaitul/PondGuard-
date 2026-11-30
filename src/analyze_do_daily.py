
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

segment = segment.set_index("timestamp")

daily = segment.resample("1D").agg({
    "Dissolved Oxygen(g/ml)": [
        "mean", "min", "max", "count"
    ],
    "Temperature(C)": "mean",
    "PH": "mean"
})

print("\nDAILY SENSOR ANALYSIS")
print(daily.round(3).to_string())

print("\nTOTAL DAYS:", len(daily))
print("\nDAILY ANALYSIS COMPLETED")
