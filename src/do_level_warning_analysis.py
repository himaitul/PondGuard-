
"""
PondGuard DO-Level Warning Analysis

Analyzes warning behaviour across different DO ranges.
Only Agent-accepted readings are included.
"""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = ROOT / "outputs" / "pondguard_evaluation_segment31.csv"
RESULTS_PATH = ROOT / "outputs" / "pondguard_evaluation_results.csv"

OUTPUT_PATH = ROOT / "outputs" / "do_level_warning_analysis.csv"


# Load data
dataset = pd.read_csv(DATASET_PATH)
results = pd.read_csv(RESULTS_PATH)

dataset["created_at"] = pd.to_datetime(
    dataset["created_at"],
    errors="coerce"
)

results["created_at"] = pd.to_datetime(
    results["created_at"],
    errors="coerce"
)

# Merge sensor data with Agent evaluation
data = dataset.merge(
    results[
        [
            "created_at",
            "processing_status",
            "warning_triggered",
            "provisional",
            "agent_action"
        ]
    ],
    on="created_at",
    how="inner",
    validate="one_to_one"
)

# Keep accepted readings only
data = data[
    data["processing_status"] == "ACCEPTED"
].copy()

data["warning_triggered"] = (
    data["warning_triggered"].astype(bool)
)

data["provisional"] = (
    data["provisional"].astype(bool)
)

# Define exploratory DO ranges
bins = [
    float("-inf"),
    2.0,
    4.0,
    6.0,
    8.0,
    float("inf")
]

labels = [
    "Below 2",
    "2 to below 4",
    "4 to below 6",
    "6 to below 8",
    "8 and above"
]

data["do_range"] = pd.cut(
    data["DO"],
    bins=bins,
    labels=labels,
    right=False
)

# Aggregate warning statistics
summary = (
    data.groupby("do_range", observed=False)
    .agg(
        total_readings=("warning_triggered", "size"),
        warning_readings=("warning_triggered", "sum"),
        provisional_warnings=("provisional", "sum")
    )
    .reset_index()
)

summary["confirmed_warnings"] = (
    summary["warning_readings"]
    - summary["provisional_warnings"]
)

summary["warning_rate_percent"] = (
    summary["warning_readings"]
    / summary["total_readings"]
    * 100
)

summary["confirmed_warning_rate_percent"] = (
    summary["confirmed_warnings"]
    / summary["total_readings"]
    * 100
)

summary["provisional_warning_rate_percent"] = (
    summary["provisional_warnings"]
    / summary["total_readings"]
    * 100
)

# Display results
print("\n========== DO-LEVEL WARNING ANALYSIS ==========")

print("Total raw readings:", len(dataset))
print("Accepted readings:", len(data))
print(
    "Rejected readings:",
    len(results) - len(data)
)

print("\n========== WARNING STATISTICS ==========")

print(
    summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.2f}"
    )
)

# Save
summary.to_csv(
    OUTPUT_PATH,
    index=False
)

print("\nOutput saved:", OUTPUT_PATH)
print("\nPASS: DO-level warning analysis completed")
