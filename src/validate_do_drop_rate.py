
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

# Maximum allowed gap between sensor readings
MAX_SENSOR_GAP_SECONDS = 60

# ==========================================
# LOAD SENSOR DATA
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
# VALIDATE EACH EPISODE
# ==========================================

results = []

for index, episode in episodes.iterrows():

    start_time = episode["start_time"]
    end_time = episode["end_time"]

    # Previous reading before episode starts
    previous_rows = df[
        df["created_at"] < start_time
    ]

    # Readings inside the episode
    episode_rows = df[
        (df["created_at"] >= start_time) &
        (df["created_at"] <= end_time)
    ].copy()

    if previous_rows.empty or episode_rows.empty:
        continue

    previous = previous_rows.iloc[-1]

    first = episode_rows.iloc[0]

    minimum = episode_rows.loc[
        episode_rows["DO"].idxmin()
    ]

    previous_time = previous["created_at"]
    previous_do = previous["DO"]

    first_time = first["created_at"]
    first_do = first["DO"]

    minimum_time = minimum["created_at"]
    minimum_do = minimum["DO"]

    # ======================================
    # CALCULATE ACTUAL TIME DIFFERENCES
    # ======================================

    time_to_first = (
        first_time - previous_time
    ).total_seconds()

    time_to_minimum = (
        minimum_time - previous_time
    ).total_seconds()

    previous_gap = (
        start_time - previous_time
    ).total_seconds()

    # Check sensor continuity inside episode
    all_times = episode_rows["created_at"]

    internal_max_gap = (
        all_times.diff()
        .dt.total_seconds()
        .max()
    )

    # ======================================
    # CALCULATE DROP RATES
    # ======================================

    initial_drop = previous_do - first_do

    initial_rate = (
        initial_drop / time_to_first
        if time_to_first > 0 else None
    )

    total_drop = previous_do - minimum_do

    total_rate = (
        total_drop / time_to_minimum
        if time_to_minimum > 0 else None
    )

    # ======================================
    # VALIDATION FLAGS
    # ======================================

    if previous_gap > MAX_SENSOR_GAP_SECONDS:
        continuity = "Previous gap too large"

    elif (
        pd.notna(internal_max_gap) and
        internal_max_gap > MAX_SENSOR_GAP_SECONDS
    ):
        continuity = "Internal gap too large"

    else:
        continuity = "Continuous"

    results.append({

        "episode_number": index + 1,

        "start_time": start_time,
        "end_time": end_time,

        "severity": episode["severity"],
        "period": episode["period"],

        "previous_time": previous_time,
        "previous_DO": round(previous_do, 3),

        "first_low_time": first_time,
        "first_low_DO": round(first_do, 3),

        "minimum_DO_time": minimum_time,
        "minimum_DO": round(minimum_do, 3),

        "previous_gap_seconds": round(previous_gap, 2),

        "time_to_first_low_seconds": round(
            time_to_first, 2
        ),

        "time_to_minimum_seconds": round(
            time_to_minimum, 2
        ),

        "initial_drop": round(initial_drop, 3),

        "initial_drop_rate_per_second": (
            round(initial_rate, 6)
            if initial_rate is not None else None
        ),

        "total_drop": round(total_drop, 3),

        "total_drop_rate_per_second": (
            round(total_rate, 6)
            if total_rate is not None else None
        ),

        "internal_max_gap_seconds": (
            round(internal_max_gap, 2)
            if pd.notna(internal_max_gap) else 0
        ),

        "continuity_status": continuity

    })

# ==========================================
# CREATE RESULTS DATAFRAME
# ==========================================

results_df = pd.DataFrame(results)

# ==========================================
# SUMMARY
# ==========================================

print("\n" + "=" * 60)
print("DO DROP RATE VALIDATION")
print("=" * 60)

print("\nTOTAL VALIDATED EPISODES:", len(results_df))

print("\nCONTINUITY STATUS")

print(
    results_df["continuity_status"]
    .value_counts()
)

print("\nAVERAGE DROP RATE PER SECOND")

print(
    results_df[
        [
            "initial_drop_rate_per_second",
            "total_drop_rate_per_second"
        ]
    ].mean().round(6)
)

print("\nAVERAGE TIME TO FIRST LOW DO")

print(
    results_df["time_to_first_low_seconds"]
    .mean().round(2),
    "seconds"
)

print("\nAVERAGE TIME TO MINIMUM DO")

print(
    results_df["time_to_minimum_seconds"]
    .mean().round(2),
    "seconds"
)

# ==========================================
# TOP VALIDATED DROPS
# ==========================================

continuous_df = results_df[
    results_df["continuity_status"] == "Continuous"
]

fastest = (
    continuous_df
    .dropna(subset=["total_drop_rate_per_second"])
    .sort_values(
        "total_drop_rate_per_second",
        ascending=False
    )
    .head(10)
)

print("\nTOP 10 CONTINUOUS EPISODES BY DROP RATE")

if fastest.empty:
    print("No continuous episodes found.")
else:
    print(
        fastest[
            [
                "episode_number",
                "start_time",
                "severity",
                "previous_DO",
                "first_low_DO",
                "minimum_DO",
                "time_to_minimum_seconds",
                "total_drop_rate_per_second"
            ]
        ].to_string(index=False)
    )

# ==========================================
# SAVE RESULTS
# ==========================================

results_df.to_csv(
    OUTPUT_DIR / "validated_do_drop_rate.csv",
    index=False
)

fastest.to_csv(
    OUTPUT_DIR / "validated_fastest_do_drops.csv",
    index=False
)

print("\nOUTPUT FILES")
print("1. validated_do_drop_rate.csv")
print("2. validated_fastest_do_drops.csv")

print("\nDO DROP RATE VALIDATION COMPLETED")
