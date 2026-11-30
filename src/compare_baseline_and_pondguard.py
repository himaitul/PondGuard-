
"""
PondGuard Baseline vs Agent-Controlled Evaluation

Compares an always-OFF baseline with the actual
PondGuard Agent replay results.

Note:
The VirtualAerator does not physically or mathematically
change dissolved oxygen in this evaluation.
Therefore, DO observations remain identical.
"""

import csv
from pathlib import Path
from collections import Counter


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "pondguard_evaluation_results.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "outputs"
    / "baseline_vs_pondguard_comparison.csv"
)


def parse_bool(value):
    return str(value).strip().lower() in ("true", "1", "yes")


def main():

    if not INPUT_PATH.exists():
        raise FileNotFoundError(INPUT_PATH)

    with open(INPUT_PATH, "r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    if not rows:
        raise ValueError("Evaluation results file is empty")

    total_readings = len(rows)

    do_values = [
        float(row["current_do"])
        for row in rows
    ]

    low_do_readings = sum(
        value < 2.0 for value in do_values
    )

    low_do_episodes = 0
    consecutive_low = 0

    for row in rows:

        current_do = float(row["current_do"])
        gap = float(row["gap_seconds"])

        if current_do < 2.0:

            if 0 < gap <= 60 and consecutive_low > 0:
                consecutive_low += 1
            else:
                consecutive_low = 1

            if consecutive_low == 5:
                low_do_episodes += 1

        else:
            consecutive_low = 0

    aerator_on_readings = sum(
        parse_bool(row["aerator_on"])
        for row in rows
    )

    activation_events = 0
    previous_aerator_state = False

    for row in rows:

        current_state = parse_bool(row["aerator_on"])

        if current_state and not previous_aerator_state:
            activation_events += 1

        previous_aerator_state = current_state

    warning_detections = sum(
        parse_bool(row["warning_triggered"])
        for row in rows
    )

    safety_overrides = sum(
        row["agent_action"] == "SAFETY_OVERRIDE"
        for row in rows
    )

    rejected_readings = sum(
        row["processing_status"] == "REJECTED"
        for row in rows
    )

    strategies = [
        {
            "strategy": "BASELINE_ALWAYS_OFF",
            "total_readings": total_readings,
            "observed_low_do_readings": low_do_readings,
            "observed_low_do_episodes": low_do_episodes,
            "aerator_on_readings": 0,
            "aerator_activation_events": 0,
            "warning_detections": 0,
            "safety_overrides": 0,
            "rejected_readings": "NOT_APPLICABLE"
        },
        {
            "strategy": "PONDGUARD_AGENT",
            "total_readings": total_readings,
            "observed_low_do_readings": low_do_readings,
            "observed_low_do_episodes": low_do_episodes,
            "aerator_on_readings": aerator_on_readings,
            "aerator_activation_events": activation_events,
            "warning_detections": warning_detections,
            "safety_overrides": safety_overrides,
            "rejected_readings": rejected_readings
        }
    ]

    fields = list(strategies[0].keys())

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(strategies)

    print("\n========== BASELINE VS PONDGUARD ==========")

    for strategy in strategies:

        print("\nStrategy:", strategy["strategy"])

        for key, value in strategy.items():

            if key != "strategy":
                print(f"{key}: {value}")

    print("\nComparison saved:", OUTPUT_PATH)

    print(
        "\nIMPORTANT: DO readings are identical in both strategies."
    )
    print(
        "No measured aeration-induced DO improvement is claimed."
    )

    print("\nPASS: Baseline comparison generated")


if __name__ == "__main__":
    main()
