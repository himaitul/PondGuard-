
from pathlib import Path
import pandas as pd

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"

EPISODE_FILE = (
    BASE_DIR / "outputs" /
    "persistent_do_episodes_with_severity.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

# Compare DO at these time intervals before episode start
LOOKBACK_MINUTES = [1, 2, 5, 10]

# ==========================================
# LOAD DATA
# ==========================================

print("\nLOADING ORIGINAL SENSOR DATA...")

df = pd.read_csv(DATASET_FILE)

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

print("Valid sensor readings:", len(df))

# ==========================================
# LOAD EPISODES
# ==========================================

print("\nLOADING PERSISTENT DO EPISODES...")

episodes = pd.read_csv(EPISODE_FILE)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"],
    errors="coerce"
)

episodes["end_time"] = pd.to_datetime(
    episodes["end_time"],
    errors="coerce"
)

episodes = episodes.dropna(
    subset=["start_time", "end_time"]
)

print("Episodes loaded:", len(episodes))

# ==========================================
# CALCULATE DO DROP RATE
# ==========================================

results = []

for index, episode in episodes.iterrows():

    start_time = episode["start_time"]

    episode_start_do = episode["minimum_DO"]

    record = {
        "episode_number": index + 1,
        "start_time": start_time,
        "severity": episode["severity"],
        "period": episode["period"],
        "episode_minimum_DO": episode["minimum_DO"],
        "episode_duration": episode["duration_minutes"]
    }

    for minutes in LOOKBACK_MINUTES:

        target_time = (
            start_time -
            pd.Timedelta(minutes=minutes)
        )

        previous_rows = df[
            df["created_at"] <= target_time
        ]

        if previous_rows.empty:
            record[f"DO_{minutes}min_before"] = None
            record[f"drop_{minutes}min"] = None
            record[f"drop_rate_{minutes}min"] = None
            continue

        previous_reading = previous_rows.iloc[-1]

        previous_do = previous_reading["DO"]

        actual_gap = (
            start_time -
            previous_reading["created_at"]
        ).total_seconds() / 60

        # Avoid comparing against an old reading
        if actual_gap > minutes + 1:
            record[f"DO_{minutes}min_before"] = None
            record[f"drop_{minutes}min"] = None
            record[f"drop_rate_{minutes}min"] = None
            continue

        # Positive value means DO decreased
        drop = previous_do - episode_start_do

        rate = drop / actual_gap if actual_gap > 0 else None

        record[f"DO_{minutes}min_before"] = round(
            previous_do, 3
        )

        record[f"drop_{minutes}min"] = round(
            drop, 3
        )

        record[f"drop_rate_{minutes}min"] = (
            round(rate, 4) if rate is not None else None
        )

    results.append(record)

# ==========================================
# CREATE RESULTS
# ==========================================

results_df = pd.DataFrame(results)

# ==========================================
# SUMMARY
# ==========================================

print("\n" + "=" * 60)
print("PERSISTENT LOW DO DROP RATE ANALYSIS")
print("=" * 60)

print("\nTOTAL EPISODES ANALYZED:", len(results_df))

for minutes in LOOKBACK_MINUTES:

    column = f"drop_rate_{minutes}min"

    valid = results_df[column].dropna()

    print(f"\n{minutes}-MINUTE LOOKBACK")
    print("Valid comparisons:", len(valid))

    if not valid.empty:
        print("Average drop rate:", round(valid.mean(), 4))
        print("Maximum drop rate:", round(valid.max(), 4))
        print("Minimum drop rate:", round(valid.min(), 4))

# ==========================================
# SEVERITY SUMMARY
# ==========================================

severity_summary = (
    results_df.groupby("severity")
    .agg(
        total_episodes=("episode_number", "count"),
        average_1min_drop=("drop_1min", "mean"),
        average_5min_drop=("drop_5min", "mean"),
        average_10min_drop=("drop_10min", "mean")
    )
    .reindex(["Critical", "High", "Moderate", "Low"])
    .round(3)
)

print("\nDROP RATE BY SEVERITY")
print(severity_summary)

# ==========================================
# FASTEST DO DROPS
# ==========================================

fastest_drops = (
    results_df
    .dropna(subset=["drop_rate_1min"])
    .sort_values(
        "drop_rate_1min",
        ascending=False
    )
    .head(10)
)

print("\nTOP 10 FASTEST 1-MINUTE DO DROPS")

if fastest_drops.empty:
    print("No valid comparisons found.")
else:
    print(
        fastest_drops[
            [
                "episode_number",
                "start_time",
                "severity",
                "DO_1min_before",
                "episode_minimum_DO",
                "drop_1min",
                "drop_rate_1min"
            ]
        ].to_string(index=False)
    )

# ==========================================
# SAVE OUTPUTS
# ==========================================

results_df.to_csv(
    OUTPUT_DIR / "do_drop_rate_by_episode.csv",
    index=False
)

severity_summary.to_csv(
    OUTPUT_DIR / "do_drop_rate_by_severity.csv"
)

fastest_drops.to_csv(
    OUTPUT_DIR / "do_fastest_drop_episodes.csv",
    index=False
)

print("\nOUTPUT FILES")
print("1. do_drop_rate_by_episode.csv")
print("2. do_drop_rate_by_severity.csv")
print("3. do_fastest_drop_episodes.csv")

print("\nDO DROP RATE ANALYSIS COMPLETED")
