
"""
PondGuard Warning Trigger Analysis

Examines DO changes associated with Agent warnings.
Only accepted readings are included.
"""

from pathlib import Path

import pandas as pd


# --------------------------------------------------
# PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    ROOT / "outputs" / "pondguard_evaluation_segment31.csv"
)

RESULTS_PATH = (
    ROOT / "outputs" / "pondguard_evaluation_results.csv"
)

OUTPUT_PATH = (
    ROOT / "outputs" / "warning_trigger_analysis.csv"
)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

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


# --------------------------------------------------
# MERGE DATA
# --------------------------------------------------

data = dataset.merge(
    results[
        [
            "created_at",
            "processing_status",
            "warning_triggered",
            "provisional",
            "warning_state",
            "current_do"
        ]
    ],
    on="created_at",
    how="inner",
    validate="one_to_one"
)


# --------------------------------------------------
# ACCEPTED READINGS ONLY
# --------------------------------------------------

data = data[
    data["processing_status"] == "ACCEPTED"
].copy()

data["warning_triggered"] = (
    data["warning_triggered"].astype(bool)
)

data["provisional"] = (
    data["provisional"].astype(bool)
)


# --------------------------------------------------
# CALCULATE DO DROP
# --------------------------------------------------

# Dataset column is named previous_DO.
# Current DO comes from the Agent evaluation results.

data["do_drop"] = (
    data["previous_DO"] - data["current_do"]
)


# --------------------------------------------------
# CLASSIFY WARNING CATEGORY
# --------------------------------------------------

data["warning_category"] = "NO_WARNING"

data.loc[
    data["warning_triggered"] & ~data["provisional"],
    "warning_category"
] = "CONFIRMED_WARNING"

data.loc[
    data["warning_triggered"] & data["provisional"],
    "warning_category"
] = "PROVISIONAL_WARNING"


# --------------------------------------------------
# CATEGORY COUNTS
# --------------------------------------------------

print("\n========== WARNING TRIGGER ANALYSIS ==========")

print("Accepted readings:", len(data))

print("\n========== CATEGORY COUNTS ==========")

print(
    data["warning_category"]
    .value_counts()
    .to_string()
)


# --------------------------------------------------
# DO DROP STATISTICS
# --------------------------------------------------

print("\n========== DO DROP STATISTICS ==========")

summary = (
    data.groupby("warning_category", observed=True)
    .agg(
        reading_count=("do_drop", "count"),
        mean_do_drop=("do_drop", "mean"),
        median_do_drop=("do_drop", "median"),
        minimum_do_drop=("do_drop", "min"),
        maximum_do_drop=("do_drop", "max")
    )
    .reset_index()
)

print(
    summary.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}"
    )
)


# --------------------------------------------------
# WARNING THRESHOLD CHECK
# --------------------------------------------------

print("\n========== WARNING THRESHOLD CHECK ==========")

for category in [
    "CONFIRMED_WARNING",
    "PROVISIONAL_WARNING",
    "NO_WARNING"
]:

    subset = data[
        data["warning_category"] == category
    ]

    if len(subset) == 0:
        continue

    print(f"\n{category}")

    print(
        "DO drop >= 1:",
        int((subset["do_drop"] >= 1.0).sum())
    )

    print(
        "DO drop < 1:",
        int((subset["do_drop"] < 1.0).sum())
    )


# --------------------------------------------------
# SAVE OUTPUT
# --------------------------------------------------

data.to_csv(
    OUTPUT_PATH,
    index=False
)

print("\nOutput saved:", OUTPUT_PATH)

print("\nPASS: Warning trigger analysis completed")
