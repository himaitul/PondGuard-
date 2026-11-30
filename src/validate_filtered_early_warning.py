
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

EVENT_FILE = OUTPUT_DIR / "early_warning_corrected_details.csv"
QUALITY_FILE = OUTPUT_DIR / "sensor_quality_flags.csv"

print("\nLOADING FILES...")

events = pd.read_csv(EVENT_FILE)
quality = pd.read_csv(QUALITY_FILE)

# Convert timestamps
events["start_time"] = pd.to_datetime(events["start_time"])
quality["created_at"] = pd.to_datetime(quality["created_at"])

quality = quality.sort_values("created_at").copy()

# Prepare event start readings
start_readings = events[["episode_number", "start_time"]].copy()
start_readings["match_time"] = start_readings["start_time"]
start_readings["reading_type"] = "event_start"

# Prepare 2-minute-before readings
previous_readings = events[
    ["episode_number", "start_time", "actual_lookback_2min_sec"]
].copy()

previous_readings["match_time"] = (
    previous_readings["start_time"]
    - pd.to_timedelta(
        previous_readings["actual_lookback_2min_sec"],
        unit="s"
    )
)

previous_readings["reading_type"] = "previous"

# Combine both reading targets
targets = pd.concat(
    [
        start_readings[
            ["episode_number", "match_time", "reading_type"]
        ],
        previous_readings[
            ["episode_number", "match_time", "reading_type"]
        ],
    ],
    ignore_index=True
)

targets = targets.sort_values("match_time")

# Match each target with the nearest sensor quality record
quality_columns = [
    "created_at",
    "quality_flag",
    "rapid_change",
    "suspected_spike"
]

matched = pd.merge_asof(
    targets,
    quality[quality_columns].sort_values("created_at"),
    left_on="match_time",
    right_on="created_at",
    direction="nearest",
    tolerance=pd.Timedelta(seconds=2)
)

matched["match_difference_sec"] = (
    matched["created_at"] - matched["match_time"]
).dt.total_seconds().abs()

# Separate start and previous reading flags
start_flags = matched[
    matched["reading_type"] == "event_start"
].copy()

previous_flags = matched[
    matched["reading_type"] == "previous"
].copy()

start_flags = start_flags.rename(
    columns={
        "quality_flag": "start_quality_flag",
        "rapid_change": "start_rapid_change",
        "suspected_spike": "start_suspected_spike",
        "created_at": "start_matched_time",
    }
)

previous_flags = previous_flags.rename(
    columns={
        "quality_flag": "previous_quality_flag",
        "rapid_change": "previous_rapid_change",
        "suspected_spike": "previous_suspected_spike",
        "created_at": "previous_matched_time",
    }
)

# Combine quality flags with event details
result = events.merge(
    start_flags[
        [
            "episode_number",
            "start_quality_flag",
            "start_rapid_change",
            "start_suspected_spike",
            "start_matched_time",
            "match_difference_sec",
        ]
    ],
    on="episode_number",
    how="left"
)

result = result.merge(
    previous_flags[
        [
            "episode_number",
            "previous_quality_flag",
            "previous_rapid_change",
            "previous_suspected_spike",
            "previous_matched_time",
            "match_difference_sec",
        ]
    ],
    on="episode_number",
    how="left",
    suffixes=("_start", "_previous")
)

# Check missing flags safely
flag_columns = [
    "start_rapid_change",
    "start_suspected_spike",
    "previous_rapid_change",
    "previous_suspected_spike",
]

for column in flag_columns:
    result[column] = result[column].fillna(False).astype(bool)

# An episode is excluded if either matched reading has the flag
result["exclude_spike"] = (
    result["start_suspected_spike"]
    | result["previous_suspected_spike"]
)

result["exclude_spike_rapid"] = (
    result["exclude_spike"]
    | result["start_rapid_change"]
    | result["previous_rapid_change"]
)

# Save episode-level matching and filtering details
result.to_csv(
    OUTPUT_DIR / "filtered_early_warning_episode_details.csv",
    index=False
)

print("\n==============================================")
print("QUALITY FLAG MATCHING")
print("==============================================")

print("Total episodes:", len(result))
print("Valid 2-minute comparisons:", result["valid_2min"].sum())

print(
    "Start readings matched:",
    result["start_quality_flag"].notna().sum()
)

print(
    "Previous readings matched:",
    result["previous_quality_flag"].notna().sum()
)

print("\nFILTER EXCLUSIONS")

print(
    "Excluded by spike filter:",
    result.loc[result["valid_2min"], "exclude_spike"].sum()
)

print(
    "Excluded by spike + rapid filter:",
    result.loc[result["valid_2min"], "exclude_spike_rapid"].sum()
)

# Compare detection at different thresholds
thresholds = [1, 2, 3]

methods = {
    "Original": None,
    "Spike_Filter": "exclude_spike",
    "Spike_Rapid_Filter": "exclude_spike_rapid",
}

summary = []

print("\n==============================================")
print("FILTERED EARLY WARNING RESULTS")
print("==============================================")

for method, filter_column in methods.items():

    for threshold in thresholds:

        eligible = result[result["valid_2min"]].copy()

        if filter_column is not None:
            eligible = eligible[
                ~eligible[filter_column]
            ]

        detected = eligible[
            eligible["drop_2min"] >= threshold
        ]

        total_valid = int(result["valid_2min"].sum())
        eligible_count = len(eligible)
        excluded_count = total_valid - eligible_count
        detected_count = len(detected)

        detection_rate = (
            detected_count / eligible_count * 100
            if eligible_count > 0 else 0
        )

        coverage = (
            eligible_count / total_valid * 100
            if total_valid > 0 else 0
        )

        all_episode_detection = (
            detected_count / len(result) * 100
            if len(result) > 0 else 0
        )

        summary.append({
            "method": method,
            "threshold": threshold,
            "total_episodes": len(result),
            "valid_comparisons": total_valid,
            "excluded": excluded_count,
            "eligible": eligible_count,
            "detected": detected_count,
            "detection_rate_percent": round(detection_rate, 2),
            "coverage_percent": round(coverage, 2),
            "detected_all_144_percent": round(
                all_episode_detection, 2
            ),
        })

        print(f"\nMETHOD: {method}")
        print(f"Threshold: {threshold}")
        print(f"Eligible episodes: {eligible_count}")
        print(f"Excluded episodes: {excluded_count}")
        print(f"Detected: {detected_count}")
        print(f"Detection rate: {detection_rate:.2f}%")
        print(f"Coverage: {coverage:.2f}%")
        print(f"Detected out of all 144: {all_episode_detection:.2f}%")

summary_df = pd.DataFrame(summary)

summary_df.to_csv(
    OUTPUT_DIR / "filtered_early_warning_summary.csv",
    index=False
)

print("\n==============================================")
print("FINAL COMPARISON TABLE")
print("==============================================")

print(summary_df.to_string(index=False))

print("\nFILES SAVED:")
print("- filtered_early_warning_episode_details.csv")
print("- filtered_early_warning_summary.csv")

print("\nVALIDATION COMPLETED")
