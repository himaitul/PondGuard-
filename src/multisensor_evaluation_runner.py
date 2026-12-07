
"""
PondGuard Multi-Sensor Historical Evaluation Runner

Evaluates the real PondGuard Agent against historical IoT dataset readings.

Safety:
- Uses temporary agent state and log files.
- Suppresses all Telegram notifications.
- Does not control physical aerator hardware.
- Does not modify production agent state or logs.
"""

from pathlib import Path
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr

import tempfile
import io
import sys
import traceback

import pandas as pd

from agent_controller import PondGuardAgent
from multi_sensor_agent import MultiSensorAgent


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET = BASE_DIR / "outputs" / "pondguard_multisensor_segment31.csv"
OUTPUT = BASE_DIR / "outputs"

RESULT_FILE = OUTPUT / "pondguard_multisensor_evaluation_results.csv"
SUMMARY_FILE = OUTPUT / "pondguard_multisensor_evaluation_summary.txt"

SENSORS = [
    "DO",
    "Temperature",
    "Turbidity",
    "pH",
    "Ammonia",
    "Nitrate",
]


def main():

    print("=" * 60)
    print("PONDGUARD MULTI-SENSOR HISTORICAL EVALUATION")
    print("=" * 60)

    # --------------------------------------------------
    # 1. Check dataset
    # --------------------------------------------------

    if not DATASET.exists():
        raise FileNotFoundError(
            f"Evaluation dataset not found: {DATASET}"
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATASET)

    if df.empty:
        raise ValueError("Evaluation dataset is empty.")

    print("Dataset:", DATASET.name)
    print("Dataset rows:", f"{len(df):,}")
    print("Telegram notifications: SUPPRESSED")
    print("Agent state: TEMPORARY")
    print("Aerator: SOFTWARE SIMULATION ONLY")
    print("-" * 60)

    # --------------------------------------------------
    # 2. Evaluation counters
    # --------------------------------------------------

    results = []

    processing = Counter()
    warnings = Counter()
    actions = Counter()

    quality = {
        sensor: Counter()
        for sensor in SENSORS
    }

    errors = []

    stats = {}

    # --------------------------------------------------
    # 3. Isolated Agent evaluation
    # --------------------------------------------------

    with tempfile.TemporaryDirectory(
        prefix="pondguard_eval_"
    ) as temp:

        temp_path = Path(temp)

        state_file = temp_path / "state.json"
        decision_file = temp_path / "decision.csv"
        memory_file = temp_path / "memory.csv"

        print("Temporary evaluation directory created.")

        # Suppress internal Agent output.
        with (
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO())
        ):

            agent = PondGuardAgent(
                state_file=str(state_file),
                decision_log_file=str(decision_file),
                memory_log_file=str(memory_file),
            )

            # Replace real Telegram integration.
            # No network request and no production queue access.
            class SilentTelegramNotifier:

                def send_message(self, message):
                    return False

                def notify_warning(self, warning_state, current_do):
                    return False

                def notify_critical(self, current_do):
                    return False

                def notify_aerator(self, action, status):
                    return False

                def notify_recovery(self, current_do):
                    return False

                def flush_pending(self):
                    return False

                def get_pending_count(self):
                    return 0

            agent.telegram_notifier = SilentTelegramNotifier()

            multi = MultiSensorAgent(agent=agent)

            # --------------------------------------------------
            # 4. Process historical sensor readings
            # --------------------------------------------------

            for i, row in df.iterrows():

                try:

                    reading = row.to_dict()
                    r = multi.process_reading(reading)

                    sensor_results = r["sensor_validation"]

                    record = {
                        "row_number": i + 1,
                        "timestamp": row.get(
                            "created_at",
                            row.get("timestamp")
                        ),
                        "processing_status": r["processing_status"],
                        "valid_sensor_count": r["valid_sensor_count"],
                        "invalid_sensor_count": r["invalid_sensor_count"],
                        "do_valid": r["do_valid"],
                        "warning_state": r["warning_state"],
                        "warning_triggered": r["warning_triggered"],
                        "provisional": r["provisional"],
                        "agent_action": r["agent_action"],
                        "aerator_on": r["aerator_on"],
                        "persistent_low_do_override": (
                            r["persistent_low_do_override"]
                        ),
                        "decision_reason": r["decision_reason"],
                    }

                    for sensor in SENSORS:

                        sensor_result = sensor_results[sensor]

                        record[sensor + "_status"] = (
                            sensor_result["status"]
                        )

                        record[sensor + "_valid"] = (
                            sensor_result["is_valid"]
                        )

                        quality[sensor][
                            sensor_result["status"]
                        ] += 1

                    results.append(record)

                    processing[
                        r["processing_status"]
                    ] += 1

                    if r["warning_state"] is not None:
                        warnings[
                            r["warning_state"]
                        ] += 1

                    actions[
                        r["agent_action"]
                    ] += 1

                except Exception as error:

                    errors.append({
                        "row_number": i + 1,
                        "error": str(error),
                    })

                    processing["ERROR"] += 1

                # Display progress outside suppressed output.
                if (i + 1) % 1000 == 0 or (i + 1) == len(df):

                    sys.__stdout__.write(
                        f"\rProgress: {i + 1:,}/{len(df):,}"
                    )

                    sys.__stdout__.flush()

            stats = multi.get_statistics()

        # Temporary directory is cleaned automatically.

    # --------------------------------------------------
    # 5. Save detailed evaluation results
    # --------------------------------------------------

    results_df = pd.DataFrame(results)

    results_df.to_csv(
        RESULT_FILE,
        index=False
    )

    # --------------------------------------------------
    # 6. Generate evaluation summary
    # --------------------------------------------------

    lines = [
        "PONDGUARD MULTI-SENSOR EVALUATION SUMMARY",
        "=" * 50,
        "",
        "DATASET",
        f"Dataset file: {DATASET.name}",
        f"Total readings: {len(df)}",
        f"Successfully recorded readings: {len(results)}",
        f"Processing errors: {len(errors)}",
        "",
        "PROCESSING RESULTS",
        str(dict(processing)),
        "",
        "WARNING STATES",
        str(dict(warnings)),
        "",
        "AGENT ACTIONS",
        str(dict(actions)),
        "",
        "SENSOR QUALITY",
    ]

    for sensor in SENSORS:

        lines.append(
            sensor + ": " + str(dict(quality[sensor]))
        )

    lines.extend([
        "",
        "AGENT STATISTICS",
        str(stats),
        "",
        "SAFETY AND EVALUATION NOTES",
        "- Ammonia is excluded from Agent decisions.",
        "- DO is the primary parameter for aerator decisions.",
        "- Other sensors are monitored and validated.",
        "- Aerator actions are software simulations.",
        "- No physical aerator is controlled.",
        "- Telegram notifications were suppressed.",
        "- Temporary Agent state and logs were isolated.",
        "",
    ])

    if errors:

        lines.append("PROCESSING ERRORS")

        for error in errors[:100]:

            lines.append(
                f"Row {error['row_number']}: {error['error']}"
            )

        if len(errors) > 100:

            lines.append(
                f"... and {len(errors) - 100} additional errors."
            )

    SUMMARY_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    # --------------------------------------------------
    # 7. Final report
    # --------------------------------------------------

    print("\n\n" + "=" * 60)
    print("EVALUATION COMPLETED")
    print("=" * 60)

    print("Rows in dataset:", f"{len(df):,}")
    print("Rows evaluated:", f"{len(results):,}")
    print("Processing errors:", len(errors))

    print("\nResults CSV:")
    print(RESULT_FILE)

    print("\nSummary report:")
    print(SUMMARY_FILE)

    if errors:
        print("\nWARNING: Some rows could not be processed.")
    else:
        print("\nAll dataset rows processed without exceptions.")

    print("\nTelegram notifications remained suppressed.")
    print("Production Agent files were not used.")


if __name__ == "__main__":

    try:
        main()

    except Exception:

        print("\nEVALUATION FAILED")
        traceback.print_exc()
        raise
