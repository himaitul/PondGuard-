
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

THRESHOLD = 2.0
MIN_READINGS = 5
MAX_GAP_SECONDS = 60

print("\nLOADING ORIGINAL SENSOR DATA...")

df = pd.read_csv(INPUT_FILE)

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

df = df.dropna(
    subset=["created_at", "DO"]
)

df = df.sort_values(
    "created_at"
).reset_index(drop=True)

# Identify low DO readings
df["low_do"] = df["DO"] < THRESHOLD

# Calculate time difference
df["time_gap"] = (
    df["created_at"].diff().dt.total_seconds()
)

# Identify whether previous reading was also low
df["previous_low"] = (
    df["low_do"].shift(1).fillna(False).astype(bool)
)

# Start a new episode when:
# 1. Current reading is low but previous reading was not low
# 2. Gap between consecutive low readings exceeds 60 seconds

df["new_episode"] = (
    df["low_do"] &
    (
        (~df["previous_low"]) |
        (df["time_gap"] > MAX_GAP_SECONDS)
    )
)

df["episode_id"] = df["new_episode"].cumsum()

# Keep low DO readings only
low_df = df[df["low_do"]].copy()

# Only count gaps between two readings inside the same episode
low_df["internal_gap"] = low_df["time_gap"].where(
    low_df["previous_low"] &
    (low_df["time_gap"] <= MAX_GAP_SECONDS)
)

# Group episodes
episodes = (
    low_df.groupby("episode_id")
    .agg(
        start_time=("created_at", "first"),
        end_time=("created_at", "last"),
        readings=("DO", "count"),
        minimum_DO=("DO", "min"),
        maximum_DO=("DO", "max"),
        average_DO=("DO", "mean"),
        maximum_internal_gap=("internal_gap", "max")
    )
    .reset_index(drop=True)
)

# Require at least five readings
episodes = episodes[
    episodes["readings"] >= MIN_READINGS
].copy()

episodes["duration_minutes"] = (
    episodes["end_time"] -
    episodes["start_time"]
).dt.total_seconds() / 60

# Severity classification
def classify_severity(value):
    if value < 0.5:
        return "Critical"
    elif value < 1.0:
        return "High"
    elif value < 1.5:
        return "Moderate"
    return "Low"

episodes["severity"] = (
    episodes["minimum_DO"].apply(classify_severity)
)

# Time period classification
def classify_period(hour):
    if hour >= 18 or hour < 6:
        return "Night"
    elif hour < 12:
        return "Morning"
    return "Afternoon"

episodes["period"] = (
    episodes["start_time"].dt.hour.apply(classify_period)
)

# Validation
violations = episodes[
    episodes["maximum_internal_gap"] > MAX_GAP_SECONDS
]

print("\n" + "=" * 55)
print("PERSISTENT LOW DO EPISODE GAP VALIDATION")
print("=" * 55)

print("Total low DO readings:", len(low_df))
print("Persistent episodes:", len(episodes))
print("Episodes with internal gap > 60 seconds:", len(violations))

print("\nSEVERITY DISTRIBUTION")
print(episodes["severity"].value_counts().to_string())

print("\nTIME PERIOD DISTRIBUTION")
print(episodes["period"].value_counts().to_string())

print("\nDURATION SUMMARY")
print(
    episodes["duration_minutes"]
    .describe()
    .round(3)
    .to_string()
)

print("\nLONGEST 10 EPISODES")
print(
    episodes.sort_values(
        "duration_minutes",
        ascending=False
    ).head(10).to_string(index=False)
)

# Save outputs
episodes.to_csv(
    OUTPUT_DIR / "gap_validated_low_do_episodes.csv",
    index=False
)

episodes["severity"].value_counts().rename_axis(
    "severity"
).reset_index(name="count").to_csv(
    OUTPUT_DIR / "gap_validated_low_do_severity.csv",
    index=False
)

print("\nOUTPUT FILES")
print("1. gap_validated_low_do_episodes.csv")
print("2. gap_validated_low_do_severity.csv")

print("\nGAP VALIDATION COMPLETED")
