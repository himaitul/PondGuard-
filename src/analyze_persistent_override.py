
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

sensor_path = OUTPUT_DIR / "sensor_quality_flags.csv"
episode_path = OUTPUT_DIR / "gap_validated_low_do_episodes.csv"

df = pd.read_csv(sensor_path)
episodes = pd.read_csv(episode_path)

df["timestamp"] = pd.to_datetime(
    df["created_at"],
    errors="coerce"
)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"],
    errors="coerce"
)

episodes["end_time"] = pd.to_datetime(
    episodes["end_time"],
    errors="coerce"
)

df = df.dropna(subset=["timestamp"])

results = []

for _, episode in episodes.iterrows():

    start = episode["start_time"]
    end = episode["end_time"]

    readings = df[
        (df["timestamp"] >= start)
        & (df["timestamp"] <= end)
    ].copy()

    persistent_readings = readings[
        readings["persistent_low_do"] == True
    ]

    rapid_count = readings[
        readings["rapid_change"] == True
    ].shape[0]

    spike_count = readings[
        readings["suspected_spike"] == True
    ].shape[0]

    results.append({
        "episode_start": start,
        "severity": episode["severity"],
        "episode_readings": len(readings),
        "persistent_flag_readings": len(persistent_readings),
        "rapid_change_readings": rapid_count,
        "suspected_spike_readings": spike_count,
        "override_detected": len(persistent_readings) > 0
    })

result = pd.DataFrame(results)

print("\n==============================================")
print("PERSISTENT LOW-DO OVERRIDE ANALYSIS")
print("==============================================")

total = len(result)
detected = result["override_detected"].sum()

print("Total episodes:", total)
print("Override detected:", detected)
print(
    "Detection percentage:",
    round(detected / total * 100, 2)
)

print(
    "Episodes without override:",
    total - detected
)

print("\nSEVERITY-WISE RESULTS")

print(
    result.groupby("severity").agg(
        total_episodes=("override_detected", "count"),
        override_detected=("override_detected", "sum"),
        rapid_change_readings=("rapid_change_readings", "sum"),
        suspected_spike_readings=("suspected_spike_readings", "sum")
    )
)

output_path = OUTPUT_DIR / "persistent_override_analysis.csv"

result.to_csv(output_path, index=False)

print("\nSaved:", output_path)
print("ANALYSIS COMPLETED")
