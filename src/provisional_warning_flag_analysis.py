
"""
PondGuard Provisional Warning Flag Analysis

Examines rapid-change and suspected-spike flags
associated with confirmed and provisional warnings.
"""

from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = ROOT / "outputs" / "pondguard_evaluation_segment31.csv"
RESULTS_PATH = ROOT / "outputs" / "pondguard_evaluation_results.csv"
OUTPUT_PATH = ROOT / "outputs" / "provisional_warning_flag_analysis.csv"


# --------------------------------------------------
# BOOLEAN CONVERSION
# --------------------------------------------------

def to_bool(series):

    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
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
# MERGE
# --------------------------------------------------

data = dataset.merge(
    results[
        [
            "created_at",
            "processing_status",
            "warning_triggered",
            "provisional",
            "warning_state"
        ]
    ],
    on="created_at",
    how="inner",
    validate="one_to_one"
)


# --------------------------------------------------
# ACCEPTED READINGS
# --------------------------------------------------

data = data[
    data["processing_status"] == "ACCEPTED"
].copy()


# Convert flags to Boolean values
for column in [
    "rapid_change",
    "suspected_spike",
    "warning_triggered",
    "provisional"
]:
    data[column] = to_bool(data[column])


# --------------------------------------------------
# FLAG COMBINATIONS
# --------------------------------------------------

data["flag_combination"] = "NO_FLAG"

data.loc[
    data["rapid_change"] & ~data["suspected_spike"],
    "flag_combination"
] = "RAPID_CHANGE_ONLY"

data.loc[
    ~data["rapid_change"] & data["suspected_spike"],
    "flag_combination"
] = "SUSPECTED_SPIKE_ONLY"

data.loc[
    data["rapid_change"] & data["suspected_spike"],
    "flag_combination"
] = "BOTH_FLAGS"


# --------------------------------------------------
# WARNING CATEGORY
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
# FLAG COMBINATION COUNTS
# --------------------------------------------------

print("\n========== FLAG COMBINATION COUNTS ==========")

print(
    data["flag_combination"]
    .value_counts()
    .to_string()
)


# --------------------------------------------------
# WARNING CATEGORY VS FLAGS
# --------------------------------------------------

print("\n========== WARNING CATEGORY VS SENSOR FLAGS ==========")

table = pd.crosstab(
    data["warning_category"],
    data["flag_combination"]
)

print(table.to_string())


# --------------------------------------------------
# PROVISIONAL WARNING ANALYSIS
# --------------------------------------------------

provisional_data = data[
    data["warning_category"] == "PROVISIONAL_WARNING"
]

print("\n========== PROVISIONAL WARNING FLAG ANALYSIS ==========")

print(
    "Total provisional warnings:",
    len(provisional_data)
)

print("\nFlag counts:")

for flag in ["rapid_change", "suspected_spike"]:

    count = int(provisional_data[flag].sum())

    percentage = (
        count / len(provisional_data) * 100
        if len(provisional_data) > 0
        else 0
    )

    print(
        f"{flag}: {count} ({percentage:.2f}%)"
    )


# --------------------------------------------------
# SAVE
# --------------------------------------------------

data.to_csv(OUTPUT_PATH, index=False)

print("\nOutput saved:", OUTPUT_PATH)
print("\nPASS: Provisional warning flag analysis completed")
