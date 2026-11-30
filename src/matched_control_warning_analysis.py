
"""
PondGuard Matched Control Window Analysis

Compares each episode's 2-minute pre-episode
warning window with a matched 2-minute control
window located 10 to 8 minutes before the episode.

Control windows are excluded if:
- They contain low-DO readings.
- They overlap any pre-episode warning window.
- They contain no accepted sensor readings.

This is an exploratory matched comparison,
not a validated predictive accuracy test.
"""

from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

DATASET_FILE = (
    OUTPUT_DIR / "pondguard_evaluation_segment31.csv"
)

WARNING_FILE = (
    OUTPUT_DIR / "pondguard_evaluation_results.csv"
)

EPISODE_FILE = (
    OUTPUT_DIR / "episode_level_warning_evaluation.csv"
)

OUTPUT_FILE = (
    OUTPUT_DIR / "matched_control_warning_analysis.csv"
)

DO_THRESHOLD = 2.0

WINDOW_DURATION_MINUTES = 2

CONTROL_OFFSET_MINUTES = 10


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

def load_data():

    dataset = pd.read_csv(DATASET_FILE)

    warnings = pd.read_csv(WARNING_FILE)

    episodes = pd.read_csv(EPISODE_FILE)

    dataset["created_at"] = pd.to_datetime(
        dataset["created_at"],
        errors="coerce"
    )

    warnings["created_at"] = pd.to_datetime(
        warnings["created_at"],
        errors="coerce"
    )

    episodes["start_time"] = pd.to_datetime(
        episodes["start_time"],
        errors="coerce"
    )

    episodes["warning_window_start"] = pd.to_datetime(
        episodes["warning_window_start"],
        errors="coerce"
    )

    dataset["DO"] = pd.to_numeric(
        dataset["DO"],
        errors="coerce"
    )

    dataset = dataset.dropna(
        subset=["created_at", "DO"]
    ).copy()

    warnings = warnings.dropna(
        subset=["created_at"]
    ).copy()

    episodes = episodes.dropna(
        subset=["start_time", "warning_window_start"]
    ).copy()

    warnings = warnings[
        warnings["processing_status"] == "ACCEPTED"
    ].copy()

    warnings["warning_triggered"] = (
        warnings["warning_triggered"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )

    return dataset, warnings, episodes


# --------------------------------------------------
# CHECK WINDOW OVERLAP
# --------------------------------------------------

def overlaps_episode_window(
    control_start,
    control_end,
    episodes
):

    for _, episode in episodes.iterrows():

        event_start = episode["start_time"]

        event_window_start = (
            event_start
            - pd.Timedelta(
                minutes=WINDOW_DURATION_MINUTES
            )
        )

        # Check whether two intervals overlap.
        if (
            control_start < event_start
            and control_end > event_window_start
        ):
            return True

    return False


# --------------------------------------------------
# ANALYZE ONE WINDOW
# --------------------------------------------------

def analyze_window(
    warnings,
    start_time,
    end_time
):

    window = warnings[
        (warnings["created_at"] >= start_time)
        & (warnings["created_at"] < end_time)
    ].copy()

    warning_count = int(
        window["warning_triggered"].sum()
    )

    confirmed_count = int(
        (
            window["warning_triggered"]
            & (
                window["warning_state"]
                == "CONFIRMED_WARNING"
            )
        ).sum()
    )

    provisional_count = int(
        (
            window["warning_triggered"]
            & (
                window["warning_state"]
                == "PROVISIONAL_WARNING"
            )
        ).sum()
    )

    return {
        "accepted_readings": len(window),
        "warning_readings": warning_count,
        "confirmed_warning_readings": confirmed_count,
        "provisional_warning_readings": provisional_count,
        "any_warning": warning_count > 0
    }


# --------------------------------------------------
# MATCH CONTROL WINDOWS
# --------------------------------------------------

def evaluate_matched_windows(
    dataset,
    warnings,
    episodes
):

    results = []

    dataset_start = dataset["created_at"].min()

    for _, episode in episodes.iterrows():

        episode_start = episode["start_time"]

        # Event window: 2 minutes immediately before episode.
        event_start = (
            episode_start
            - pd.Timedelta(
                minutes=WINDOW_DURATION_MINUTES
            )
        )

        event_end = episode_start

        # Control window: 10 to 8 minutes before episode.
        control_end = (
            episode_start
            - pd.Timedelta(
                minutes=CONTROL_OFFSET_MINUTES
                - WINDOW_DURATION_MINUTES
            )
        )

        control_start = (
            control_end
            - pd.Timedelta(
                minutes=WINDOW_DURATION_MINUTES
            )
        )

        # Reject controls outside dataset coverage.
        if control_start < dataset_start:
            continue

        # Reject controls overlapping another episode's
        # pre-episode window.
        if overlaps_episode_window(
            control_start,
            control_end,
            episodes
        ):
            continue

        # Reject controls containing low-DO observations.
        control_dataset = dataset[
            (dataset["created_at"] >= control_start)
            & (dataset["created_at"] < control_end)
        ]

        if control_dataset.empty:
            continue

        if (control_dataset["DO"] < DO_THRESHOLD).any():
            continue

        event_result = analyze_window(
            warnings,
            event_start,
            event_end
        )

        control_result = analyze_window(
            warnings,
            control_start,
            control_end
        )

        results.append({

            "episode_id": episode["episode_id"],

            "episode_start": episode_start,

            "event_window_readings": (
                event_result["accepted_readings"]
            ),

            "event_warning_readings": (
                event_result["warning_readings"]
            ),

            "event_confirmed_warnings": (
                event_result["confirmed_warning_readings"]
            ),

            "event_provisional_warnings": (
                event_result["provisional_warning_readings"]
            ),

            "event_any_warning": (
                event_result["any_warning"]
            ),

            "control_window_start": control_start,

            "control_window_end": control_end,

            "control_window_readings": (
                control_result["accepted_readings"]
            ),

            "control_warning_readings": (
                control_result["warning_readings"]
            ),

            "control_confirmed_warnings": (
                control_result["confirmed_warning_readings"]
            ),

            "control_provisional_warnings": (
                control_result["provisional_warning_readings"]
            ),

            "control_any_warning": (
                control_result["any_warning"]
            )
        })

    return pd.DataFrame(results)


# --------------------------------------------------
# PRINT SUMMARY
# --------------------------------------------------

def print_summary(results):

    print(
        "\n========== MATCHED CONTROL ANALYSIS =========="
    )

    total = len(results)

    print("Eligible matched episodes:", total)

    if total == 0:

        print(
            "No eligible matched control windows found."
        )

        return

    event_detected = int(
        results["event_any_warning"].sum()
    )

    control_detected = int(
        results["control_any_warning"].sum()
    )

    event_rate = event_detected / total * 100

    control_rate = control_detected / total * 100

    print(
        "Episodes with event-window warning:",
        event_detected
    )

    print(
        "Control windows with warning:",
        control_detected
    )

    print(
        "Event-window warning coverage (%):",
        round(event_rate, 2)
    )

    print(
        "Control-window warning coverage (%):",
        round(control_rate, 2)
    )

    print(
        "Difference (percentage points):",
        round(event_rate - control_rate, 2)
    )

    both = int(
        (
            results["event_any_warning"]
            & results["control_any_warning"]
        ).sum()
    )

    event_only = int(
        (
            results["event_any_warning"]
            & ~results["control_any_warning"]
        ).sum()
    )

    control_only = int(
        (
            ~results["event_any_warning"]
            & results["control_any_warning"]
        ).sum()
    )

    neither = int(
        (
            ~results["event_any_warning"]
            & ~results["control_any_warning"]
        ).sum()
    )

    print("\n========== PAIRED RESULTS ==========")

    print("Warning in both windows:", both)

    print("Warning only in event window:", event_only)

    print("Warning only in control window:", control_only)

    print("No warning in either window:", neither)


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print(
        "\n========== PONDGUARD MATCHED CONTROL EVALUATION =========="
    )

    dataset, warnings, episodes = load_data()

    print("Dataset readings:", len(dataset))

    print("Accepted warning readings:", len(warnings))

    print("Verified episodes:", len(episodes))

    results = evaluate_matched_windows(
        dataset,
        warnings,
        episodes
    )

    if results.empty:

        print(
            "\nWARNING: No eligible matched controls."
        )

        return

    results.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print_summary(results)

    print("\nResults saved:", OUTPUT_FILE)

    print("\nIMPORTANT:")

    print(
        "Control windows are exploratory comparison windows, "
        "not independently verified safe periods."
    )

    print(
        "No false-positive rate or predictive accuracy "
        "is claimed."
    )

    print(
        "\nPASS: Matched control analysis completed"
    )


if __name__ == "__main__":
    main()
