
from pathlib import Path
import pandas as pd
import numpy as np

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

LOW_DO = 0.5
HIGH_DO = 20
MAX_GAP = 60
MIN_CHANGE = 5

# ==========================================
# LOAD DATA
# ==========================================

print("\nLOADING SENSOR DATA...")

df = pd.read_csv(DATASET_FILE)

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

df["Temperature"] = pd.to_numeric(
    df["Temperature(C)"],
    errors="coerce"
)

df["pH"] = pd.to_numeric(
    df["PH"],
    errors="coerce"
)

df = df.dropna(
    subset=["created_at", "DO"]
)

df = df.sort_values(
    "created_at"
).reset_index(drop=True)

print("Total readings:", len(df))

# ==========================================
# CALCULATE PREVIOUS AND NEXT READINGS
# ==========================================

df["previous_DO"] = df["DO"].shift(1)
df["next_DO"] = df["DO"].shift(-1)

df["previous_gap"] = (
    df["created_at"].diff().dt.total_seconds()
)

df["next_gap"] = (
    df["created_at"].shift(-1) -
    df["created_at"]
).dt.total_seconds()

df["previous_change"] = (
    df["DO"] - df["previous_DO"]
).abs()

df["next_change"] = (
    df["DO"] - df["next_DO"]
).abs()

# ==========================================
# CLASSIFY DO STATES
# ==========================================

def classify_do(value):
    if value < LOW_DO:
        return "Low"
    elif value > HIGH_DO:
        return "High"
    return "Normal"

df["DO_state"] = df["DO"].apply(classify_do)

df["previous_state"] = df["previous_DO"].apply(
    lambda x: classify_do(x) if pd.notna(x) else "Unknown"
)

df["next_state"] = df["next_DO"].apply(
    lambda x: classify_do(x) if pd.notna(x) else "Unknown"
)

# ==========================================
# DETECT RAPID CHANGES
# ==========================================

df["rapid_change"] = (
    (
        (df["previous_change"] >= MIN_CHANGE) &
        (df["previous_gap"] > 0) &
        (df["previous_gap"] <= MAX_GAP)
    ) |
    (
        (df["next_change"] >= MIN_CHANGE) &
        (df["next_gap"] > 0) &
        (df["next_gap"] <= MAX_GAP)
    )
)

# ==========================================
# DETECT ISOLATED SPIKES
# ==========================================

valid_neighbors = (
    (df["previous_gap"] > 0) &
    (df["previous_gap"] <= MAX_GAP) &
    (df["next_gap"] > 0) &
    (df["next_gap"] <= MAX_GAP)
)

neighbors_same_state = (
    df["previous_state"] == df["next_state"]
)

deviates_from_both = (
    (df["previous_change"] >= MIN_CHANGE) &
    (df["next_change"] >= MIN_CHANGE)
)

df["suspected_spike"] = (
    valid_neighbors &
    neighbors_same_state &
    (df["DO_state"] != df["previous_state"]) &
    deviates_from_both
)

# ==========================================
# FLAG LOW DO PATTERNS
# ==========================================

df["low_do"] = df["DO"] < 2

df["low_do_gap_valid"] = (
    (df["previous_gap"] > 0) &
    (df["previous_gap"] <= MAX_GAP)
)

# Consecutive low readings are grouped only
# when the time gap is within 60 seconds.

df["low_group"] = (
    (~df["low_do"]) |
    (~df["low_do_gap_valid"])
).cumsum()

df["low_group"] = np.where(
    df["low_do"],
    df["low_group"],
    -1
)

low_group_sizes = (
    df[df["low_do"]]
    .groupby("low_group")["DO"]
    .transform("size")
)

df["persistent_low_do"] = (
    df["low_do"] &
    (low_group_sizes >= 5)
)

# ==========================================
# ASSIGN QUALITY FLAGS
# ==========================================

df["quality_flag"] = "NORMAL"

df.loc[
    df["rapid_change"],
    "quality_flag"
] = "REVIEW_RAPID_CHANGE"

df.loc[
    df["suspected_spike"],
    "quality_flag"
] = "SUSPECTED_ANOMALY"

df.loc[
    df["persistent_low_do"],
    "quality_flag"
] = "PERSISTENT_LOW_DO"

# ==========================================
# SUMMARY
# ==========================================

print("\n" + "=" * 55)
print("SENSOR QUALITY FLAG SUMMARY")
print("=" * 55)

summary = (
    df["quality_flag"]
    .value_counts()
    .rename_axis("quality_flag")
    .reset_index(name="count")
)

summary["percentage"] = (
    summary["count"] / len(df) * 100
).round(2)

print(summary.to_string(index=False))

print("\nADDITIONAL CHECKS")

print(
    "Suspected spikes:",
    int(df["suspected_spike"].sum())
)

print(
    "Rapid changes:",
    int(df["rapid_change"].sum())
)

print(
    "Persistent low DO readings:",
    int(df["persistent_low_do"].sum())
)

# ==========================================
# SAVE OUTPUTS
# ==========================================

output_columns = [
    "created_at",
    "DO",
    "Temperature",
    "pH",
    "previous_DO",
    "next_DO",
    "previous_gap",
    "next_gap",
    "DO_state",
    "rapid_change",
    "suspected_spike",
    "persistent_low_do",
    "quality_flag"
]

df[output_columns].to_csv(
    OUTPUT_DIR / "sensor_quality_flags.csv",
    index=False
)

df[df["suspected_spike"]].to_csv(
    OUTPUT_DIR / "suspected_sensor_anomalies.csv",
    index=False
)

df[df["persistent_low_do"]].to_csv(
    OUTPUT_DIR / "validated_persistent_low_do_candidates.csv",
    index=False
)

summary.to_csv(
    OUTPUT_DIR / "sensor_quality_flag_summary.csv",
    index=False
)

print("\nOUTPUT FILES")
print("1. sensor_quality_flags.csv")
print("2. suspected_sensor_anomalies.csv")
print("3. validated_persistent_low_do_candidates.csv")
print("4. sensor_quality_flag_summary.csv")

print("\nSENSOR QUALITY FLAGGING COMPLETED")
