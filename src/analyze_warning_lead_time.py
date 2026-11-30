
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

raw_path = BASE_DIR / "datasets" / "IoTPond3.csv"
episode_path = BASE_DIR / "outputs" / "gap_validated_low_do_episodes.csv"

raw = pd.read_csv(raw_path)
episodes = pd.read_csv(episode_path)

# Parse timestamps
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

# Calculate DO drop between consecutive readings
raw["previous_timestamp"] = raw["timestamp"].shift(1)
raw["previous_DO"] = raw[do_column].shift(1)

raw["gap_seconds"] = (
    raw["timestamp"] - raw["previous_timestamp"]
).dt.total_seconds()

raw["do_drop"] = raw["previous_DO"] - raw[do_column]

raw["valid_comparison"] = (
    raw["gap_seconds"].gt(0) &
    raw["gap_seconds"].le(60)
)

thresholds = [1, 2, 3]
all_results = []

print("\n==============================================")
print("WARNING LEAD-TIME ANALYSIS")
print("==============================================")

for threshold in thresholds:

    episode_results = []

    for index, episode in episodes.iterrows():

        start = episode["start_time"]
        window_start = start - pd.Timedelta(minutes=2)

        # Select valid warning signals before episode start
        window = raw[
            (raw["timestamp"] >= window_start) &
            (raw["timestamp"] < start) &
            (raw["valid_comparison"]) &
            (raw["do_drop"] >= threshold)
        ].copy()

        if len(window) > 0:

            # First warning in the 2-minute window
            first_warning = window.iloc[0]

            lead_time = (
                start - first_warning["timestamp"]
            ).total_seconds()

            warning_count = len(window)

            last_warning_time = window.iloc[-1]["timestamp"]

        else:

            first_warning = None
            lead_time = None
            warning_count = 0
            last_warning_time = None

        episode_results.append({
            "episode_number": index + 1,
            "start_time": start,
            "severity": episode["severity"],
            "period": episode["period"],
            "minimum_DO": episode["minimum_DO"],
            "warning_count": warning_count,
            "first_warning_time": (
                first_warning["timestamp"]
                if first_warning is not None else None
            ),
            "first_warning_DO_drop": (
                first_warning["do_drop"]
                if first_warning is not None else None
            ),
            "last_warning_time": last_warning_time,
            "lead_time_seconds": lead_time
        })

    result_df = pd.DataFrame(episode_results)

    output_path = (
        BASE_DIR / "outputs" /
        f"warning_lead_time_threshold_{threshold}.csv"
    )

    result_df.to_csv(output_path, index=False)

    detected = result_df.dropna(subset=["lead_time_seconds"])

    print("\n----------------------------------------------")
    print(f"THRESHOLD >= {threshold}")
    print("----------------------------------------------")

    print("Total episodes:", len(result_df))
    print("Episodes with warning:", len(detected))
    print("Episodes without warning:", len(result_df) - len(detected))

    if len(detected) > 0:

        print("\nLEAD TIME STATISTICS (seconds)")
        print(detected["lead_time_seconds"].describe().round(2))

        print("\nLEAD TIME DISTRIBUTION")

        bins = [0, 10, 30, 60, 90, 120]

        labels = [
            "0-10 sec",
            "10-30 sec",
            "30-60 sec",
            "60-90 sec",
            "90-120 sec"
        ]

        distribution = pd.cut(
            detected["lead_time_seconds"],
            bins=bins,
            labels=labels,
            include_lowest=True
        ).value_counts().reindex(labels, fill_value=0)

        print(distribution.to_string())

        print("\nSEVERITY-WISE LEAD TIME")

        severity_summary = (
            detected.groupby("severity", observed=True)
            ["lead_time_seconds"]
            .agg(["count", "mean", "median", "min", "max"])
            .round(2)
        )

        print(severity_summary.to_string())

    all_results.append(result_df)

# Save combined details
combined = pd.concat(all_results, ignore_index=True)

combined_path = (
    BASE_DIR / "outputs" /
    "warning_lead_time_all_thresholds.csv"
)

combined.to_csv(combined_path, index=False)

print("\n==============================================")
print("ANALYSIS COMPLETED")
print("Saved:", combined_path)
