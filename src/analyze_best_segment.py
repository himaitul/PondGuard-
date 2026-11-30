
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

print("\nSELECTED SEGMENT: 31")
print("Total readings:", len(segment))
print("Start:", segment["timestamp"].min())
print("End:", segment["timestamp"].max())

print("\nAVAILABLE COLUMNS:")
print(df.columns.tolist())

print("\nSENSOR DATA SUMMARY:")
print(segment.describe(include="all").to_string())

print("\nSEGMENT ANALYSIS COMPLETED")
