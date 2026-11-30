
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
FILE = BASE_DIR / "outputs" / "filtered_early_warning_episode_details.csv"

df = pd.read_csv(FILE)

valid = df[df["valid_2min"] == True].copy()

excluded = valid[valid["exclude_spike_rapid"] == True].copy()
retained = valid[valid["exclude_spike_rapid"] == False].copy()

print("\n==============================================")
print("RAPID FILTER EXCLUSION ANALYSIS")
print("==============================================")

print("Valid comparisons:", len(valid))
print("Excluded:", len(excluded))
print("Retained:", len(retained))

print("\n1. REASON FOR EXCLUSION")

start_rapid = excluded["start_rapid_change"].sum()
previous_rapid = excluded["previous_rapid_change"].sum()
both_rapid = (
    excluded["start_rapid_change"]
    & excluded["previous_rapid_change"]
).sum()

print("Event-start rapid change:", start_rapid)
print("Previous-reading rapid change:", previous_rapid)
print("Both readings rapid change:", both_rapid)

print("\n2. EXCLUDED EPISODES BY SEVERITY")
print(
    excluded["severity"]
    .value_counts()
    .to_string()
)

print("\n3. RETAINED EPISODES BY SEVERITY")
print(
    retained["severity"]
    .value_counts()
    .to_string()
)

print("\n4. EXCLUDED EPISODES BY PERIOD")
print(
    excluded["period"]
    .value_counts()
    .to_string()
)

print("\n5. DETECTION COMPARISON")

for threshold in [1, 2, 3]:

    excluded_detected = (
        excluded["drop_2min"] >= threshold
    ).sum()

    retained_detected = (
        retained["drop_2min"] >= threshold
    ).sum()

    total_detected = (
        valid["drop_2min"] >= threshold
    ).sum()

    print(f"\nThreshold >= {threshold}")
    print("Original detected:", total_detected)
    print("Excluded but would detect:", excluded_detected)
    print("Retained and detected:", retained_detected)

print("\n6. EXCLUDED EPISODE DETAILS")

columns = [
    "episode_number",
    "start_time",
    "severity",
    "period",
    "drop_2min",
    "minimum_DO",
    "start_rapid_change",
    "previous_rapid_change",
    "start_quality_flag",
    "previous_quality_flag",
]

print(
    excluded[columns]
    .sort_values("drop_2min", ascending=False)
    .to_string(index=False)
)

excluded.to_csv(
    BASE_DIR / "outputs" / "rapid_filter_excluded_episodes.csv",
    index=False
)

print("\nSaved: rapid_filter_excluded_episodes.csv")
print("\nANALYSIS COMPLETED")
