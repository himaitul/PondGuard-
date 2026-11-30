
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

warnings = pd.read_csv(
    OUTPUT_DIR / "dataset_warning_policy_results.csv"
)

episodes = pd.read_csv(
    OUTPUT_DIR / "gap_validated_low_do_episodes.csv"
)

warnings["timestamp"] = pd.to_datetime(
    warnings["timestamp"], errors="coerce"
)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"], errors="coerce"
)

results = []

for _, episode in episodes.iterrows():

    start = episode["start_time"]
    window_start = start - pd.Timedelta(minutes=2)

    window = warnings[
        (warnings["timestamp"] >= window_start)
        & (warnings["timestamp"] < start)
        & (warnings["warning_triggered"] == True)
    ].sort_values("timestamp")

    confirmed = window[
        window["warning_state"] == "CONFIRMED_WARNING"
    ]

    provisional = window[
        window["warning_state"] == "PROVISIONAL_WARNING"
    ]

    if window.empty:
        first_type = "NO_WARNING"
        first_time = pd.NaT
        lead_time = None
    else:
        first = window.iloc[0]
        first_type = first["warning_state"]
        first_time = first["timestamp"]

        lead_time = (
            start - first_time
        ).total_seconds()

    if not confirmed.empty and not provisional.empty:
        category = "BOTH"
    elif not confirmed.empty:
        category = "CONFIRMED_ONLY"
    elif not provisional.empty:
        category = "PROVISIONAL_ONLY"
    else:
        category = "NO_WARNING"

    results.append({
        "episode_start": start,
        "severity": episode["severity"],
        "warning_category": category,
        "first_warning_type": first_type,
        "first_warning_time": first_time,
        "first_warning_lead_seconds": lead_time,
        "confirmed_count": len(confirmed),
        "provisional_count": len(provisional),
        "total_warning_count": len(window)
    })

result = pd.DataFrame(results)

print("\n==============================================")
print("WARNING TYPE AND LEAD-TIME ANALYSIS")
print("==============================================")

print("\nWARNING CATEGORY DISTRIBUTION")
print(result["warning_category"].value_counts())

print("\nFIRST WARNING TYPE")
print(result["first_warning_type"].value_counts())

print("\nLEAD-TIME STATISTICS (SECONDS)")
print(
    result["first_warning_lead_seconds"]
    .dropna()
    .describe()
    .round(2)
)

print("\nLEAD TIME BY FIRST WARNING TYPE")

print(
    result.groupby("first_warning_type")[
        "first_warning_lead_seconds"
    ].agg(["count", "mean", "median", "min", "max"]).round(2)
)

print("\nSEVERITY-WISE WARNING CATEGORY")

print(
    pd.crosstab(
        result["severity"],
        result["warning_category"]
    )
)

output_path = (
    OUTPUT_DIR / "policy_warning_timing_analysis.csv"
)

result.to_csv(output_path, index=False)

print("\nSaved:", output_path)
print("ANALYSIS COMPLETED")
