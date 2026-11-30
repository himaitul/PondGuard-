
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
segment = segment.reset_index(drop=True)

DO_COLUMN = "Dissolved Oxygen(g/ml)"
THRESHOLD = 2

segment["low_do"] = segment[DO_COLUMN] < THRESHOLD

# Start a new group when low-DO status changes
segment["group"] = (
    segment["low_do"] != segment["low_do"].shift()
).cumsum()

episodes = []

for _, group in segment[segment["low_do"]].groupby("group"):

    episodes.append({
        "start": group["timestamp"].iloc[0],
        "end": group["timestamp"].iloc[-1],
        "readings": len(group),
        "minimum_DO": group[DO_COLUMN].min(),
        "average_DO": group[DO_COLUMN].mean(),
        "max_gap_seconds": group["timestamp"].diff().dt.total_seconds().max()
    })

result = pd.DataFrame(episodes)

print("\nCONSECUTIVE LOW DO ANALYSIS")

print("\nTOTAL EPISODES:", len(result))

print("\nEPISODES BY NUMBER OF READINGS")

for minimum_readings in [2, 3, 5, 10]:

    count = (result["readings"] >= minimum_readings).sum()

    print(
        f"At least {minimum_readings} consecutive readings:",
        count
    )

print("\nLONGEST EPISODES BY READING COUNT")

print(
    result.sort_values(
        "readings",
        ascending=False
    ).head(15).to_string(index=False)
)

print("\nANALYSIS COMPLETED")
