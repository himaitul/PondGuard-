
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

raw_path = BASE_DIR / "datasets" / "IoTPond3.csv"
episode_path = BASE_DIR / "outputs" / "gap_validated_low_do_episodes.csv"

raw = pd.read_csv(raw_path)
episodes = pd.read_csv(episode_path)

# Prepare timestamps
raw["timestamp"] = pd.to_datetime(
    raw["created_at"].str.replace(" CET", "", regex=False),
    errors="coerce"
)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"], errors="coerce"
)

raw = raw.dropna(subset=["timestamp"])
raw = raw.sort_values("timestamp").reset_index(drop=True)

do_column = "Dissolved Oxygen(g/ml)"

# Calculate consecutive-reading DO drops
raw["previous_timestamp"] = raw["timestamp"].shift(1)
raw["previous_DO"] = raw[do_column].shift(1)

raw["gap_seconds"] = (
    raw["timestamp"] - raw["previous_timestamp"]
).dt.total_seconds()

raw["do_drop"] = raw["previous_DO"] - raw[do_column]

# Only use comparisons with valid time gaps
raw["valid_comparison"] = (
    raw["gap_seconds"].gt(0) &
    raw["gap_seconds"].le(60)
)

thresholds = [1, 2, 3]
persistence_levels = [1, 2, 3, 5]

all_results = []

print("\n==============================================")
print("EVENT WARNING PERSISTENCE VALIDATION")
print("==============================================")

for threshold in thresholds:

    print(f"\nTHRESHOLD >= {threshold}")

    episode_results = []

    for index, episode in episodes.iterrows():

        start = episode["start_time"]
        window_start = start - pd.Timedelta(minutes=2)

        # Only readings before the episode starts
        window = raw[
            (raw["timestamp"] >= window_start) &
            (raw["timestamp"] < start)
        ].copy()

        window["warning"] = (
            window["valid_comparison"] &
            (window["do_drop"] >= threshold)
        )

        # Count consecutive warning signals.
        # A non-warning or invalid time gap resets the sequence.
        max_run = 0
        current_run = 0

        for warning in window["warning"]:

            if warning:
                current_run += 1
                max_run = max(max_run, current_run)
            else:
                current_run = 0

        episode_results.append({
            "episode_number": index + 1,
            "start_time": start,
            "severity": episode["severity"],
            "period": episode["period"],
            "minimum_DO": episode["minimum_DO"],
            "warning_signals": int(window["warning"].sum()),
            "maximum_consecutive_warnings": max_run
        })

    result_df = pd.DataFrame(episode_results)

    # Save episode-level details
    output_path = (
        BASE_DIR / "outputs" /
        f"event_warning_details_threshold_{threshold}.csv"
    )

    result_df.to_csv(output_path, index=False)

    for required in persistence_levels:

        detected = (
            result_df["maximum_consecutive_warnings"] >= required
        ).sum()

        row = {
            "threshold": threshold,
            "minimum_consecutive": required,
            "total_episodes": len(result_df),
            "detected_episodes": int(detected),
            "not_detected": int(len(result_df) - detected),
            "detection_percentage": round(
                detected / len(result_df) * 100, 2
            )
        }

        all_results.append(row)

        print(
            f"Minimum consecutive warnings: {required} | "
            f"Detected: {detected}/{len(result_df)} | "
            f"Detection: {row['detection_percentage']}%"
        )

summary = pd.DataFrame(all_results)

summary_path = (
    BASE_DIR / "outputs" /
    "event_warning_persistence_summary.csv"
)

summary.to_csv(summary_path, index=False)

print("\n==============================================")
print("FINAL EVENT PERSISTENCE SUMMARY")
print("==============================================")

print(summary.to_string(index=False))

print("\nSaved:", summary_path)
print("ANALYSIS COMPLETED")
