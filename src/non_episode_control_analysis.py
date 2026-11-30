
"""
PondGuard Non-Episode Control Window Analysis

Compares warning activity in:
1. Two-minute pre-episode event windows.
2. Eligible two-minute non-episode control windows.

This is an exploratory descriptive analysis.
It does not establish predictive accuracy or false-positive rates.
"""

from pathlib import Path

import pandas as pd


# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "pondguard_evaluation_segment31.csv"
)

RESULTS_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "pondguard_evaluation_results.csv"
)

EPISODES_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "episode_level_warning_evaluation.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "non_episode_control_analysis.csv"
)

WINDOW_SECONDS = 120
LOW_DO_THRESHOLD = 2.0
MAX_GAP_SECONDS = 60


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

dataset = pd.read_csv(DATASET_PATH)
results = pd.read_csv(RESULTS_PATH)
episodes = pd.read_csv(EPISODES_PATH)

for frame in [dataset, results, episodes]:
    for column in [
        "created_at",
        "start_time",
        "end_time",
        "warning_window_start",
    ]:
        if column in frame.columns:
            frame[column] = pd.to_datetime(
                frame[column],
                errors="coerce"
            )

dataset = dataset.sort_values("created_at").reset_index(drop=True)
results = results.sort_values("created_at").reset_index(drop=True)

results["warning_triggered"] = (
    results["warning_triggered"].astype(bool)
)

results["provisional"] = (
    results["provisional"].astype(bool)
)

results["accepted"] = (
    results["processing_status"] == "ACCEPTED"
)

print("\n========== NON-EPISODE CONTROL ANALYSIS ==========")

print("Dataset readings:", len(dataset))
print("Evaluation readings:", len(results))
print("Episodes:", len(episodes))


# --------------------------------------------------
# BUILD EVENT WINDOWS
# --------------------------------------------------

event_windows = []

for _, episode in episodes.iterrows():

    event_start = episode["warning_window_start"]
    event_end = episode["start_time"]

    if pd.isna(event_start) or pd.isna(event_end):
        continue

    event_windows.append({
        "episode_id": int(episode["episode_id"]),
        "start": event_start,
        "end": event_end,
    })


# --------------------------------------------------
# BUILD CONTROL CANDIDATES
# --------------------------------------------------

accepted = results[
    results["accepted"]
].copy()

accepted["created_at"] = pd.to_datetime(
    accepted["created_at"]
)

control_candidates = []

if len(accepted) > 0:

    first_time = accepted["created_at"].min()
    last_time = accepted["created_at"].max()

    candidate_start = first_time

    while candidate_start + pd.Timedelta(
        seconds=WINDOW_SECONDS
    ) <= last_time:

        candidate_end = (
            candidate_start
            + pd.Timedelta(seconds=WINDOW_SECONDS)
        )

        window = accepted[
            (accepted["created_at"] >= candidate_start)
            & (accepted["created_at"] < candidate_end)
        ].copy()

        if len(window) == 0:
            candidate_start += pd.Timedelta(
                seconds=WINDOW_SECONDS
            )
            continue

        # Require continuous sensor coverage.
        times = window["created_at"].sort_values()

        gaps = times.diff().dt.total_seconds().dropna()

        continuous = (
            len(window) >= 2
            and (gaps <= MAX_GAP_SECONDS).all()
        )

        # Exclude windows with low DO.
        no_low_do = (
            window["current_do"] >= LOW_DO_THRESHOLD
        ).all()

        # Exclude windows overlapping event windows.
        overlaps_event = False

        for event in event_windows:

            if (
                candidate_start < event["end"]
                and candidate_end > event["start"]
            ):
                overlaps_event = True
                break

        if continuous and no_low_do and not overlaps_event:

            control_candidates.append({
                "start": candidate_start,
                "end": candidate_end,
                "reading_count": len(window),
                "warning_count": int(
                    window["warning_triggered"].sum()
                ),
                "confirmed_count": int(
                    (
                        window["warning_triggered"]
                        & ~window["provisional"]
                    ).sum()
                ),
                "provisional_count": int(
                    (
                        window["warning_triggered"]
                        & window["provisional"]
                    ).sum()
                ),
            })

        candidate_start += pd.Timedelta(
            seconds=WINDOW_SECONDS
        )


# --------------------------------------------------
# EVENT WINDOW SUMMARY
# --------------------------------------------------

event_records = []

for event in event_windows:

    window = accepted[
        (accepted["created_at"] >= event["start"])
        & (accepted["created_at"] < event["end"])
    ]

    event_records.append({
        "window_type": "EVENT",
        "episode_id": event["episode_id"],
        "start": event["start"],
        "end": event["end"],
        "reading_count": len(window),
        "warning_count": int(
            window["warning_triggered"].sum()
        ),
        "confirmed_count": int(
            (
                window["warning_triggered"]
                & ~window["provisional"]
            ).sum()
        ),
        "provisional_count": int(
            (
                window["warning_triggered"]
                & window["provisional"]
            ).sum()
        ),
    })


# --------------------------------------------------
# CONTROL WINDOW SUMMARY
# --------------------------------------------------

control_records = []

for index, control in enumerate(
    control_candidates,
    start=1
):

    control_records.append({
        "window_type": "CONTROL",
        "episode_id": None,
        "start": control["start"],
        "end": control["end"],
        "reading_count": control["reading_count"],
        "warning_count": control["warning_count"],
        "confirmed_count": control["confirmed_count"],
        "provisional_count": control["provisional_count"],
    })


# --------------------------------------------------
# COMBINE AND SAVE
# --------------------------------------------------

output = pd.DataFrame(
    event_records + control_records
)

output.to_csv(
    OUTPUT_PATH,
    index=False
)


# --------------------------------------------------
# REPORT
# --------------------------------------------------

event_data = output[
    output["window_type"] == "EVENT"
]

control_data = output[
    output["window_type"] == "CONTROL"
]

def calculate_warning_rate(frame):

    total = frame["reading_count"].sum()

    warnings = frame["warning_count"].sum()

    if total == 0:
        return 0.0

    return warnings / total * 100


event_rate = calculate_warning_rate(event_data)

control_rate = calculate_warning_rate(control_data)

print("\n========== RESULTS ==========")

print("Event windows:", len(event_data))
print("Eligible control windows:", len(control_data))

print(
    "Event accepted readings:",
    int(event_data["reading_count"].sum())
)

print(
    "Control accepted readings:",
    int(control_data["reading_count"].sum())
)

print(
    "Event warning readings:",
    int(event_data["warning_count"].sum())
)

print(
    "Control warning readings:",
    int(control_data["warning_count"].sum())
)

print(
    f"Event warning rate: {event_rate:.2f}%"
)

print(
    f"Control warning rate: {control_rate:.2f}%"
)

print(
    f"Difference: {event_rate - control_rate:.2f} percentage points"
)

print("\nOutput saved:", OUTPUT_PATH)

print("\nPASS: Non-episode control analysis completed")
