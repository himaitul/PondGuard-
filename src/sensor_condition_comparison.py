
"""
PondGuard Sensor Condition Comparison

Compares sensor conditions between:
1. Pre-episode event windows.
2. Eligible non-episode control windows.

This is descriptive analysis, not a causal or predictive test.
"""

from pathlib import Path

import pandas as pd


# --------------------------------------------------
# PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    ROOT / "outputs" / "pondguard_evaluation_segment31.csv"
)

WINDOW_PATH = (
    ROOT / "outputs" / "non_episode_control_analysis.csv"
)

OUTPUT_PATH = (
    ROOT / "outputs" / "sensor_condition_comparison.csv"
)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

dataset = pd.read_csv(DATASET_PATH)
windows = pd.read_csv(WINDOW_PATH)

dataset["created_at"] = pd.to_datetime(
    dataset["created_at"],
    errors="coerce"
)

windows["start"] = pd.to_datetime(
    windows["start"],
    errors="coerce"
)

windows["end"] = pd.to_datetime(
    windows["end"],
    errors="coerce"
)

dataset = dataset.dropna(
    subset=["created_at", "DO", "Temperature", "pH"]
).sort_values("created_at")


print("\n========== SENSOR CONDITION COMPARISON ==========")

print("Dataset readings:", len(dataset))
print("Event windows:", (windows["window_type"] == "EVENT").sum())
print("Control windows:", (windows["window_type"] == "CONTROL").sum())


# --------------------------------------------------
# CALCULATE SENSOR STATISTICS PER WINDOW
# --------------------------------------------------

records = []

for index, window in windows.iterrows():

    start = window["start"]
    end = window["end"]

    readings = dataset[
        (dataset["created_at"] >= start)
        & (dataset["created_at"] < end)
    ]

    if readings.empty:
        continue

    records.append({
        "window_type": window["window_type"],
        "episode_id": window["episode_id"],
        "start": start,
        "end": end,
        "reading_count": len(readings),

        "mean_do": readings["DO"].mean(),
        "median_do": readings["DO"].median(),
        "minimum_do": readings["DO"].min(),

        "mean_temperature": readings["Temperature"].mean(),
        "median_temperature": readings["Temperature"].median(),

        "mean_ph": readings["pH"].mean(),
        "median_ph": readings["pH"].median(),

        "low_do_readings": int(
            (readings["DO"] < 2.0).sum()
        )
    })


summary = pd.DataFrame(records)


# --------------------------------------------------
# GROUP COMPARISON
# --------------------------------------------------

metrics = [
    "reading_count",
    "mean_do",
    "median_do",
    "minimum_do",
    "mean_temperature",
    "median_temperature",
    "mean_ph",
    "median_ph",
    "low_do_readings"
]

event = summary[
    summary["window_type"] == "EVENT"
]

control = summary[
    summary["window_type"] == "CONTROL"
]


print("\n========== WINDOW-LEVEL COMPARISON ==========")

print("Valid event windows:", len(event))
print("Valid control windows:", len(control))


for metric in metrics:

    event_mean = event[metric].mean()
    control_mean = control[metric].mean()

    event_median = event[metric].median()
    control_median = control[metric].median()

    print(f"\n{metric.upper()}")

    print(f"Event mean: {event_mean:.4f}")
    print(f"Control mean: {control_mean:.4f}")

    print(f"Event median: {event_median:.4f}")
    print(f"Control median: {control_median:.4f}")


# --------------------------------------------------
# POOLED READING-LEVEL COMPARISON
# --------------------------------------------------

print("\n========== POOLED READING-LEVEL COMPARISON ==========")

for window_type in ["EVENT", "CONTROL"]:

    selected = windows[
        windows["window_type"] == window_type
    ]

    timestamps = []

    for _, window in selected.iterrows():

        timestamps.extend(
            dataset.loc[
                (dataset["created_at"] >= window["start"])
                & (dataset["created_at"] < window["end"]),
                "created_at"
            ].tolist()
        )

    selected_readings = dataset[
        dataset["created_at"].isin(timestamps)
    ]

    print(f"\n{window_type}")

    print("Readings:", len(selected_readings))

    for column in ["DO", "Temperature", "pH"]:

        print(
            f"{column} mean:",
            round(selected_readings[column].mean(), 4)
        )

        print(
            f"{column} median:",
            round(selected_readings[column].median(), 4)
        )


# --------------------------------------------------
# SAVE OUTPUT
# --------------------------------------------------

summary.to_csv(
    OUTPUT_PATH,
    index=False
)

print("\nOutput saved:", OUTPUT_PATH)

print("\nPASS: Sensor condition comparison completed")
