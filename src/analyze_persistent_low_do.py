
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

# Sort readings
df = df.sort_values("timestamp").reset_index(drop=True)

# Identify continuous data segments
df["gap_seconds"] = (
    df["timestamp"].diff().dt.total_seconds()
)

df["segment"] = (
    df["gap_seconds"] > 300
).cumsum()

# Select Pond 3 Segment 31
segment = df[df["segment"] == 31].copy()
segment = segment.reset_index(drop=True)

# Configuration
DO_COLUMN = "Dissolved Oxygen(g/ml)"
THRESHOLD = 2
MIN_READINGS = 5

# Identify low DO readings
segment["low_do"] = (
    segment[DO_COLUMN] < THRESHOLD
)

# Identify consecutive groups
segment["group"] = (
    segment["low_do"] != segment["low_do"].shift()
).cumsum()

episodes = []

# Analyze persistent low-DO episodes
for _, group in segment[segment["low_do"]].groupby("group"):

    if len(group) < MIN_READINGS:
        continue

    start_time = group["timestamp"].iloc[0]
    end_time = group["timestamp"].iloc[-1]

    duration_minutes = (
        end_time - start_time
    ).total_seconds() / 60

    time_gaps = (
        group["timestamp"].diff()
        .dt.total_seconds()
        .dropna()
    )

    episodes.append({
        "start_time": start_time,
        "end_time": end_time,
        "duration_minutes": duration_minutes,
        "readings": len(group),
        "minimum_DO": group[DO_COLUMN].min(),
        "average_DO": group[DO_COLUMN].mean(),
        "maximum_gap_seconds": (
            time_gaps.max() if not time_gaps.empty else 0
        )
    })

result = pd.DataFrame(episodes)

print("\nPERSISTENT LOW DO ANALYSIS")
print("DO Threshold:", THRESHOLD)
print("Minimum consecutive readings:", MIN_READINGS)

print("\nTOTAL PERSISTENT EPISODES:", len(result))

if not result.empty:

    print("\nLONGEST EPISODES BY DURATION")

    longest = result.sort_values(
        "duration_minutes",
        ascending=False
    ).head(15)

    print(
        longest.to_string(
            index=False,
            formatters={
                "duration_minutes": "{:.3f}".format,
                "minimum_DO": "{:.3f}".format,
                "average_DO": "{:.3f}".format,
                "maximum_gap_seconds": "{:.1f}".format
            }
        )
    )

    print("\nDURATION SUMMARY (MINUTES)")

    print(
        result["duration_minutes"]
        .describe()
        .round(3)
        .to_string()
    )

    print("\nREADING COUNT SUMMARY")

    print(
        result["readings"]
        .describe()
        .round(2)
        .to_string()
    )

else:
    print("No persistent low-DO episodes found.")

print("\nANALYSIS COMPLETED")
