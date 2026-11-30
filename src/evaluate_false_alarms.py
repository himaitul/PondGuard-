
from pathlib import Path
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

DO_THRESHOLD = 2.0
MIN_CONSECUTIVE = 5
MAX_GAP_SECONDS = 60

WINDOW_SECONDS = 120
TOLERANCE_SECONDS = 30

WARNING_THRESHOLDS = [1.0, 2.0, 3.0]

print("\nLOADING POND3 SENSOR DATA...")

df = pd.read_csv(INPUT_FILE)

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

# --------------------------------------------------
# 1. REBUILD PERSISTENT LOW-DO EPISODES
# --------------------------------------------------

print("\nREBUILDING LOW-DO EPISODES...")

low = df["DO"] < DO_THRESHOLD

episodes = []
current_indices = []

for i in range(len(df)):

    if not low.iloc[i]:
        if len(current_indices) >= MIN_CONSECUTIVE:
            episodes.append(current_indices)
        current_indices = []
        continue

    if current_indices:
        previous_time = df.loc[
            current_indices[-1], "created_at"
        ]

        current_time = df.loc[i, "created_at"]

        gap = (
            current_time - previous_time
        ).total_seconds()

        if gap > MAX_GAP_SECONDS:
            if len(current_indices) >= MIN_CONSECUTIVE:
                episodes.append(current_indices)

            current_indices = []

    current_indices.append(i)

if len(current_indices) >= MIN_CONSECUTIVE:
    episodes.append(current_indices)

episode_intervals = []

for indices in episodes:
    episode_intervals.append((
        df.loc[indices[0], "created_at"],
        df.loc[indices[-1], "created_at"]
    ))

print("Persistent episodes:", len(episode_intervals))

# --------------------------------------------------
# 2. CREATE EVENT-EXCLUSION WINDOWS
# --------------------------------------------------

# Exclude:
# - Two minutes before each event
# - The full duration of each event
#
# This prevents event-related comparisons from
# being incorrectly counted as false alarms.

excluded_intervals = []

for start, end in episode_intervals:

    exclusion_start = (
        start - pd.Timedelta(seconds=WINDOW_SECONDS)
    )

    excluded_intervals.append(
        (exclusion_start, end)
    )

# --------------------------------------------------
# 3. CREATE VALID TWO-MINUTE COMPARISONS
# --------------------------------------------------

print("\nBUILDING NON-EVENT COMPARISONS...")

timestamps = df["created_at"]
do_values = df["DO"]

comparison_rows = []

for i in range(len(df)):

    current_time = timestamps.iloc[i]

    target_time = (
        current_time -
        pd.Timedelta(seconds=WINDOW_SECONDS)
    )

    # Find the nearest previous reading
    position = timestamps.searchsorted(
        target_time,
        side="right"
    ) - 1

    if position < 0:
        continue

    previous_time = timestamps.iloc[position]

    actual_gap = (
        current_time - previous_time
    ).total_seconds()

    if abs(actual_gap - WINDOW_SECONDS) > TOLERANCE_SECONDS:
        continue

    previous_do = do_values.iloc[position]
    current_do = do_values.iloc[i]

    # Exclude comparisons involving event windows
    is_event_related = False

    for start, end in excluded_intervals:

        if (
            start <= current_time <= end
            or start <= previous_time <= end
        ):
            is_event_related = True
            break

    if is_event_related:
        continue

    drop = previous_do - current_do

    comparison_rows.append({
        "timestamp": current_time,
        "previous_timestamp": previous_time,
        "actual_gap_seconds": actual_gap,
        "previous_do": previous_do,
        "current_do": current_do,
        "do_drop": drop
    })

non_event_df = pd.DataFrame(comparison_rows)

print("Valid non-event comparisons:", len(non_event_df))

if non_event_df.empty:
    raise ValueError(
        "No valid non-event comparisons found."
    )

# --------------------------------------------------
# 4. FALSE ALARM ANALYSIS
# --------------------------------------------------

print("\n" + "=" * 60)
print("FALSE ALARM ANALYSIS")
print("=" * 60)

results = []

for threshold in WARNING_THRESHOLDS:

    false_alarms = non_event_df[
        non_event_df["do_drop"] >= threshold
    ]

    count = len(false_alarms)

    rate = (
        count / len(non_event_df) * 100
    )

    results.append({
        "threshold": threshold,
        "non_event_comparisons": len(non_event_df),
        "false_alarm_count": count,
        "false_alarm_percentage": rate
    })

    print(f"\nDO DROP >= {threshold}")

    print("False alarms:", count)

    print(
        "False alarm percentage:",
        f"{rate:.2f}%"
    )

summary = pd.DataFrame(results)

# --------------------------------------------------
# 5. SAVE RESULTS
# --------------------------------------------------

OUTPUT_DIR.mkdir(exist_ok=True)

summary.to_csv(
    OUTPUT_DIR / "false_alarm_summary.csv",
    index=False
)

non_event_df.to_csv(
    OUTPUT_DIR / "non_event_comparisons.csv",
    index=False
)

print("\nOUTPUT FILES")
print("false_alarm_summary.csv")
print("non_event_comparisons.csv")

print("\nFALSE ALARM ANALYSIS COMPLETED")
