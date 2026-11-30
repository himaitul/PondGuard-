
from pathlib import Path
import pandas as pd

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

filename = "IoTPond3.csv"

df = pd.read_csv(DATASET_DIR / filename, low_memory=False)

raw = df["created_at"].astype("string").str.strip()
cleaned = raw.str.replace(r"\s+CET$", "", regex=True)

timestamps = pd.to_datetime(
    cleaned,
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

df["timestamp"] = timestamps
df = df.dropna(subset=["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

df["gap_seconds"] = df["timestamp"].diff().dt.total_seconds()

# Start a new segment when the gap exceeds 5 minutes
df["segment"] = (df["gap_seconds"] > 300).cumsum()

segments = (
    df.groupby("segment")
    .agg(
        rows=("timestamp", "size"),
        start=("timestamp", "min"),
        end=("timestamp", "max")
    )
)

segments["duration_hours"] = (
    segments["end"] - segments["start"]
).dt.total_seconds() / 3600

segments = segments.sort_values("rows", ascending=False)

print("\nTOP 10 CONTINUOUS DATA SEGMENTS")
print(segments.head(10).to_string())

print("\nTOTAL SEGMENTS:", len(segments))
print("\nCONTINUOUS DATA ANALYSIS COMPLETED")
