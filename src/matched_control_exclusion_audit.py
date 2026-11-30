
"""
PondGuard Matched Control Exclusion Audit

Identifies why candidate control windows are excluded.

Exclusion reasons:
1. Control window starts before dataset coverage.
2. Control window has no sensor readings.
3. Control window overlaps a pre-episode warning window.
4. Control window contains low-DO readings.
5. Eligible control window.

Each episode receives exactly one primary status.
"""

from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

DATASET_FILE = OUTPUT_DIR / "pondguard_evaluation_segment31.csv"
EPISODE_FILE = OUTPUT_DIR / "episode_level_warning_evaluation.csv"

OUTPUT_FILE = OUTPUT_DIR / "matched_control_exclusion_audit.csv"

DO_THRESHOLD = 2.0
WINDOW_MINUTES = 2
CONTROL_OFFSET_MINUTES = 10


def load_data():

    dataset = pd.read_csv(DATASET_FILE)
    episodes = pd.read_csv(EPISODE_FILE)

    dataset["created_at"] = pd.to_datetime(
        dataset["created_at"],
        errors="coerce"
    )

    episodes["start_time"] = pd.to_datetime(
        episodes["start_time"],
        errors="coerce"
    )

    episodes = episodes.dropna(
        subset=["start_time"]
    ).copy()

    dataset["DO"] = pd.to_numeric(
        dataset["DO"],
        errors="coerce"
    )

    dataset = dataset.dropna(
        subset=["created_at", "DO"]
    ).sort_values("created_at").reset_index(drop=True)

    return dataset, episodes


def overlaps_any_episode_window(
    control_start,
    control_end,
    episodes
):

    for _, other in episodes.iterrows():

        event_start = other["start_time"]

        event_window_start = (
            event_start
            - pd.Timedelta(minutes=WINDOW_MINUTES)
        )

        if (
            control_start < event_start
            and control_end > event_window_start
        ):
            return True

    return False


def audit_controls(dataset, episodes):

    dataset_start = dataset["created_at"].min()
    dataset_end = dataset["created_at"].max()

    results = []

    for _, episode in episodes.iterrows():

        episode_start = episode["start_time"]

        control_end = (
            episode_start
            - pd.Timedelta(
                minutes=CONTROL_OFFSET_MINUTES - WINDOW_MINUTES
            )
        )

        control_start = (
            control_end
            - pd.Timedelta(minutes=WINDOW_MINUTES)
        )

        control_data = dataset[
            (dataset["created_at"] >= control_start)
            & (dataset["created_at"] < control_end)
        ]

        reason = "ELIGIBLE"

        if (
            control_start < dataset_start
            or control_end > dataset_end
        ):
            reason = "OUTSIDE_DATASET_COVERAGE"

        elif control_data.empty:
            reason = "NO_SENSOR_READINGS"

        elif overlaps_any_episode_window(
            control_start,
            control_end,
            episodes
        ):
            reason = "OVERLAPS_EPISODE_WARNING_WINDOW"

        elif (control_data["DO"] < DO_THRESHOLD).any():
            reason = "CONTAINS_LOW_DO_READINGS"

        results.append({

            "episode_id": episode["episode_id"],

            "episode_start": episode_start,

            "control_start": control_start,

            "control_end": control_end,

            "control_reading_count": len(control_data),

            "control_minimum_do": (
                control_data["DO"].min()
                if not control_data.empty
                else None
            ),

            "exclusion_status": reason

        })

    return pd.DataFrame(results)


def main():

    print(
        "\n========== MATCHED CONTROL EXCLUSION AUDIT =========="
    )

    dataset, episodes = load_data()

    print("Dataset readings:", len(dataset))
    print("Candidate episodes:", len(episodes))

    results = audit_controls(
        dataset,
        episodes
    )

    results.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\n========== EXCLUSION COUNTS ==========")

    counts = (
        results["exclusion_status"]
        .value_counts()
    )

    for status, count in counts.items():

        print(f"{status}: {count}")

    print("\nTotal candidate episodes:", len(results))

    print(
        "Eligible:",
        int((results["exclusion_status"] == "ELIGIBLE").sum())
    )

    print(
        "\nDetailed audit saved:",
        OUTPUT_FILE
    )

    print(
        "\nPASS: Matched control exclusion audit completed"
    )


if __name__ == "__main__":
    main()
