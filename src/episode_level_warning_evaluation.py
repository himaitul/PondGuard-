
"""
PondGuard Episode-Level Warning Evaluation

Evaluates whether the PondGuard Agent generated warnings
within two minutes before each verified persistent low-DO episode.

Dataset scope:
Evaluation Segment 31

Episode definition:
- DO below 2.0
- At least 5 consecutive readings
- Maximum 60 seconds between readings

Warning evaluation:
- Look-back window: 2 minutes before episode start
- Confirmed and provisional warnings are reported separately

This is retrospective warning detection evaluation.
It does not establish predictive accuracy.
"""

from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

DATASET_FILE = OUTPUT_DIR / "pondguard_evaluation_segment31.csv"
WARNING_FILE = OUTPUT_DIR / "pondguard_evaluation_results.csv"

OUTPUT_FILE = OUTPUT_DIR / "episode_level_warning_evaluation.csv"

DO_THRESHOLD = 2.0
MIN_READINGS = 5
MAX_GAP_SECONDS = 60
WARNING_LOOKBACK_MINUTES = 2


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

def load_data():

    dataset = pd.read_csv(DATASET_FILE)
    warnings = pd.read_csv(WARNING_FILE)

    dataset["created_at"] = pd.to_datetime(
        dataset["created_at"],
        errors="coerce"
    )

    warnings["created_at"] = pd.to_datetime(
        warnings["created_at"],
        errors="coerce"
    )

    dataset["DO"] = pd.to_numeric(
        dataset["DO"],
        errors="coerce"
    )

    warnings = warnings.dropna(
        subset=["created_at"]
    )

    dataset = dataset.dropna(
        subset=["created_at", "DO"]
    )

    dataset = dataset.sort_values(
        "created_at"
    ).reset_index(drop=True)

    warnings = warnings.sort_values(
        "created_at"
    ).reset_index(drop=True)

    return dataset, warnings


# --------------------------------------------------
# DETECT VERIFIED EPISODES
# --------------------------------------------------

def detect_episodes(dataset):

    dataset = dataset.copy()

    dataset["time_gap"] = (
        dataset["created_at"].diff().dt.total_seconds()
    )

    dataset["low_do"] = (
        dataset["DO"] < DO_THRESHOLD
    )

    dataset["new_group"] = (
        (~dataset["low_do"])
        | (dataset["time_gap"] > MAX_GAP_SECONDS)
    )

    dataset["group_id"] = (
        dataset["new_group"].cumsum()
    )

    low_data = dataset[
        dataset["low_do"]
    ]

    episodes = []

    for group_id, group in low_data.groupby("group_id"):

        if len(group) < MIN_READINGS:
            continue

        episodes.append({
            "episode_id": len(episodes) + 1,
            "start_time": group["created_at"].iloc[0],
            "end_time": group["created_at"].iloc[-1],
            "reading_count": len(group),
            "minimum_do": group["DO"].min(),
            "maximum_do": group["DO"].max(),
            "duration_seconds": (
                group["created_at"].iloc[-1]
                - group["created_at"].iloc[0]
            ).total_seconds()
        })

    return pd.DataFrame(episodes)


# --------------------------------------------------
# EVALUATE WARNINGS BEFORE EACH EPISODE
# --------------------------------------------------

def evaluate_episodes(episodes, warnings):

    results = []

    for _, episode in episodes.iterrows():

        episode_start = episode["start_time"]

        window_start = (
            episode_start
            - pd.Timedelta(
                minutes=WARNING_LOOKBACK_MINUTES
            )
        )

        window = warnings[
            (warnings["created_at"] >= window_start)
            & (warnings["created_at"] < episode_start)
            & (warnings["processing_status"] == "ACCEPTED")
        ].copy()

        confirmed = window[
            window["warning_state"] == "CONFIRMED_WARNING"
        ]

        provisional = window[
            window["warning_state"] == "PROVISIONAL_WARNING"
        ]

        all_warnings = window[
            window["warning_triggered"].astype(str).str.lower()
            .isin(["true", "1"])
        ]

        first_warning = None

        if not all_warnings.empty:

            first_warning = all_warnings[
                "created_at"
            ].min()

        results.append({

            "episode_id": episode["episode_id"],

            "start_time": episode_start,

            "end_time": episode["end_time"],

            "reading_count": episode["reading_count"],

            "minimum_do": episode["minimum_do"],

            "duration_seconds": episode["duration_seconds"],

            "warning_window_start": window_start,

            "warning_readings_in_window": len(all_warnings),

            "confirmed_warning_readings": len(confirmed),

            "provisional_warning_readings": len(provisional),

            "warning_detected": not all_warnings.empty,

            "confirmed_warning_detected": not confirmed.empty,

            "provisional_warning_detected": not provisional.empty,

            "first_warning_time": first_warning,

            "warning_lead_seconds": (
                (episode_start - first_warning).total_seconds()
                if first_warning is not None
                else None
            )
        })

    return pd.DataFrame(results)


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("\n========== PONDGUARD EPISODE WARNING EVALUATION ==========")

    dataset, warnings = load_data()

    print("Dataset readings:", len(dataset))
    print("Warning result readings:", len(warnings))

    episodes = detect_episodes(dataset)

    print("Verified episodes:", len(episodes))

    results = evaluate_episodes(
        episodes,
        warnings
    )

    if results.empty:
        raise RuntimeError("No qualifying episodes found")

    results.to_csv(
        OUTPUT_FILE,
        index=False
    )

    total = len(results)

    detected = int(
        results["warning_detected"].sum()
    )

    confirmed_detected = int(
        results["confirmed_warning_detected"].sum()
    )

    provisional_detected = int(
        results["provisional_warning_detected"].sum()
    )

    missed = total - detected

    print("\n========== EPISODE WARNING RESULTS ==========")

    print("Total verified episodes:", total)

    print("Episodes with any warning:", detected)

    print("Episodes with confirmed warning:", confirmed_detected)

    print("Episodes with provisional warning:", provisional_detected)

    print("Episodes without warning:", missed)

    print(
        "Warning coverage (%):",
        round((detected / total) * 100, 2)
    )

    print(
        "Confirmed warning coverage (%):",
        round((confirmed_detected / total) * 100, 2)
    )

    print(
        "Provisional warning coverage (%):",
        round((provisional_detected / total) * 100, 2)
    )

    lead_times = results[
        results["warning_detected"]
    ]["warning_lead_seconds"].dropna()

    if not lead_times.empty:

        print("\nAverage warning lead time (seconds):",
              round(lead_times.mean(), 2))

        print("Median warning lead time (seconds):",
              round(lead_times.median(), 2))

    print("\nResults saved:", OUTPUT_FILE)

    print("\nIMPORTANT:")
    print("This is retrospective warning coverage,")
    print("not proof of predictive accuracy.")

    assert total == 53, (
        f"Expected 53 verified episodes, found {total}"
    )

    print("\nPASS: Episode-level warning evaluation completed")


if __name__ == "__main__":
    main()
