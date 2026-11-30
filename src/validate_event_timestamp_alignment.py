
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

raw_path = BASE_DIR / "datasets" / "IoTPond3.csv"
episode_path = BASE_DIR / "outputs" / "gap_validated_low_do_episodes.csv"

raw = pd.read_csv(raw_path)
episodes = pd.read_csv(episode_path)

# Parse timestamps consistently.
# Remove CET text but preserve the original clock time.
raw["timestamp"] = pd.to_datetime(
    raw["created_at"].str.replace(" CET", "", regex=False),
    errors="coerce"
)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"], errors="coerce"
)

episodes["end_time"] = pd.to_datetime(
    episodes["end_time"], errors="coerce"
)

raw = raw.dropna(subset=["timestamp"])
raw = raw.sort_values("timestamp").reset_index(drop=True)

do_column = "Dissolved Oxygen(g/ml)"

print("\n==============================================")
print("TIMESTAMP ALIGNMENT VALIDATION")
print("==============================================")

print("Raw valid timestamps:", len(raw))
print("Total episodes:", len(episodes))

print("\nRaw timestamp range:")
print(raw["timestamp"].min(), "to", raw["timestamp"].max())

print("\nEpisode timestamp range:")
print(episodes["start_time"].min(), "to", episodes["end_time"].max())

# Check every episode against the raw sensor readings.
results = []

for index, episode in episodes.iterrows():

    start = episode["start_time"]
    end = episode["end_time"]

    readings = raw[
        (raw["timestamp"] >= start) &
        (raw["timestamp"] <= end)
    ]

    actual_count = len(readings)
    expected_count = int(episode["readings"])

    results.append({
        "episode_number": index + 1,
        "start_time": start,
        "expected_readings": expected_count,
        "actual_readings": actual_count,
        "count_match": actual_count == expected_count,
        "minimum_raw_DO": readings[do_column].min() if actual_count else None,
        "maximum_raw_DO": readings[do_column].max() if actual_count else None
    })

result_df = pd.DataFrame(results)

print("\n==============================================")
print("EPISODE MATCH RESULTS")
print("==============================================")

print("Exact reading-count matches:",
      result_df["count_match"].sum(), "/", len(result_df))

print("Mismatched episodes:",
      (~result_df["count_match"]).sum())

print("\nFirst 10 episodes:")
print(result_df.head(10).to_string(index=False))

if (~result_df["count_match"]).any():
    print("\nMISMATCHED EPISODES:")
    print(
        result_df.loc[
            ~result_df["count_match"]
        ].to_string(index=False)
    )

print("\n==============================================")
print("VALIDATION SUMMARY")
print("==============================================")

print("All episode counts match:",
      result_df["count_match"].all())

print("Total expected readings:",
      result_df["expected_readings"].sum())

print("Total actual readings:",
      result_df["actual_readings"].sum())

# Save results
output_path = BASE_DIR / "outputs" / "event_timestamp_alignment.csv"
result_df.to_csv(output_path, index=False)

print("\nSaved:", output_path)
