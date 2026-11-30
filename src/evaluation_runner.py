
"""
PondGuard Real-World Dataset Evaluation Runner

Processes the evaluation dataset through the actual
PondGuard Agent and records accepted and rejected readings.

Rejected readings cannot update trusted sensor flag history.
Production files remain isolated.
"""

import csv
import io

from pathlib import Path
from collections import Counter
from contextlib import redirect_stdout

from evaluation_agent_adapter import EvaluationAgentAdapter
from warning_policy import SensorReading


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "pondguard_evaluation_segment31.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "pondguard_evaluation_results.csv"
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

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    adapter = EvaluationAgentAdapter()

    action_counts = Counter()

    total_readings = 0
    accepted_readings = 0
    rejected_readings = 0

    warning_count = 0
    provisional_count = 0
    aerator_on_count = 0
    safety_override_count = 0

    # Trusted sensor flag history.
    previous_rapid_change = False
    previous_suspected_spike = False

    output_fields = [
        "created_at",
        "current_do",
        "previous_do",
        "gap_seconds",
        "processing_status",
        "warning_state",
        "warning_triggered",
        "provisional",
        "agent_action",
        "aerator_on",
        "persistent_low_do_override",
        "decision_reason"
    ]

    print("\n========== PONDGUARD DATASET EVALUATION ==========")
    print("Dataset:", DATASET_PATH)
    print("Output:", OUTPUT_PATH)

    try:

        with open(
            DATASET_PATH,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as input_file:

            reader = csv.DictReader(input_file)

            required_columns = {
                "created_at",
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

            with open(
                OUTPUT_PATH,
                "w",
                newline="",
                encoding="utf-8"
            ) as output_file:

                writer = csv.DictWriter(
                    output_file,
                    fieldnames=output_fields
                )

                writer.writeheader()

                # Suppress individual Agent messages during replay.
                with redirect_stdout(io.StringIO()):

                    for row_number, row in enumerate(
                        reader,
                        start=1
                    ):

                        current_do = parse_float(row["DO"])

                        previous_do = parse_float(
                            row["previous_DO"]
                        )

                        gap_seconds = parse_float(
                            row["previous_gap"]
                        )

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

                        reading = SensorReading(
                            previous_do=previous_do,
                            current_do=current_do,
                            gap_seconds=gap_seconds,
                            current_rapid_change=current_rapid_change,
                            previous_rapid_change=previous_rapid_change,
                            current_suspected_spike=current_suspected_spike,
                            previous_suspected_spike=previous_suspected_spike
                        )

                        decision = adapter.agent.process_reading(
                            reading
                        )

                        agent_action = (
                            adapter.agent.last_agent_action
                        )

                        aerator_on = (
                            adapter.agent.aerator.status.is_on
                        )

                        if decision is None:

                            processing_status = "REJECTED"
                            warning_state = "NOT_EVALUATED"
                            warning_triggered = False
                            provisional = False
                            persistent_override = False

                            decision_reason = (
                                "Reading rejected by Agent validation"
                            )

                            rejected_readings += 1

                            # Rejected readings cannot update trusted flag history.
                            previous_rapid_change = False
                            previous_suspected_spike = False

                        else:

                            processing_status = "ACCEPTED"

                            warning_state = decision.state.value

                            warning_triggered = (
                                decision.warning_triggered
                            )

                            provisional = decision.provisional

                            persistent_override = (
                                agent_action == "SAFETY_OVERRIDE"
                            )

                            decision_reason = decision.reason

                            accepted_readings += 1

                            if warning_triggered:
                                warning_count += 1

                            if provisional:
                                provisional_count += 1

                            if persistent_override:
                                safety_override_count += 1

                            # Preserve flags only from accepted readings.
                            previous_rapid_change = current_rapid_change
                            previous_suspected_spike = (
                                current_suspected_spike
                            )

                        if aerator_on:
                            aerator_on_count += 1

                        action_counts[agent_action] += 1
                        total_readings += 1

                        writer.writerow({
                            "created_at": row["created_at"],
                            "current_do": current_do,
                            "previous_do": previous_do,
                            "gap_seconds": gap_seconds,
                            "processing_status": processing_status,
                            "warning_state": warning_state,
                            "warning_triggered": warning_triggered,
                            "provisional": provisional,
                            "agent_action": agent_action,
                            "aerator_on": aerator_on,
                            "persistent_low_do_override": persistent_override,
                            "decision_reason": decision_reason
                        })

        print("\n========== EVALUATION COMPLETED ==========")

        print("Total readings:", total_readings)
        print("Accepted readings:", accepted_readings)
        print("Rejected readings:", rejected_readings)

        print("Warning detections:", warning_count)
        print("Provisional warnings:", provisional_count)

        print("Aerator ON readings:", aerator_on_count)

        print(
            "Persistent Low DO safety overrides:",
            safety_override_count
        )

        print("\n========== AGENT ACTION COUNTS ==========")

        for action, count in sorted(action_counts.items()):
            print(f"{action}: {count}")

        print("\nResults saved:", OUTPUT_PATH)

        if total_readings != accepted_readings + rejected_readings:
            raise RuntimeError(
                "Evaluation reading count does not match"
            )

        print("\nPASS: Dataset evaluation completed")

    finally:

        adapter.close()


if __name__ == "__main__":
    main()
