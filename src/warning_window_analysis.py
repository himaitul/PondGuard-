
"""
PondGuard Warning Window Analysis

Compares warning activity inside and outside the
two-minute pre-episode windows.

This analysis measures warning concentration.
It does NOT calculate an independently validated
false-positive rate.
"""

from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

WARNING_FILE = (
    OUTPUT_DIR / "pondguard_evaluation_results.csv"
)

EPISODE_FILE = (
    OUTPUT_DIR / "episode_level_warning_evaluation.csv"
)

OUTPUT_FILE = (
    OUTPUT_DIR / "warning_window_analysis.csv"
)


# --------------------------------------------------
# BOOLEAN CONVERSION
# --------------------------------------------------

def parse_bool(series):

    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

def load_data():

    if not WARNING_FILE.exists():
        raise FileNotFoundError(
            f"Warning file not found: {WARNING_FILE}"
        )

    if not EPISODE_FILE.exists():
        raise FileNotFoundError(
            f"Episode file not found: {EPISODE_FILE}"
        )

    warnings = pd.read_csv(WARNING_FILE)

    episodes = pd.read_csv(EPISODE_FILE)

    warnings["created_at"] = pd.to_datetime(
        warnings["created_at"],
        errors="coerce"
    )

    episodes["warning_window_start"] = pd.to_datetime(
        episodes["warning_window_start"],
        errors="coerce"
    )

    episodes["start_time"] = pd.to_datetime(
        episodes["start_time"],
        errors="coerce"
    )

    warnings = warnings.dropna(
        subset=["created_at"]
    ).copy()

    episodes = episodes.dropna(
        subset=[
            "warning_window_start",
            "start_time"
        ]
    ).copy()

    return warnings, episodes


# --------------------------------------------------
# CLASSIFY WARNING WINDOWS
# --------------------------------------------------

def classify_warning_windows(warnings, episodes):

    accepted = warnings[
        warnings["processing_status"] == "ACCEPTED"
    ].copy()

    accepted["warning_triggered_bool"] = parse_bool(
        accepted["warning_triggered"]
    )

    # Initially, all readings are outside episode windows.
    in_episode_window = pd.Series(
        False,
        index=accepted.index
    )

    # Mark readings inside any pre-episode window.
    for _, episode in episodes.iterrows():

        window_start = episode["warning_window_start"]

        episode_start = episode["start_time"]

        mask = (
            (accepted["created_at"] >= window_start)
            & (accepted["created_at"] < episode_start)
        )

        in_episode_window = (
            in_episode_window | mask
        )

    accepted["window_group"] = (
        "OUTSIDE_PRE_EPISODE_WINDOWS"
    )

    accepted.loc[
        in_episode_window,
        "window_group"
    ] = "PRE_EPISODE_WINDOW"

    return accepted


# --------------------------------------------------
# SUMMARIZE WARNING ACTIVITY
# --------------------------------------------------

def summarize_warning_activity(accepted):

    summaries = []

    for group_name, group in accepted.groupby(
        "window_group"
    ):

        # Keep warning readings only.
        triggered = group[
            group["warning_triggered_bool"]
        ].copy()

        # Both filters now use the same DataFrame index.
        confirmed = triggered[
            triggered["warning_state"]
            == "CONFIRMED_WARNING"
        ]

        provisional = triggered[
            triggered["warning_state"]
            == "PROVISIONAL_WARNING"
        ]

        total_readings = len(group)

        warning_readings = len(triggered)

        warning_rate = (
            warning_readings / total_readings * 100
            if total_readings > 0
            else 0
        )

        summaries.append({

            "window_group": group_name,

            "accepted_readings": total_readings,

            "warning_readings": warning_readings,

            "confirmed_warning_readings": len(
                confirmed
            ),

            "provisional_warning_readings": len(
                provisional
            ),

            "warning_reading_rate_percent": round(
                warning_rate,
                2
            )
        })

    return pd.DataFrame(summaries)


# --------------------------------------------------
# SAVE RESULTS
# --------------------------------------------------

def save_results(result):

    result.to_csv(
        OUTPUT_FILE,
        index=False
    )


# --------------------------------------------------
# PRINT RESULTS
# --------------------------------------------------

def print_results(result):

    print(
        "\n========== WARNING WINDOW ANALYSIS =========="
    )

    for _, row in result.iterrows():

        print(
            "\nGroup:",
            row["window_group"]
        )

        print(
            "Accepted readings:",
            row["accepted_readings"]
        )

        print(
            "Warning readings:",
            row["warning_readings"]
        )

        print(
            "Confirmed warning readings:",
            row["confirmed_warning_readings"]
        )

        print(
            "Provisional warning readings:",
            row["provisional_warning_readings"]
        )

        print(
            "Warning reading rate (%):",
            row["warning_reading_rate_percent"]
        )

    print(
        "\nResults saved:",
        OUTPUT_FILE
    )

    print("\nIMPORTANT:")

    print(
        "Outside-window warnings are not automatically "
        "false positives."
    )

    print(
        "Independent safe/unsafe labels are required "
        "for a true false-positive rate."
    )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print(
        "\n========== PONDGUARD WARNING WINDOW ANALYSIS =========="
    )

    warnings, episodes = load_data()

    print(
        "Total warning result readings:",
        len(warnings)
    )

    print(
        "Verified episodes:",
        len(episodes)
    )

    accepted = classify_warning_windows(
        warnings,
        episodes
    )

    print(
        "Accepted readings:",
        len(accepted)
    )

    result = summarize_warning_activity(
        accepted
    )

    save_results(result)

    print_results(result)

    print(
        "\nPASS: Warning window analysis completed"
    )


if __name__ == "__main__":
    main()
