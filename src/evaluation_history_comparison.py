
"""
PondGuard Evaluation History Comparison

Compares the original sensor-flag history behavior with
the corrected trusted-history behavior.

Old logic:
- Carries flags from every dataset row, including rejected rows.

New logic:
- Preserves flags only from accepted readings.
- Resets trusted flags after rejected readings.
"""

from pathlib import Path

import pandas as pd

from warning_policy import (
    WARNING_DROP_THRESHOLD,
    MAX_ALLOWED_GAP_SECONDS
)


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


def parse_bool(value):
    """Convert CSV boolean values safely."""

    if pd.isna(value):
        return False

    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in {
        "true", "1", "yes"
    }


def main():

    print("\n========== HISTORY LOGIC COMPARISON ==========")

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    if not RESULTS_PATH.exists():
        raise FileNotFoundError(RESULTS_PATH)

    dataset = pd.read_csv(DATASET_PATH)
    results = pd.read_csv(RESULTS_PATH)

    dataset["created_at"] = pd.to_datetime(
        dataset["created_at"]
    )

    results["created_at"] = pd.to_datetime(
        results["created_at"]
    )

    required_dataset_columns = {
        "created_at",
        "DO",
        "previous_DO",
        "previous_gap",
        "rapid_change",
        "suspected_spike"
    }

    required_result_columns = {
        "created_at",
        "processing_status",
        "warning_state",
        "provisional"
    }

    missing_dataset = (
        required_dataset_columns - set(dataset.columns)
    )

    missing_results = (
        required_result_columns - set(results.columns)
    )

    if missing_dataset or missing_results:
        raise ValueError(
            f"Missing dataset columns: {missing_dataset}\n"
            f"Missing result columns: {missing_results}"
        )

    merged = dataset.merge(
        results[
            [
                "created_at",
                "processing_status",
                "warning_state",
                "provisional"
            ]
        ],
        on="created_at",
        how="inner",
        validate="one_to_one"
    )

    merged = merged.sort_values(
        "created_at"
    ).reset_index(drop=True)

    if len(merged) != len(dataset):
        raise ValueError(
            "Dataset and evaluation results do not match."
        )

    # Old history carries the immediately previous row's flags.
    old_previous_rapid = False
    old_previous_spike = False

    # New history contains only trusted accepted-row flags.
    new_previous_rapid = False
    new_previous_spike = False

    old_provisional = 0
    new_provisional = 0

    old_confirmed = 0
    new_confirmed = 0

    old_warning_count = 0
    new_warning_count = 0

    old_only_rows = []
    new_only_rows = []

    for _, row in merged.iterrows():

        status = str(
            row["processing_status"]
        ).strip().upper()

        current_rapid = parse_bool(
            row["rapid_change"]
        )

        current_spike = parse_bool(
            row["suspected_spike"]
        )

        previous_do = float(row["previous_DO"])
        current_do = float(row["DO"])
        gap_seconds = float(row["previous_gap"])

        if status == "ACCEPTED":

            do_drop = previous_do - current_do

            valid_warning_interval = (
                0 < gap_seconds <= MAX_ALLOWED_GAP_SECONDS
            )

            warning_triggered = (
                valid_warning_interval
                and do_drop >= WARNING_DROP_THRESHOLD
            )

            if warning_triggered:

                old_warning_count += 1
                new_warning_count += 1

                old_suspicious = (
                    old_previous_rapid
                    or old_previous_spike
                    or current_rapid
                    or current_spike
                )

                new_suspicious = (
                    new_previous_rapid
                    or new_previous_spike
                    or current_rapid
                    or current_spike
                )

                old_is_provisional = old_suspicious
                new_is_provisional = new_suspicious

                if old_is_provisional:
                    old_provisional += 1
                else:
                    old_confirmed += 1

                if new_is_provisional:
                    new_provisional += 1
                else:
                    new_confirmed += 1

                if old_is_provisional and not new_is_provisional:
                    old_only_rows.append(
                        row["created_at"]
                    )

                if new_is_provisional and not old_is_provisional:
                    new_only_rows.append(
                        row["created_at"]
                    )

            # Accepted readings update both histories.
            old_previous_rapid = current_rapid
            old_previous_spike = current_spike

            new_previous_rapid = current_rapid
            new_previous_spike = current_spike

        elif status == "REJECTED":

            # Old behavior: rejected row flags remain in history.
            old_previous_rapid = current_rapid
            old_previous_spike = current_spike

            # Corrected behavior: rejected flags are discarded.
            new_previous_rapid = False
            new_previous_spike = False

        else:
            raise ValueError(
                f"Unknown processing status: {status}"
            )

    saved_provisional = int(
        merged["provisional"]
        .fillna(False)
        .map(parse_bool)
        .sum()
    )

    print("\n========== OLD HISTORY LOGIC ==========")
    print("Warning detections:", old_warning_count)
    print("Provisional warnings:", old_provisional)
    print("Confirmed warnings:", old_confirmed)

    print("\n========== NEW TRUSTED HISTORY LOGIC ==========")
    print("Warning detections:", new_warning_count)
    print("Provisional warnings:", new_provisional)
    print("Confirmed warnings:", new_confirmed)

    print("\n========== COMPARISON ==========")
    print(
        "Old-only provisional classifications:",
        len(old_only_rows)
    )
    print(
        "New-only provisional classifications:",
        len(new_only_rows)
    )
    print(
        "Provisional reduction:",
        old_provisional - new_provisional
    )

    print("\n========== SAVED RUNNER VALIDATION ==========")
    print("Saved runner provisional warnings:", saved_provisional)

    if saved_provisional == new_provisional:
        print(
            "PASS: New history replay matches saved runner."
        )
    else:
        print(
            "WARNING: New history replay does not match saved runner."
        )

    print("\nFIRST 10 OLD-ONLY ROWS:")

    for timestamp in old_only_rows[:10]:
        print(timestamp)

    print("\n========== COMPARISON COMPLETED ==========")


if __name__ == "__main__":
    main()
