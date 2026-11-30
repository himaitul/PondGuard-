
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
EPISODE_FILE = BASE_DIR / "outputs" / "gap_validated_low_do_episodes.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

WARNING_WINDOWS = [1, 2, 5]
TOLERANCE_SECONDS = 30

print("\nLOADING SENSOR DATA AND VALIDATED EPISODES...")

# Load sensor data
df = pd.read_csv(DATA_FILE)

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

df = df.dropna(
    subset=["created_at", "DO"]
)

df = df.sort_values(
    "created_at"
).reset_index(drop=True)

# Load validated episodes
episodes = pd.read_csv(EPISODE_FILE)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"],
    format="%Y-%m-%d %H:%M:%S"
)

timestamps = df["created_at"].to_numpy()
results = []

print("Sensor readings:", len(df))
print("Validated episodes:", len(episodes))
print("Tolerance:", TOLERANCE_SECONDS, "seconds")

# Analyze each episode
for number, episode in episodes.iterrows():

    start = episode["start_time"]

    # Find first low DO reading in the episode
    episode_readings = df[
        (df["created_at"] >= start) &
        (df["created_at"] <= pd.to_datetime(episode["end_time"]))
    ]

    if episode_readings.empty:
        continue

    first_low_do = episode_readings.iloc[0]["DO"]

    record = {
        "episode_number": number + 1,
        "start_time": start,
        "first_low_DO": first_low_do,
        "minimum_DO": episode["minimum_DO"],
        "severity": episode["severity"],
        "period": episode["period"]
    }

    for minutes in WARNING_WINDOWS:

        target_time = start - pd.Timedelta(minutes=minutes)

        position = timestamps.searchsorted(
            target_time.to_datetime64(),
            side="right"
        ) - 1

        if position < 0:
            record[f"DO_{minutes}min_before"] = None
            record[f"actual_lookback_{minutes}min_sec"] = None
            record[f"drop_{minutes}min"] = None
            record[f"drop_rate_{minutes}min_per_sec"] = None
            record[f"valid_{minutes}min"] = False
            continue

        previous_time = df.iloc[position]["created_at"]
        previous_do = df.iloc[position]["DO"]

        actual_gap = (
            start - previous_time
        ).total_seconds()

        target_gap = minutes * 60

        # Check actual lookback tolerance
        is_valid = (
            abs(actual_gap - target_gap)
            <= TOLERANCE_SECONDS
        )

        record[f"actual_lookback_{minutes}min_sec"] = actual_gap
        record[f"valid_{minutes}min"] = is_valid

        if is_valid:

            drop = previous_do - first_low_do

            drop_rate = (
                drop / actual_gap
                if actual_gap > 0
                else None
            )

            record[f"DO_{minutes}min_before"] = previous_do
            record[f"drop_{minutes}min"] = drop
            record[f"drop_rate_{minutes}min_per_sec"] = drop_rate

        else:

            record[f"DO_{minutes}min_before"] = None
            record[f"drop_{minutes}min"] = None
            record[f"drop_rate_{minutes}min_per_sec"] = None

    results.append(record)

result_df = pd.DataFrame(results)

# Save detailed episode analysis
result_df.to_csv(
    OUTPUT_DIR / "early_warning_corrected_details.csv",
    index=False
)

print("\n" + "=" * 55)
print("CORRECTED EARLY WARNING ANALYSIS")
print("=" * 55)

print("Episodes analyzed:", len(result_df))

# Window summary
summary = []

for minutes in WARNING_WINDOWS:

    valid_column = f"valid_{minutes}min"
    drop_column = f"drop_{minutes}min"
    rate_column = f"drop_rate_{minutes}min_per_sec"

    valid = result_df[
        result_df[valid_column] == True
    ].dropna(subset=[drop_column, rate_column])

    summary.append({
        "warning_window_minutes": minutes,
        "valid_episodes": len(valid),
        "excluded_episodes": len(result_df) - len(valid),
        "average_DO_drop": valid[drop_column].mean(),
        "median_DO_drop": valid[drop_column].median(),
        "maximum_DO_drop": valid[drop_column].max(),
        "average_drop_rate_per_second": valid[rate_column].mean(),
        "episodes_with_DO_decrease": (valid[drop_column] > 0).sum(),
        "episodes_with_DO_increase": (valid[drop_column] < 0).sum()
    })

summary_df = pd.DataFrame(summary)

print("\nWARNING WINDOW SUMMARY")
print(summary_df.round(4).to_string(index=False))

# Severity analysis
print("\nAVERAGE DO DROP BY SEVERITY")

for minutes in WARNING_WINDOWS:

    valid = result_df[
        result_df[f"valid_{minutes}min"] == True
    ]

    print(f"\n{minutes}-MINUTE WINDOW")

    if not valid.empty:
        print(
            valid.groupby("severity")[
                f"drop_{minutes}min"
            ].mean().round(4).to_string()
        )

# Time period analysis
print("\nAVERAGE DO DROP BY TIME PERIOD")

for minutes in WARNING_WINDOWS:

    valid = result_df[
        result_df[f"valid_{minutes}min"] == True
    ]

    print(f"\n{minutes}-MINUTE WINDOW")

    if not valid.empty:
        print(
            valid.groupby("period")[
                f"drop_{minutes}min"
            ].mean().round(4).to_string()
        )

# Save summary
summary_df.to_csv(
    OUTPUT_DIR / "early_warning_corrected_summary.csv",
    index=False
)

print("\nOUTPUT FILES")
print("1. early_warning_corrected_details.csv")
print("2. early_warning_corrected_summary.csv")

print("\nCORRECTED EARLY WARNING ANALYSIS COMPLETED")
