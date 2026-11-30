
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

warning_path = OUTPUT_DIR / "dataset_warning_policy_results.csv"
episode_path = OUTPUT_DIR / "gap_validated_low_do_episodes.csv"

warnings = pd.read_csv(warning_path)
episodes = pd.read_csv(episode_path)

warnings["timestamp"] = pd.to_datetime(
    warnings["timestamp"],
    errors="coerce"
)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"],
    errors="coerce"
)

warnings = warnings.dropna(subset=["timestamp"])
episodes = episodes.dropna(subset=["start_time"])

results = []

for _, episode in episodes.iterrows():

    event_start = episode["start_time"]
    window_start = event_start - pd.Timedelta(minutes=2)

    window = warnings[
        (warnings["timestamp"] >= window_start)
        & (warnings["timestamp"] < event_start)
    ]

    confirmed = window[
        window["warning_state"] == "CONFIRMED_WARNING"
    ]

    provisional = window[
        window["warning_state"] == "PROVISIONAL_WARNING"
    ]

    all_warnings = window[
        window["warning_triggered"] == True
    ]

    results.append({
        "episode_start": event_start,
        "severity": episode["severity"],
        "minimum_DO": episode["minimum_DO"],
        "total_warnings": len(all_warnings),
        "confirmed_warnings": len(confirmed),
        "provisional_warnings": len(provisional),
        "detected": len(all_warnings) > 0,
        "confirmed_detected": len(confirmed) > 0,
        "provisional_detected": len(provisional) > 0
    })

result_df = pd.DataFrame(results)

print("\n==============================================")
print("EPISODE-LEVEL POLICY VALIDATION")
print("==============================================")

total = len(result_df)

detected = result_df["detected"].sum()
confirmed = result_df["confirmed_detected"].sum()
provisional = result_df["provisional_detected"].sum()

print("Total episodes:", total)

print(
    "Episodes with any warning:",
    detected,
    f"({detected / total * 100:.2f}%)"
)

print(
    "Episodes with confirmed warning:",
    confirmed,
    f"({confirmed / total * 100:.2f}%)"
)

print(
    "Episodes with provisional warning:",
    provisional,
    f"({provisional / total * 100:.2f}%)"
)

print(
    "Episodes without warning:",
    total - detected
)

print("\nSEVERITY-WISE RESULTS")

summary = result_df.groupby("severity").agg(
    total_episodes=("detected", "count"),
    detected=("detected", "sum"),
    confirmed=("confirmed_detected", "sum"),
    provisional=("provisional_detected", "sum")
)

summary["detection_percentage"] = (
    summary["detected"] / summary["total_episodes"] * 100
)

print(summary.round(2))

output_path = OUTPUT_DIR / "policy_episode_validation.csv"

result_df.to_csv(output_path, index=False)

print("\nSaved:", output_path)
print("VALIDATION COMPLETED")
