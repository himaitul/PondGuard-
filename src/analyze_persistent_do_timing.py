
from pathlib import Path
import pandas as pd

# ==========================================
# CONFIGURATION
# ==========================================

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"

DATASET_FILE = DATASET_DIR / "IoTpond3.csv"

DO_THRESHOLD = 2
MIN_CONSECUTIVE_READINGS = 5
MAX_ALLOWED_GAP_SECONDS = 60

OUTPUT_DIR.mkdir(exist_ok=True)

# ==========================================
# LOAD DATA
# ==========================================

df = pd.read_csv(DATASET_FILE)

df["created_at"] = (
    pd.to_datetime(
        df["created_at"].astype(str).str.replace(" CET", "", regex=False),
        format="mixed",
        errors="coerce",
        dayfirst=True
    )
)

df["DO"] = pd.to_numeric(
    df["Dissolved Oxygen(g/ml)"],
    errors="coerce"
)

df = df.dropna(subset=["created_at", "DO"])
df = df.sort_values("created_at").reset_index(drop=True)

# ==========================================
# IDENTIFY PERSISTENT LOW DO EPISODES
# ==========================================

df["time_gap"] = df["created_at"].diff().dt.total_seconds()

df["low_do"] = df["DO"] < DO_THRESHOLD

df["new_group"] = (
    (~df["low_do"]) |
    (df["time_gap"] > MAX_ALLOWED_GAP_SECONDS)
)

df["group"] = df["new_group"].cumsum()

low_df = df[df["low_do"]].copy()

episodes = []

for group_id, group in low_df.groupby("group"):

    if len(group) < MIN_CONSECUTIVE_READINGS:
        continue

    start_time = group["created_at"].iloc[0]
    end_time = group["created_at"].iloc[-1]

    duration = (
        end_time - start_time
    ).total_seconds() / 60

    max_gap = group["created_at"].diff().dt.total_seconds().max()

    episodes.append({
        "start_time": start_time,
        "end_time": end_time,
        "duration_minutes": duration,
        "readings": len(group),
        "minimum_DO": group["DO"].min(),
        "average_DO": group["DO"].mean(),
        "maximum_gap_seconds": max_gap
    })

episodes_df = pd.DataFrame(episodes)

# ==========================================
# ASSIGN TIME PERIOD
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
    # SUMMARY BY TIME PERIOD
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

    # ======================================
    # DAILY EPISODE COUNT
    # ======================================

    daily_summary = (
        episodes_df.groupby(["date", "period"])
        .size()
        .unstack(fill_value=0)
        .reindex(columns=["Night", "Morning", "Afternoon"], fill_value=0)
    )

    # ======================================
    # SAVE RESULTS
    # ======================================

    episodes_df.to_csv(
        OUTPUT_DIR / "persistent_do_episodes_by_time.csv",
        index=False
    )

    summary.to_csv(
        OUTPUT_DIR / "persistent_do_timing_summary.csv"
    )

    daily_summary.to_csv(
        OUTPUT_DIR / "persistent_do_daily_timing.csv"
    )

    # ======================================
    # DISPLAY RESULTS
    # ======================================

    print("\nPERSISTENT LOW DO TIMING ANALYSIS")

    print("\nThreshold:", DO_THRESHOLD)
    print("Minimum consecutive readings:", MIN_CONSECUTIVE_READINGS)
    print("Maximum allowed gap:", MAX_ALLOWED_GAP_SECONDS, "seconds")

    print("\nTOTAL PERSISTENT EPISODES:", len(episodes_df))

    print("\nEPISODES BY TIME PERIOD")
    print(summary)

    print("\nDAILY EPISODE COUNTS")
    print(daily_summary)

    print("\nOUTPUT FILES SAVED:")
    print("1. persistent_do_episodes_by_time.csv")
    print("2. persistent_do_timing_summary.csv")
    print("3. persistent_do_daily_timing.csv")

else:
    print("No persistent low DO episodes found.")

print("\nANALYSIS COMPLETED")

