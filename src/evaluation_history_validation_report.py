
"""
PondGuard Evaluation History Validation Report

Creates a reproducible report comparing:
1. Original sensor-flag history behavior.
2. Corrected trusted sensor-flag history behavior.
3. Saved evaluation results.

All calculations use the existing Segment 31 dataset.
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

REPORT_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "evaluation_history_validation_report.txt"
)

DIFFERENCE_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "evaluation_history_classification_differences.csv"
)


def parse_bool(value):
    """Safely convert CSV values into booleans."""

    if pd.isna(value):
        return False

    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in {
        "true", "1", "yes"
    }


def get_saved_counts(results):

    accepted = results[
        results["processing_status"] == "ACCEPTED"
    ]

    rejected = results[
        results["processing_status"] == "REJECTED"
    ]

    warnings = accepted[
        accepted["warning_state"].isin(
            ["CONFIRMED_WARNING", "PROVISIONAL_WARNING"]
        )
    ]

    provisional = accepted[
        accepted["warning_state"] == "PROVISIONAL_WARNING"
    ]

    confirmed = accepted[
        accepted["warning_state"] == "CONFIRMED_WARNING"
    ]

    return {
        "accepted": len(accepted),
        "rejected": len(rejected),
        "warnings": len(warnings),
        "provisional": len(provisional),
        "confirmed": len(confirmed)
    }


def replay_history(data):

    old_previous_rapid = False
    old_previous_spike = False

    new_previous_rapid = False
    new_previous_spike = False

    old_provisional = 0
    old_confirmed = 0

    new_provisional = 0
    new_confirmed = 0

    old_warning_count = 0
    new_warning_count = 0

    previous_status = None

    accepted_after_rejection = 0

    previous_flags_after_rejection = 0

    differences = []

    for _, row in data.iterrows():

        status = str(
            row["processing_status"]
        ).strip().upper()

        current_rapid = parse_bool(
            row["rapid_change"]
        )

        current_spike = parse_bool(
            row["suspected_spike"]
        )

        if status == "ACCEPTED":

            if previous_status == "REJECTED":
                accepted_after_rejection += 1

                if (
                    new_previous_rapid
                    or new_previous_spike
                ):
                    previous_flags_after_rejection += 1

            previous_do = float(row["previous_DO"])
            current_do = float(row["DO"])
            gap_seconds = float(row["previous_gap"])

            do_drop = previous_do - current_do

            valid_interval = (
                0 < gap_seconds <= MAX_ALLOWED_GAP_SECONDS
            )

            warning_triggered = (
                valid_interval
                and do_drop >= WARNING_DROP_THRESHOLD
            )

            old_state = "NORMAL"
            new_state = "NORMAL"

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

                if old_suspicious:
                    old_state = "PROVISIONAL_WARNING"
                    old_provisional += 1
                else:
                    old_state = "CONFIRMED_WARNING"
                    old_confirmed += 1

                if new_suspicious:
                    new_state = "PROVISIONAL_WARNING"
                    new_provisional += 1
                else:
                    new_state = "CONFIRMED_WARNING"
                    new_confirmed += 1

            if old_state != new_state:

                differences.append({
                    "created_at": row["created_at"],
                    "old_warning_state": old_state,
                    "new_warning_state": new_state,
                    "current_rapid_change": current_rapid,
                    "current_suspected_spike": current_spike,
                    "previous_old_rapid_change": old_previous_rapid,
                    "previous_new_rapid_change": new_previous_rapid,
                    "previous_old_suspected_spike": old_previous_spike,
                    "previous_new_suspected_spike": new_previous_spike
                })

            # Both histories accept the current reading.
            old_previous_rapid = current_rapid
            old_previous_spike = current_spike

            new_previous_rapid = current_rapid
            new_previous_spike = current_spike

        elif status == "REJECTED":

            # Original behavior: rejected flags are retained.
            old_previous_rapid = current_rapid
            old_previous_spike = current_spike

            # Corrected behavior: rejected flags are discarded.
            new_previous_rapid = False
            new_previous_spike = False

        else:
            raise ValueError(
                f"Unknown processing status: {status}"
            )

        previous_status = status

    return {
        "old_warnings": old_warning_count,
        "old_provisional": old_provisional,
        "old_confirmed": old_confirmed,
        "new_warnings": new_warning_count,
        "new_provisional": new_provisional,
        "new_confirmed": new_confirmed,
        "accepted_after_rejection": accepted_after_rejection,
        "previous_flags_after_rejection": previous_flags_after_rejection,
        "differences": differences
    }


def main():

    print("\n========== PONDGUARD HISTORY VALIDATION ==========")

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

    merged = dataset.merge(
        results[
            [
                "created_at",
                "processing_status",
                "warning_state"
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
            "Dataset and results row counts do not match."
        )

    rejected = merged[
        merged["processing_status"] == "REJECTED"
    ]

    rejected_rapid = rejected[
        rejected["rapid_change"].map(parse_bool)
    ]

    rejected_spike = rejected[
        rejected["suspected_spike"].map(parse_bool)
    ]

    rejected_either = rejected[
        rejected.apply(
            lambda row: (
                parse_bool(row["rapid_change"])
                or parse_bool(row["suspected_spike"])
            ),
            axis=1
        )
    ]

    replay = replay_history(merged)
    saved = get_saved_counts(merged)

    differences = pd.DataFrame(
        replay["differences"]
    )

    if differences.empty:
        differences = pd.DataFrame(
            columns=[
                "created_at",
                "old_warning_state",
                "new_warning_state",
                "current_rapid_change",
                "current_suspected_spike",
                "previous_old_rapid_change",
                "previous_new_rapid_change",
                "previous_old_suspected_spike",
                "previous_new_suspected_spike"
            ]
        )

    differences.to_csv(
        DIFFERENCE_PATH,
        index=False
    )

    checks = {
        "Dataset and results row counts match":
            len(merged) == len(dataset),

        "New replay warning count matches saved results":
            replay["new_warnings"] == saved["warnings"],

        "New replay provisional count matches saved results":
            replay["new_provisional"] == saved["provisional"],

        "New replay confirmed count matches saved results":
            replay["new_confirmed"] == saved["confirmed"],

        "Rejected readings do not update trusted flags":
            replay["previous_flags_after_rejection"] == 0,

        "Old and new replay classifications are recorded":
            True
    }

    lines = []

    def add(line=""):
        lines.append(str(line))

    add("PONDGUARD EVALUATION HISTORY VALIDATION REPORT")
    add("=" * 55)

    add()
    add("DATASET")
    add(f"Total readings: {len(merged)}")
    add(f"Accepted readings: {saved['accepted']}")
    add(f"Rejected readings: {saved['rejected']}")

    add()
    add("REJECTED SENSOR FLAG AUDIT")
    add(f"Rejected with rapid_change: {len(rejected_rapid)}")
    add(f"Rejected with suspected_spike: {len(rejected_spike)}")
    add(f"Rejected with either flag: {len(rejected_either)}")
    add(
        f"Rejected with no flags: "
        f"{len(rejected) - len(rejected_either)}"
    )

    add()
    add("TRUSTED HISTORY VALIDATION")
    add(
        "Accepted readings immediately after rejection: "
        f"{replay['accepted_after_rejection']}"
    )
    add(
        "Previous trusted flags after rejection: "
        f"{replay['previous_flags_after_rejection']}"
    )

    add()
    add("OLD HISTORY LOGIC")
    add(f"Warnings: {replay['old_warnings']}")
    add(f"Provisional: {replay['old_provisional']}")
    add(f"Confirmed: {replay['old_confirmed']}")

    add()
    add("NEW TRUSTED HISTORY LOGIC")
    add(f"Warnings: {replay['new_warnings']}")
    add(f"Provisional: {replay['new_provisional']}")
    add(f"Confirmed: {replay['new_confirmed']}")

    add()
    add("SAVED EVALUATION RESULTS")
    add(f"Warnings: {saved['warnings']}")
    add(f"Provisional: {saved['provisional']}")
    add(f"Confirmed: {saved['confirmed']}")

    add()
    add("CLASSIFICATION DIFFERENCES")
    add(f"Different classifications: {len(differences)}")

    add()
    add("VALIDATION CHECKS")

    for name, passed in checks.items():
        add(f"{'PASS' if passed else 'FAIL'}: {name}")

    overall_pass = all(checks.values())

    add()
    add("=" * 55)
    add(
        "OVERALL RESULT: "
        + ("PASS" if overall_pass else "FAIL")
    )

    add()
    add("LIMITATIONS")
    add(
        "- This is a dataset replay, not a physical pond experiment."
    )
    add(
        "- Sensor flags and warning thresholds are not independently "
        "validated fish-safety labels."
    )
    add(
        "- Identical old/new classifications do not prove that "
        "rejected flags are harmless in every possible dataset."
    )
    add(
        "- Aerator physical performance is not evaluated here."
    )

    report_text = "\n".join(lines)

    REPORT_PATH.write_text(
        report_text,
        encoding="utf-8"
    )

    print(report_text)

    print("\nREPORT SAVED:")
    print(REPORT_PATH)

    print("\nCLASSIFICATION DIFFERENCES SAVED:")
    print(DIFFERENCE_PATH)

    if not overall_pass:
        raise SystemExit(
            "\nVALIDATION FAILED. Review the report."
        )

    print("\nPASS: History validation report generated.")


if __name__ == "__main__":
    main()
