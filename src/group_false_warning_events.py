
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "outputs" /
    "non_event_comparisons.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs"

THRESHOLDS = [1.0, 2.0, 3.0]
MAX_EVENT_GAP = 60
MAX_MONITORING_GAP = 300

print("\nLOADING NON-EVENT COMPARISONS...")

df = pd.read_csv(INPUT_FILE)

df["timestamp"] = pd.to_datetime(
    df["timestamp"], errors="coerce"
)

df["do_drop"] = pd.to_numeric(
    df["do_drop"], errors="coerce"
)

df = (
    df.dropna(subset=["timestamp", "do_drop"])
    .sort_values("timestamp")
    .reset_index(drop=True)
)

# Active monitoring duration
time_gaps = (
    df["timestamp"].diff().dt.total_seconds()
)

active_seconds = time_gaps[
    (time_gaps > 0) &
    (time_gaps <= MAX_MONITORING_GAP)
].sum()

active_hours = active_seconds / 3600

print(f"Active monitoring hours: {active_hours:.2f}")

if active_hours <= 0:
    raise ValueError("Invalid monitoring duration")

all_summaries = []
all_details = []

for threshold in THRESHOLDS:

    print("\n" + "=" * 55)
    print(f"THRESHOLD: {threshold}")
    print("=" * 55)

    # Keep every comparison, including non-warning rows
    df["warning"] = df["do_drop"] >= threshold

    events = []
    current_event = []

    for i in range(len(df)):

        row = df.iloc[i]

        if not row["warning"]:

            if current_event:
                events.append(current_event)
                current_event = []

            continue

        if current_event:

            previous_time = current_event[-1]["timestamp"]

            gap = (
                row["timestamp"] - previous_time
            ).total_seconds()

            if gap > MAX_EVENT_GAP:
                events.append(current_event)
                current_event = []

        current_event.append(row)

    if current_event:
        events.append(current_event)

    event_rows = []

    for event_id, event in enumerate(events, start=1):

        event_df = pd.DataFrame(event)

        start = event_df["timestamp"].iloc[0]
        end = event_df["timestamp"].iloc[-1]

        duration = (end - start).total_seconds()

        event_rows.append({
            "threshold": threshold,
            "event_id": event_id,
            "start_time": start,
            "end_time": end,
            "duration_seconds": duration,
            "warning_signals": len(event_df),
            "maximum_do_drop": event_df["do_drop"].max(),
            "average_do_drop": event_df["do_drop"].mean()
        })

    details = pd.DataFrame(event_rows)

    event_count = len(details)

    signal_count = int(df["warning"].sum())

    events_per_hour = event_count / active_hours

    if event_count:

        avg_duration = details["duration_seconds"].mean()
        median_duration = details["duration_seconds"].median()
        longest_duration = details["duration_seconds"].max()
        avg_signals = details["warning_signals"].mean()

    else:
        avg_duration = 0
        median_duration = 0
        longest_duration = 0
        avg_signals = 0

    print("Warning signals:", signal_count)
    print("Separate warning events:", event_count)
    print(f"Events per hour: {events_per_hour:.2f}")
    print(f"Average duration: {avg_duration:.2f} seconds")
    print(f"Median duration: {median_duration:.2f} seconds")
    print(f"Longest duration: {longest_duration:.2f} seconds")
    print(f"Average signals per event: {avg_signals:.2f}")

    all_summaries.append({
        "threshold": threshold,
        "warning_signals": signal_count,
        "separate_warning_events": event_count,
        "active_monitoring_hours": active_hours,
        "events_per_hour": events_per_hour,
        "average_duration_seconds": avg_duration,
        "median_duration_seconds": median_duration,
        "longest_duration_seconds": longest_duration,
        "average_signals_per_event": avg_signals
    })

    if not details.empty:
        all_details.append(details)

# Save results
OUTPUT_DIR.mkdir(exist_ok=True)

summary = pd.DataFrame(all_summaries)

summary.to_csv(
    OUTPUT_DIR / "false_warning_event_summary.csv",
    index=False
)

if all_details:

    pd.concat(
        all_details,
        ignore_index=True
    ).to_csv(
        OUTPUT_DIR / "false_warning_event_details.csv",
        index=False
    )

print("\nFINAL CORRECTED SUMMARY")
print(summary.round(3).to_string(index=False))

print("\nCORRECTED WARNING EVENT GROUPING COMPLETED")
