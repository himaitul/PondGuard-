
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

# Calculate time gaps
df["time_gap"] = (
    df["created_at"].diff().dt.total_seconds()
)

# Start a new group whenever:
# - Current reading is not low DO
# - Previous-to-current gap exceeds 60 seconds

new_group = (
    (~df["low_do"]) |
    (df["time_gap"] > MAX_GAP_SECONDS)
)

df["group_id"] = new_group.cumsum()

# Keep only low DO readings
low_df = df[df["low_do"]].copy()

# Group low DO episodes
episodes = (
    low_df.groupby("group_id")
    .agg(
        start_time=("created_at", "first"),
        end_time=("created_at", "last"),
        readings=("DO", "count"),
        minimum_DO=("DO", "min"),
        maximum_DO=("DO", "max"),
        average_DO=("DO", "mean"),
        maximum_gap=("time_gap", "max")
    )
    .reset_index(drop=True)
)

# Require at least 5 consecutive readings
episodes = episodes[
    episodes["readings"] >= MIN_READINGS
].copy()

episodes["duration_minutes"] = (
    episodes["end_time"] -
    episodes["start_time"]
).dt.total_seconds() / 60

# Exploratory severity classification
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

def classify_period(hour):
    if hour >= 18 or hour < 6:
        return "Night"
    elif hour < 12:
        return "Morning"
    return "Afternoon"

episodes["period"] = (
    episodes["start_time"].dt.hour.apply(classify_period)
)

# Results
print("\n" + "=" * 55)
print("CORRECTED PERSISTENT LOW DO ANALYSIS")
print("=" * 55)

print("Total valid readings:", len(df))
print("Total low DO readings:", len(low_df))
print("Total persistent episodes:", len(episodes))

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

# Save
episodes.to_csv(
    OUTPUT_DIR / "validated_low_do_episodes.csv",
    index=False
)

episodes["severity"].value_counts().rename_axis(
    "severity"
).reset_index(name="count").to_csv(
    OUTPUT_DIR / "validated_low_do_severity_summary.csv",
    index=False
)

print("\nOUTPUT FILES UPDATED")
print("1. validated_low_do_episodes.csv")
print("2. validated_low_do_severity_summary.csv")

print("\nCORRECTED ANALYSIS COMPLETED")
