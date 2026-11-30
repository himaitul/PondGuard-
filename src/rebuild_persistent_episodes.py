
from pathlib import Path
import pandas as pd

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

DO_THRESHOLD = 2
MIN_READINGS = 5
MAX_GAP_SECONDS = 60

OUTPUT_DIR.mkdir(exist_ok=True)

# ==========================================
# LOAD ORIGINAL DATASET
# ==========================================

print("\nLOADING ORIGINAL DATASET...")

df = pd.read_csv(DATASET_FILE)

df["created_at"] = pd.to_datetime(
    df["created_at"].astype(str).str.replace(
        " CET", "", regex=False
    ),
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

df["DO"] = pd.to_numeric(
    df["Dissolved Oxygen(g/ml)"],
    errors="coerce"
)

df = df.dropna(subset=["created_at", "DO"])

df = df.sort_values("created_at").reset_index(drop=True)

print("Valid readings:", len(df))
print("Start:", df["created_at"].min())
print("End:", df["created_at"].max())

# ==========================================
# DETECT LOW DO READINGS
# ==========================================

df["time_gap"] = (
    df["created_at"].diff().dt.total_seconds()
)

df["low_do"] = df["DO"] < DO_THRESHOLD

# A new group starts when:
# 1. Current reading is not low DO
# 2. Time gap exceeds 60 seconds

df["new_group"] = (
    (~df["low_do"]) |
    (df["time_gap"] > MAX_GAP_SECONDS)
)

df["group_id"] = df["new_group"].cumsum()

low_df = df[df["low_do"]].copy()

# ==========================================
# BUILD EPISODES
# ==========================================

episodes = []

for group_id, group in low_df.groupby("group_id"):

    if len(group) < MIN_READINGS:
        continue

    start_time = group["created_at"].iloc[0]
    end_time = group["created_at"].iloc[-1]

    duration = (
        end_time - start_time
    ).total_seconds() / 60

    max_gap = (
        group["created_at"]
        .diff()
        .dt.total_seconds()
        .max()
    )

    episodes.append({
        "start_time": start_time,
        "end_time": end_time,
        "duration_minutes": round(duration, 3),
        "readings": len(group),
        "minimum_DO": round(group["DO"].min(), 3),
        "average_DO": round(group["DO"].mean(), 3),
        "maximum_gap_seconds": max_gap
    })

episodes_df = pd.DataFrame(episodes)

# ==========================================
# CLASSIFY TIME PERIOD
# ==========================================

def classify_period(hour):

    if hour >= 18 or hour < 6:
        return "Night"

    elif hour < 12:
        return "Morning"

    else:
        return "Afternoon"


if not episodes_df.empty:

    episodes_df["period"] = (
        episodes_df["start_time"]
        .dt.hour
        .apply(classify_period)
    )

    episodes_df["date"] = (
        episodes_df["start_time"].dt.date
    )

    # ======================================
    # SAVE NEW EPISODE FILE
    # ======================================

    output_file = (
        OUTPUT_DIR / "persistent_do_episodes_rebuilt.csv"
    )

    episodes_df.to_csv(
        output_file,
        index=False
    )

    # ======================================
    # SUMMARY
    # ======================================

    summary = (
        episodes_df.groupby("period")
        .agg(
            total_episodes=("period", "count"),
            average_duration=("duration_minutes", "mean"),
            longest_duration=("duration_minutes", "max"),
            average_minimum_DO=("minimum_DO", "mean"),
            average_readings=("readings", "mean")
        )
        .reindex(["Night", "Morning", "Afternoon"])
        .fillna(0)
        .round(3)
    )

    summary.to_csv(
        OUTPUT_DIR / "persistent_do_rebuilt_summary.csv"
    )

    print("\nPERSISTENT LOW DO REBUILD")
    print("=" * 50)

    print("DO Threshold:", DO_THRESHOLD)
    print("Minimum readings:", MIN_READINGS)
    print("Maximum gap:", MAX_GAP_SECONDS, "seconds")

    print("\nTOTAL PERSISTENT EPISODES:", len(episodes_df))

    print("\nEPISODES BY TIME PERIOD")
    print(summary)

    print("\nREBUILT TIMESTAMP RANGE")
    print("Start:", episodes_df["start_time"].min())
    print("End:", episodes_df["end_time"].max())

    print("\nMAXIMUM GAP:")
    print(episodes_df["maximum_gap_seconds"].max())

    print("\nOUTPUT FILES:")
    print("persistent_do_episodes_rebuilt.csv")
    print("persistent_do_rebuilt_summary.csv")

else:
    print("\nNO PERSISTENT LOW DO EPISODES FOUND.")

print("\nREBUILD COMPLETED")
