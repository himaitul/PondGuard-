
from pathlib import Path
import pandas as pd

from warning_policy import (
    SensorReading,
    evaluate_warning,
    check_persistent_low_do,
    WarningState
)


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "datasets" / "IoTPond3.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)

print("LOADING POND3 DATASET...")

df = pd.read_csv(DATA_PATH)

df["timestamp"] = pd.to_datetime(
    df["created_at"].str.replace(" CET", "", regex=False),
    errors="coerce"
)

df["DO"] = pd.to_numeric(
    df["Dissolved Oxygen(g/ml)"],
    errors="coerce"
)

df = df.dropna(subset=["timestamp", "DO"])
df = df.sort_values("timestamp").reset_index(drop=True)

# Calculate time gaps and DO changes
df["gap_seconds"] = df["timestamp"].diff().dt.total_seconds()
df["do_drop"] = df["DO"].shift(1) - df["DO"]

# Calculate rapid-change flags
df["rapid_change"] = (
    (df["do_drop"].abs() >= 5)
    & (df["gap_seconds"] > 0)
    & (df["gap_seconds"] <= 60)
)

# Calculate suspected spike flags
previous_do = df["DO"].shift(1)
next_do = df["DO"].shift(-1)

previous_gap = df["gap_seconds"]
next_gap = (
    df["timestamp"].shift(-1) - df["timestamp"]
).dt.total_seconds()

valid_previous = (
    (previous_gap > 0) & (previous_gap <= 60)
)

valid_next = (
    (next_gap > 0) & (next_gap <= 60)
)

df["suspected_spike"] = (
    valid_previous
    & valid_next
    & ((df["DO"] - previous_do).abs() >= 5)
    & ((df["DO"] - next_do).abs() >= 5)
    & (
        ((previous_do < 2) == (next_do < 2))
    )
    & (
        (df["DO"] < 2) != (previous_do < 2)
    )
)

print("TOTAL VALID READINGS:", len(df))

# Evaluate warning policy
results = []

for index in range(1, len(df)):

    current = df.iloc[index]
    previous = df.iloc[index - 1]

    reading = SensorReading(
        previous_do=float(previous["DO"]),
        current_do=float(current["DO"]),
        gap_seconds=float(current["gap_seconds"]),
        current_rapid_change=bool(current["rapid_change"]),
        previous_rapid_change=bool(previous["rapid_change"]),
        current_suspected_spike=bool(current["suspected_spike"]),
        previous_suspected_spike=bool(previous["suspected_spike"])
    )

    decision = evaluate_warning(reading)

    results.append({
        "timestamp": current["timestamp"],
        "previous_DO": previous["DO"],
        "current_DO": current["DO"],
        "do_drop": current["do_drop"],
        "gap_seconds": current["gap_seconds"],
        "warning_state": decision.state.value,
        "warning_triggered": decision.warning_triggered,
        "provisional": decision.provisional,
        "reason": decision.reason
    })

results_df = pd.DataFrame(results)

# Count warning categories
print("\n======================================")
print("WARNING POLICY DATASET RESULTS")
print("======================================")

print("\nWARNING STATE DISTRIBUTION")
print(results_df["warning_state"].value_counts())

print("\nWARNING SUMMARY")
print("Total comparisons:", len(results_df))
print(
    "Total warnings:",
    results_df["warning_triggered"].sum()
)
print(
    "Confirmed warnings:",
    (results_df["warning_state"] == "CONFIRMED_WARNING").sum()
)
print(
    "Provisional warnings:",
    (results_df["warning_state"] == "PROVISIONAL_WARNING").sum()
)

# Evaluate persistent low DO across the dataset
persistent_result = check_persistent_low_do(
    df["DO"].tolist(),
    df["gap_seconds"].iloc[1:].tolist()
)

print("\nPERSISTENT LOW DO CHECK")
print("At least one persistent low-DO condition:", persistent_result)

# Save outputs
output_path = OUTPUT_DIR / "dataset_warning_policy_results.csv"
results_df.to_csv(output_path, index=False)

print("\nSaved:", output_path)
print("\nANALYSIS COMPLETED")
