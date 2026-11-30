
from pathlib import Path
import pandas as pd

# Dataset location
DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

# Read Pond 3 dataset
df = pd.read_csv(
    DATASET_DIR / "IoTPond3.csv",
    low_memory=False
)

# Clean timestamps
raw = df["created_at"].astype("string").str.strip()
cleaned = raw.str.replace(r"\s+CET$", "", regex=True)

df["timestamp"] = pd.to_datetime(
    cleaned,
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

# Remove invalid timestamps
df = df.dropna(subset=["timestamp"])

# Sort by timestamp
df = df.sort_values("timestamp").reset_index(drop=True)

# Identify continuous segments
df["gap_seconds"] = df["timestamp"].diff().dt.total_seconds()
df["segment"] = (df["gap_seconds"] > 300).cumsum()

# Select Segment 31
segment = df[df["segment"] == 31].copy()
segment = segment.reset_index(drop=True)

# DO column and threshold
DO_COLUMN = "Dissolved Oxygen(g/ml)"
THRESHOLD = 2

# Identify low-DO readings
segment["low_do"] = segment[DO_COLUMN] < THRESHOLD

# Identify separate low-DO episodes
segment["episode_group"] = (
    segment["low_do"] != segment["low_do"].shift()
).cumsum()

episodes = []

for _, group in segment[segment["low_do"]].groupby("episode_group"):

    start_time = group["timestamp"].iloc[0]
    end_time = group["timestamp"].iloc[-1]

    duration_minutes = (
        end_time - start_time
    ).total_seconds() / 60

    episodes.append({
        "start_time": start_time,
        "end_time": end_time,
        "duration_minutes": duration_minutes,
        "readings": len(group),
        "minimum_DO": group[DO_COLUMN].min(),
        "average_DO": group[DO_COLUMN].mean()
    })

episodes_df = pd.DataFrame(episodes)

print("\nLOW DO EPISODE ANALYSIS")
print("Threshold: DO below", THRESHOLD)

if not episodes_df.empty:

    print("\nTOTAL EPISODES:", len(episodes_df))

    print("\nLONGEST EPISODES:")

    longest = episodes_df.sort_values(
        "duration_minutes",
        ascending=False
    ).head(15)

    print(longest.round(3).to_string(index=False))

    print("\nEPISODE SUMMARY")

    print(
        episodes_df["duration_minutes"].describe().round(2)
    )

else:
    print("No low-DO episodes found.")

print("\nANALYSIS COMPLETED")
