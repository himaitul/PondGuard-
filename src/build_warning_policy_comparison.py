
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

event_path = (
    OUTPUT_DIR / "event_warning_persistence_summary.csv"
)

non_event_path = (
    OUTPUT_DIR / "non_event_persistence_summary.csv"
)

event = pd.read_csv(event_path)
non_event = pd.read_csv(non_event_path)

# Keep only the matching persistence levels
event = event[
    event["minimum_consecutive"].isin([1, 2, 3, 5])
].copy()

non_event = non_event[
    non_event["minimum_consecutive"].isin([1, 2, 3, 5])
].copy()

comparison = event.merge(
    non_event,
    on=["threshold", "minimum_consecutive"],
    suffixes=("_event", "_non_event")
)

comparison = comparison[[
    "threshold",
    "minimum_consecutive",
    "detected_episodes",
    "detection_percentage",
    "persistent_groups",
    "confirmed_groups",
    "provisional_groups"
]]

comparison = comparison.rename(columns={
    "detected_episodes": "detected_event_episodes",
    "detection_percentage": "event_detection_percentage",
    "persistent_groups": "non_event_warning_groups",
    "confirmed_groups": "confirmed_non_event_groups",
    "provisional_groups": "provisional_non_event_groups"
})

print("\n==============================================")
print("WARNING POLICY COMPARISON")
print("==============================================")

print(comparison.to_string(index=False))

output_path = (
    OUTPUT_DIR / "warning_policy_comparison.csv"
)

comparison.to_csv(output_path, index=False)

print("\nSaved:", output_path)
print("ANALYSIS COMPLETED")
