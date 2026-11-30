
from pathlib import Path
import pandas as pd

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "outputs" /
    "persistent_do_episodes_with_severity.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

# Duration categories in minutes
def classify_duration(minutes):

    if minutes < 1:
        return "Short"

    elif minutes < 2:
        return "Moderate"

    elif minutes < 3:
        return "Long"

    else:
        return "Very Long"


# ==========================================
# LOAD DATA
# ==========================================

print("\nLOADING PERSISTENT DO EPISODES...")

df = pd.read_csv(INPUT_FILE)

df["start_time"] = pd.to_datetime(
    df["start_time"], errors="coerce"
)

df["end_time"] = pd.to_datetime(
    df["end_time"], errors="coerce"
)

df["duration_minutes"] = pd.to_numeric(
    df["duration_minutes"], errors="coerce"
)

df = df.dropna(
    subset=["start_time", "end_time", "duration_minutes"]
)

print("Total episodes loaded:", len(df))

# ==========================================
# DURATION CLASSIFICATION
# ==========================================

df["duration_category"] = (
    df["duration_minutes"].apply(classify_duration)
)

duration_order = [
    "Short",
    "Moderate",
    "Long",
    "Very Long"
]

# ==========================================
# DURATION DISTRIBUTION
# ==========================================

distribution = (
    df["duration_category"]
    .value_counts()
    .reindex(duration_order, fill_value=0)
    .rename_axis("duration_category")
    .reset_index(name="total_episodes")
)

distribution["percentage"] = (
    distribution["total_episodes"] /
    len(df) * 100
).round(2)

# ==========================================
# DURATION STATISTICS
# ==========================================

statistics = df["duration_minutes"].agg(
    ["count", "mean", "median", "min", "max", "std"]
).round(3)

# ==========================================
# DURATION BY SEVERITY
# ==========================================

severity_summary = (
    df.groupby("severity")
    .agg(
        total_episodes=("duration_minutes", "count"),
        average_duration=("duration_minutes", "mean"),
        median_duration=("duration_minutes", "median"),
        longest_duration=("duration_minutes", "max"),
        shortest_duration=("duration_minutes", "min")
    )
    .reindex(["Critical", "High", "Moderate", "Low"])
    .round(3)
)

# ==========================================
# DURATION BY TIME PERIOD
# ==========================================

time_summary = (
    df.groupby("period")
    .agg(
        total_episodes=("duration_minutes", "count"),
        average_duration=("duration_minutes", "mean"),
        longest_duration=("duration_minutes", "max"),
        median_duration=("duration_minutes", "median")
    )
    .reindex(["Night", "Morning", "Afternoon"])
    .round(3)
)

# ==========================================
# LONGEST EPISODES
# ==========================================

longest_episodes = (
    df.sort_values(
        "duration_minutes",
        ascending=False
    )
    .head(10)
    [[
        "start_time",
        "end_time",
        "duration_minutes",
        "readings",
        "minimum_DO",
        "average_DO",
        "severity",
        "period"
    ]]
)

# ==========================================
# SAVE OUTPUTS
# ==========================================

distribution.to_csv(
    OUTPUT_DIR / "do_duration_distribution.csv",
    index=False
)

severity_summary.to_csv(
    OUTPUT_DIR / "do_duration_by_severity.csv"
)

time_summary.to_csv(
    OUTPUT_DIR / "do_duration_by_time.csv"
)

longest_episodes.to_csv(
    OUTPUT_DIR / "do_longest_episodes.csv",
    index=False
)

df.to_csv(
    OUTPUT_DIR / "persistent_do_episodes_with_duration.csv",
    index=False
)

# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\n" + "=" * 55)
print("PERSISTENT LOW DO DURATION ANALYSIS")
print("=" * 55)

print("\nOVERALL DURATION STATISTICS")
print(statistics)

print("\nDURATION DISTRIBUTION")
print(distribution.to_string(index=False))

print("\nDURATION BY SEVERITY")
print(severity_summary)

print("\nDURATION BY TIME PERIOD")
print(time_summary)

print("\nTOP 10 LONGEST EPISODES")
print(longest_episodes.to_string(index=False))

print("\nOUTPUT FILES")
print("1. do_duration_distribution.csv")
print("2. do_duration_by_severity.csv")
print("3. do_duration_by_time.csv")
print("4. do_longest_episodes.csv")
print("5. persistent_do_episodes_with_duration.csv")

print("\nDURATION ANALYSIS COMPLETED")
