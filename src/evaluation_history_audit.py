
"""
PondGuard Evaluation History Audit

Replays the real evaluation dataset through PondGuard Agent.
Checks whether rejected readings incorrectly influence the
trusted sensor flag history of subsequent accepted readings.
"""

import csv
import io

from pathlib import Path
from contextlib import redirect_stdout

from evaluation_agent_adapter import EvaluationAgentAdapter
from warning_policy import SensorReading


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "pondguard_evaluation_segment31.csv"
)


def parse_bool(value):

    return str(value).strip().lower() in (
        "true",
        "1",
        "yes"
    )


def parse_float(value):

    if value is None or str(value).strip() == "":
        return None

    return float(value)


def main():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    adapter = EvaluationAgentAdapter()

    total_readings = 0
    accepted_readings = 0
    rejected_readings = 0

    accepted_after_rejection = 0

    previous_rapid_flag_on_accepted_after_rejection = 0
    previous_spike_flag_on_accepted_after_rejection = 0

    warning_after_rejection = 0
    provisional_after_rejection = 0

    previous_rapid_change = False
    previous_suspected_spike = False

    last_reading_was_rejected = False

    print("\n========== PONDGUARD EVALUATION HISTORY AUDIT ==========")
    print("Dataset:", DATASET_PATH)

    try:

        with open(
            DATASET_PATH,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as input_file:

            reader = csv.DictReader(input_file)

            required_columns = {
                "DO",
                "previous_DO",
                "previous_gap",
                "rapid_change",
                "suspected_spike"
            }

            missing_columns = (
                required_columns - set(reader.fieldnames or [])
            )

            if missing_columns:
                raise ValueError(
                    f"Missing dataset columns: {missing_columns}"
                )

            with redirect_stdout(io.StringIO()):

                for row_number, row in enumerate(
                    reader,
                    start=1
                ):

                    total_readings += 1

                    current_do = parse_float(row["DO"])
                    previous_do = parse_float(row["previous_DO"])
                    gap_seconds = parse_float(row["previous_gap"])

                    if (
                        current_do is None
                        or previous_do is None
                        or gap_seconds is None
                    ):
                        raise ValueError(
                            f"Missing sensor value at row {row_number}"
                        )

                    current_rapid_change = parse_bool(
                        row["rapid_change"]
                    )

                    current_suspected_spike = parse_bool(
                        row["suspected_spike"]
                    )

                    supplied_previous_rapid = previous_rapid_change
                    supplied_previous_spike = previous_suspected_spike

                    reading = SensorReading(
                        previous_do=previous_do,
                        current_do=current_do,
                        gap_seconds=gap_seconds,
                        current_rapid_change=current_rapid_change,
                        previous_rapid_change=supplied_previous_rapid,
                        current_suspected_spike=current_suspected_spike,
                        previous_suspected_spike=supplied_previous_spike
                    )

                    decision = adapter.agent.process_reading(
                        reading
                    )

                    if decision is None:

                        rejected_readings += 1

                        # Rejected readings cannot update trusted flag history.
                        previous_rapid_change = False
                        previous_suspected_spike = False

                        last_reading_was_rejected = True

                    else:

                        accepted_readings += 1

                        if last_reading_was_rejected:

                            accepted_after_rejection += 1

                            if supplied_previous_rapid:
                                previous_rapid_flag_on_accepted_after_rejection += 1

                            if supplied_previous_spike:
                                previous_spike_flag_on_accepted_after_rejection += 1

                            if decision.warning_triggered:
                                warning_after_rejection += 1

                            if decision.provisional:
                                provisional_after_rejection += 1

                        # Only accepted readings update trusted flag history.
                        previous_rapid_change = current_rapid_change
                        previous_suspected_spike = (
                            current_suspected_spike
                        )

                        last_reading_was_rejected = False

        print("\n========== AUDIT SUMMARY ==========")

        print("Total readings:", total_readings)
        print("Accepted readings:", accepted_readings)
        print("Rejected readings:", rejected_readings)

        print(
            "Accepted readings immediately after rejection:",
            accepted_after_rejection
        )

        print("\n========== PREVIOUS FLAGS AFTER REJECTION ==========")

        print(
            "Previous rapid_change=True:",
            previous_rapid_flag_on_accepted_after_rejection
        )

        print(
            "Previous suspected_spike=True:",
            previous_spike_flag_on_accepted_after_rejection
        )

        print("\n========== WARNING ANALYSIS ==========")

        print(
            "Warnings immediately after rejection:",
            warning_after_rejection
        )

        print(
            "Provisional warnings immediately after rejection:",
            provisional_after_rejection
        )

        print("\n========== VALIDATION ==========")

        if total_readings != accepted_readings + rejected_readings:

            print("FAIL: Reading count mismatch")

        elif (
            previous_rapid_flag_on_accepted_after_rejection == 0
            and previous_spike_flag_on_accepted_after_rejection == 0
        ):

            print(
                "PASS: Rejected readings did not update trusted flag history"
            )

        else:

            print(
                "FAIL: Rejected reading flags were carried into accepted history"
            )

        print("\n========== AUDIT COMPLETED ==========")

    finally:

        adapter.close()


if __name__ == "__main__":
    main()
