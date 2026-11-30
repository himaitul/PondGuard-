
"""
Investigate previous sensor flags for unflagged provisional warnings.
"""

from pathlib import Path
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = ROOT / "outputs" / "pondguard_evaluation_segment31.csv"
RESULTS_PATH = ROOT / "outputs" / "pondguard_evaluation_results.csv"
OUTPUT_PATH = ROOT / "outputs" / "unflagged_provisional_previous_flags.csv"


def to_bool(value):
    return (
        str(value).strip().lower()
        in ["true", "1", "yes"]
    )


# Load files
dataset = pd.read_csv(DATASET_PATH)
results = pd.read_csv(RESULTS_PATH)

dataset["created_at"] = pd.to_datetime(dataset["created_at"])
results["created_at"] = pd.to_datetime(results["created_at"])

# Preserve chronological order
dataset = dataset.sort_values("created_at").reset_index(drop=True)

# Calculate previous sensor flags from the preceding dataset row
dataset["previous_rapid_change"] = (
    dataset["rapid_change"].shift(1).apply(to_bool)
)

dataset["previous_suspected_spike"] = (
    dataset["suspected_spike"].shift(1).apply(to_bool)
)

# Merge evaluation results
data = dataset.merge(
    results[
        [
            "created_at",
            "processing_status",
            "warning_triggered",
            "provisional"
        ]
    ],
    on="created_at",
    how="inner",
    validate="one_to_one"
)

for column in [
    "rapid_change",
    "suspected_spike",
    "previous_rapid_change",
    "previous_suspected_spike",
    "warning_triggered",
    "provisional"
]:
    data[column] = data[column].apply(to_bool)

# Select provisional warnings with no current flags
target = data[
    (data["processing_status"] == "ACCEPTED")
    & data["warning_triggered"]
    & data["provisional"]
    & ~data["rapid_change"]
    & ~data["suspected_spike"]
].copy()

print("\n========== PREVIOUS FLAG INVESTIGATION ==========")

print("Target readings:", len(target))

print("\nPREVIOUS RAPID CHANGE:")
print(int(target["previous_rapid_change"].sum()))

print("\nPREVIOUS SUSPECTED SPIKE:")
print(int(target["previous_suspected_spike"].sum()))

print("\nPREVIOUS FLAG COMBINATIONS:")

target["previous_flag_combination"] = "NO_PREVIOUS_FLAG"

target.loc[
    target["previous_rapid_change"]
    & ~target["previous_suspected_spike"],
    "previous_flag_combination"
] = "PREVIOUS_RAPID_CHANGE_ONLY"

target.loc[
    ~target["previous_rapid_change"]
    & target["previous_suspected_spike"],
    "previous_flag_combination"
] = "PREVIOUS_SPIKE_ONLY"

target.loc[
    target["previous_rapid_change"]
    & target["previous_suspected_spike"],
    "previous_flag_combination"
] = "BOTH_PREVIOUS_FLAGS"

print(
    target["previous_flag_combination"]
    .value_counts()
    .to_string()
)

print("\nFIRST 15 RECORDS:")

columns = [
    "created_at",
    "rapid_change",
    "suspected_spike",
    "previous_rapid_change",
    "previous_suspected_spike",
    "previous_flag_combination"
]

print(target[columns].head(15).to_string(index=False))

target.to_csv(OUTPUT_PATH, index=False)

print("\nSaved:", OUTPUT_PATH)
print("\nPASS: Previous flag investigation completed")
