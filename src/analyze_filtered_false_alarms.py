
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

QUALITY_FILE = OUTPUT_DIR / "sensor_quality_flags.csv"
NON_EVENT_FILE = OUTPUT_DIR / "non_event_comparisons.csv"

THRESHOLDS = [1.0, 2.0, 3.0]

print("\nLOADING SENSOR QUALITY DATA...")

quality = pd.read_csv(QUALITY_FILE)

quality["created_at"] = pd.to_datetime(
    quality["created_at"],
    errors="coerce"
)

quality = quality.dropna(
    subset=["created_at"]
)

quality = quality.sort_values(
    "created_at"
).reset_index(drop=True)

print("Quality readings:", len(quality))

# --------------------------------------------------
# 1. QUALITY FLAG SUMMARY
# --------------------------------------------------

print("\nSENSOR QUALITY DISTRIBUTION")

print(
    quality["quality_flag"]
    .value_counts()
    .to_string()
)

# --------------------------------------------------
# 2. LOAD NON-EVENT COMPARISONS
# --------------------------------------------------

print("\nLOADING NON-EVENT COMPARISONS...")

non_event = pd.read_csv(NON_EVENT_FILE)

non_event["timestamp"] = pd.to_datetime(
    non_event["timestamp"],
    errors="coerce"
)

non_event["previous_timestamp"] = pd.to_datetime(
    non_event["previous_timestamp"],
    errors="coerce"
)

non_event = non_event.dropna(
    subset=[
        "timestamp",
        "previous_timestamp",
        "do_drop"
    ]
).copy()

non_event = non_event.sort_values(
    "timestamp"
).reset_index(drop=True)

# --------------------------------------------------
# 3. MATCH QUALITY FLAGS
# --------------------------------------------------

print("\nMATCHING QUALITY FLAGS...")

quality_lookup = quality[
    [
        "created_at",
        "quality_flag",
        "rapid_change",
        "suspected_spike",
        "persistent_low_do"
    ]
].copy()

# Match current and previous readings
current_quality = quality_lookup.rename(
    columns={
        "created_at": "timestamp",
        "quality_flag": "current_quality_flag",
        "rapid_change": "current_rapid_change",
        "suspected_spike": "current_suspected_spike",
        "persistent_low_do": "current_persistent_low_do"
    }
)

previous_quality = quality_lookup.rename(
    columns={
        "created_at": "previous_timestamp",
        "quality_flag": "previous_quality_flag",
        "rapid_change": "previous_rapid_change",
        "suspected_spike": "previous_suspected_spike",
        "persistent_low_do": "previous_persistent_low_do"
    }
)

matched = non_event.merge(
    current_quality,
    on="timestamp",
    how="left",
    validate="many_to_one"
)

matched = matched.merge(
    previous_quality,
    on="previous_timestamp",
    how="left",
    validate="many_to_one"
)

print("Total comparisons:", len(matched))

print(
    "Unmatched current readings:",
    matched["current_quality_flag"].isna().sum()
)

print(
    "Unmatched previous readings:",
    matched["previous_quality_flag"].isna().sum()
)

# --------------------------------------------------
# 4. DEFINE FILTERING LEVELS
# --------------------------------------------------

# Level 1: Exclude suspected spikes
# Level 2: Also exclude rapid-change readings
#
# Persistent low DO is not automatically excluded.
# It is a potential real event, not necessarily an anomaly.

matched["exclude_spike"] = (
    matched["current_suspected_spike"].fillna(True) |
    matched["previous_suspected_spike"].fillna(True)
)

matched["exclude_spike_and_rapid"] = (
    matched["exclude_spike"] |
    matched["current_rapid_change"].fillna(True) |
    matched["previous_rapid_change"].fillna(True)
)

# --------------------------------------------------
# 5. COMPARE FALSE WARNING SIGNALS
# --------------------------------------------------

results = []

filter_levels = {
    "No_Filter": pd.Series(
        True, index=matched.index
    ),

    "Exclude_Suspected_Spikes": (
        ~matched["exclude_spike"]
    ),

    "Exclude_Spikes_And_Rapid_Changes": (
        ~matched["exclude_spike_and_rapid"]
    )
}

print("\n" + "=" * 65)
print("FILTERED FALSE WARNING COMPARISON")
print("=" * 65)

for filter_name, keep_mask in filter_levels.items():

    filtered = matched[keep_mask].copy()

    print("\nFILTER:", filter_name)
    print("Remaining comparisons:", len(filtered))

    for threshold in THRESHOLDS:

        warning_count = (
            filtered["do_drop"] >= threshold
        ).sum()

        warning_rate = (
            warning_count / len(filtered) * 100
            if len(filtered) > 0
            else 0
        )

        results.append({
            "filter": filter_name,
            "threshold": threshold,
            "remaining_comparisons": len(filtered),
            "warning_signals": int(warning_count),
            "warning_percentage": warning_rate
        })

        print(
            f"Threshold {threshold}: "
            f"{warning_count} signals "
            f"({warning_rate:.2f}%)"
        )

# --------------------------------------------------
# 6. SAVE RESULTS
# --------------------------------------------------

summary = pd.DataFrame(results)

summary.to_csv(
    OUTPUT_DIR / "filtered_false_alarm_summary.csv",
    index=False
)

matched.to_csv(
    OUTPUT_DIR / "quality_matched_non_event_comparisons.csv",
    index=False
)

print("\nOUTPUT FILES")
print("filtered_false_alarm_summary.csv")
print("quality_matched_non_event_comparisons.csv")

print("\nFILTERED FALSE ALARM ANALYSIS COMPLETED")
