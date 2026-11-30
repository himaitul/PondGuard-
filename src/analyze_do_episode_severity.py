
from pathlib import Path
import pandas as pd

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "persistent_do_episodes_rebuilt.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)

# ==========================================
# LOAD EPISODE DATA
# ==========================================

print("\nLOADING PERSISTENT DO EPISODES...")

df = pd.read_csv(INPUT_FILE)

print("Total episodes loaded:", len(df))

# ==========================================
# SEVERITY CLASSIFICATION
# ==========================================

def classify_severity(minimum_do):

    if minimum_do < 0.5:
        return "Critical"

    elif minimum_do < 1.0:
        return "High"

    elif minimum_do < 1.5:
        return "Moderate"

    else:
        return "Low"


df["severity"] = df["minimum_DO"].apply(classify_severity)

# ==========================================
# SEVERITY SUMMARY
# ==========================================

severity_order = [
    "Critical",
    "High",
    "Moderate",
    "Low"
]

summary = (
    df["severity"]
    .value_counts()
    .reindex(severity_order, fill_value=0)
    .rename_axis("severity")
    .reset_index(name="total_episodes")
)

summary["percentage"] = (
    summary["total_episodes"] / len(df) * 100
).round(2)

# ==========================================
# SEVERITY DETAILS
# ==========================================

details = (
    df.groupby("severity")
    .agg(
        total_episodes=("severity", "count"),
        average_minimum_DO=("minimum_DO", "mean"),
        lowest_DO=("minimum_DO", "min"),
        average_duration=("duration_minutes", "mean"),
        longest_duration=("duration_minutes", "max"),
        average_readings=("readings", "mean")
    )
    .reindex(severity_order)
    .round(3)
)

# ==========================================
# TIME PERIOD BY SEVERITY
# ==========================================

time_summary = pd.crosstab(
    df["period"],
    df["severity"]
)

time_summary = time_summary.reindex(
    index=["Night", "Morning", "Afternoon"],
    columns=severity_order,
    fill_value=0
)

# ==========================================
# SAVE RESULTS
# ==========================================

summary.to_csv(
    OUTPUT_DIR / "do_severity_summary.csv",
    index=False
)

details.to_csv(
    OUTPUT_DIR / "do_severity_details.csv"
)

time_summary.to_csv(
    OUTPUT_DIR / "do_severity_by_time.csv"
)

df.to_csv(
    OUTPUT_DIR / "persistent_do_episodes_with_severity.csv",
    index=False
)

# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\n" + "=" * 55)
print("PERSISTENT LOW DO SEVERITY ANALYSIS")
print("=" * 55)

print("\nTOTAL EPISODES:", len(df))

print("\nSEVERITY DISTRIBUTION")
print(summary.to_string(index=False))

print("\nSEVERITY DETAILS")
print(details)

print("\nSEVERITY BY TIME PERIOD")
print(time_summary)

print("\nOUTPUT FILES")
print("1. do_severity_summary.csv")
print("2. do_severity_details.csv")
print("3. do_severity_by_time.csv")
print("4. persistent_do_episodes_with_severity.csv")

print("\nANALYSIS COMPLETED")
