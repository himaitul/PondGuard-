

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

# Exploratory thresholds, not biological standards
DO_HIGH_THRESHOLD = 20
DO_LOW_THRESHOLD = 0.5

MAX_GAP_SECONDS = 60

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

sensor_columns = {
    "DO": "Dissolved Oxygen(g/ml)",
    "Temperature": "Temperature(C)",
    "pH": "PH"
}

for new_name, original_name in sensor_columns.items():
    df[new_name] = pd.to_numeric(
        df[original_name],
        errors="coerce"
    )

df = df.dropna(
    subset=["created_at"]
)

df = df.sort_values(
    "created_at"
).reset_index(drop=True)

print("Total readings:", len(df))

# ==========================================
# DUPLICATE TIMESTAMP CHECK
# ==========================================

duplicate_timestamps = df[
    df["created_at"].duplicated(keep=False)
].copy()

# ==========================================
# SENSOR RANGE CHECK
# ==========================================

df["invalid_DO"] = (
    df["DO"].isna() |
    ~np.isfinite(df["DO"])
)

df["very_low_DO"] = (
    df["DO"].notna() &
    (df["DO"] < DO_LOW_THRESHOLD)
)

df["high_DO"] = (
    df["DO"] > DO_HIGH_THRESHOLD
)

df["invalid_temperature"] = (
    df["Temperature"].isna() |
    (df["Temperature"] < 0) |
    (df["Temperature"] > 50)
)

df["invalid_pH"] = (
    df["pH"].isna() |
    (df["pH"] < 0) |
    (df["pH"] > 14)
)

# ==========================================
# SUDDEN DO CHANGE DETECTION
# ==========================================

df["time_gap_seconds"] = (
    df["created_at"].diff().dt.total_seconds()
)

df["DO_change"] = df["DO"].diff()

df["absolute_DO_change"] = (
    df["DO_change"].abs()
)

# Only compare consecutive readings within 60 seconds
df["sudden_DO_change"] = (
    (df["time_gap_seconds"] > 0) &
    (df["time_gap_seconds"] <= MAX_GAP_SECONDS) &
    (df["absolute_DO_change"] >= 5)
)

# ==========================================
# DO RATE OF CHANGE
# ==========================================

df["DO_change_rate_per_second"] = (
    df["DO_change"] /
    df["time_gap_seconds"].replace(0, np.nan)
)

# ==========================================
# SENSOR ANOMALY SUMMARY
# ==========================================

summary = {
    "Total readings": len(df),

    "Missing DO": int(df["DO"].isna().sum()),

    "Very low DO (<0.5)": int(
        df["very_low_DO"].sum()
    ),

    "High DO (>20)": int(
        df["high_DO"].sum()
    ),

    "Missing/invalid Temperature": int(
        df["invalid_temperature"].sum()
    ),

    "Invalid pH (<0 or >14)": int(
        df["invalid_pH"].sum()
    ),

    "Duplicate timestamps": int(
        df["created_at"].duplicated().sum()
    ),

    "Sudden DO changes (>=5)": int(
        df["sudden_DO_change"].sum()
    ),

    "Time gaps >60 sec": int(
        (df["time_gap_seconds"] > MAX_GAP_SECONDS).sum()
    )
}

summary_df = pd.DataFrame(
    list(summary.items()),
    columns=["measurement", "count"]
)

# ==========================================
# EXTRACT SUSPICIOUS READINGS
# ==========================================

suspicious = df[
    df["invalid_DO"] |
    df["high_DO"] |
    df["invalid_temperature"] |
    df["invalid_pH"] |
    df["sudden_DO_change"]
].copy()

suspicious = suspicious[
    [
        "created_at",
        "DO",
        "Temperature",
        "pH",
        "DO_change",
        "time_gap_seconds",
        "DO_change_rate_per_second",
        "invalid_DO",
        "high_DO",
        "invalid_temperature",
        "invalid_pH",
        "sudden_DO_change"
    ]
]

# ==========================================
# LARGEST SUDDEN CHANGES
# ==========================================

largest_changes = (
    df[df["sudden_DO_change"]]
    .sort_values(
        "absolute_DO_change",
        ascending=False
    )
    .head(20)
)

# ==========================================
# SAVE OUTPUTS
# ==========================================

summary_df.to_csv(
    OUTPUT_DIR / "do_anomaly_summary.csv",
    index=False
)

suspicious.to_csv(
    OUTPUT_DIR / "do_suspicious_readings.csv",
    index=False
)

largest_changes.to_csv(
    OUTPUT_DIR / "do_largest_sudden_changes.csv",
    index=False
)

duplicate_timestamps.to_csv(
    OUTPUT_DIR / "do_duplicate_timestamps.csv",
    index=False
)

# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\n" + "=" * 60)
print("DO SENSOR ANOMALY ANALYSIS")
print("=" * 60)

print("\nANOMALY SUMMARY")

print(summary_df.to_string(index=False))

print("\nTOP 20 LARGEST SUDDEN DO CHANGES")

if largest_changes.empty:
    print("No sudden changes detected.")
else:
    print(
        largest_changes[
            [
                "created_at",
                "DO",
                "DO_change",
                "time_gap_seconds",
                "DO_change_rate_per_second"
            ]
        ].to_string(index=False)
    )

print("\nTOTAL SUSPICIOUS ROWS:", len(suspicious))

print("\nOUTPUT FILES")
print("1. do_anomaly_summary.csv")
print("2. do_suspicious_readings.csv")
print("3. do_largest_sudden_changes.csv")
print("4. do_duplicate_timestamps.csv")

print("\nSENSOR ANOMALY ANALYSIS COMPLETED")
