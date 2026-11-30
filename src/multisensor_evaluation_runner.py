
from pathlib import Path
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import tempfile
import io
import sys

import pandas as pd

from agent_controller import PondGuardAgent
from multi_sensor_agent import MultiSensorAgent


BASE_DIR = Path(__file__).resolve().parent.parent
DATASET = BASE_DIR / "outputs" / "pondguard_multisensor_segment31.csv"
OUTPUT = BASE_DIR / "outputs"

RESULT_FILE = OUTPUT / "pondguard_multisensor_evaluation_results.csv"
SUMMARY_FILE = OUTPUT / "pondguard_multisensor_evaluation_summary.txt"

SENSORS = ["DO", "Temperature", "Turbidity", "pH", "Ammonia", "Nitrate"]


def main():
    print("PONDGUARD MULTI-SENSOR EVALUATION")

    df = pd.read_csv(DATASET)
    OUTPUT.mkdir(exist_ok=True)

    print("Dataset rows:", len(df))

    results = []
    processing = Counter()
    warnings = Counter()
    actions = Counter()
    quality = {s: Counter() for s in SENSORS}

    with tempfile.TemporaryDirectory(prefix="pondguard_eval_") as temp:
        p = Path(temp)

        # Suppress all internal Agent output during the complete run.
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):

            agent = PondGuardAgent(
                state_file=str(p / "state.json"),
                decision_log_file=str(p / "decision.csv"),
                memory_log_file=str(p / "memory.csv"),
            )

            multi = MultiSensorAgent(agent=agent)

            for i, row in df.iterrows():
                r = multi.process_reading(row.to_dict())

                record = {
                    "row_number": i + 1,
                    "timestamp": row.get("created_at", row.get("timestamp")),
                    "processing_status": r["processing_status"],
                    "valid_sensor_count": r["valid_sensor_count"],
                    "invalid_sensor_count": r["invalid_sensor_count"],
                    "do_valid": r["do_valid"],
                    "warning_state": r["warning_state"],
                    "warning_triggered": r["warning_triggered"],
                    "provisional": r["provisional"],
                    "agent_action": r["agent_action"],
                    "aerator_on": r["aerator_on"],
                    "persistent_low_do_override": r["persistent_low_do_override"],
                    "decision_reason": r["decision_reason"],
                }

                for sensor in SENSORS:
                    sr = r["sensor_validation"][sensor]
                    record[sensor + "_status"] = sr["status"]
                    record[sensor + "_valid"] = sr["is_valid"]
                    quality[sensor][sr["status"]] += 1

                results.append(record)
                processing[r["processing_status"]] += 1

                if r["warning_state"] is not None:
                    warnings[r["warning_state"]] += 1

                actions[r["agent_action"]] += 1

                if (i + 1) % 1000 == 0:
                    sys.__stdout__.write(
                        f"\rProgress: {i + 1:,}/{len(df):,}"
                    )
                    sys.__stdout__.flush()

            stats = multi.get_statistics()

    pd.DataFrame(results).to_csv(RESULT_FILE, index=False)

    lines = [
        "PONDGUARD MULTI-SENSOR EVALUATION SUMMARY",
        f"Total readings: {len(df)}",
        "",
        "PROCESSING",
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
        lines.append(sensor + ": " + str(dict(quality[sensor])))

    lines.extend([
        "",
        "AGENT STATISTICS",
        str(stats),
        "",
        "Ammonia is excluded from Agent decisions.",
        "Aerator actions are virtual, not physical hardware control.",
    ])

    SUMMARY_FILE.write_text("\n".join(lines), encoding="utf-8")

    print("\n\nEVALUATION COMPLETED")
    print("Results:", RESULT_FILE)
    print("Summary:", SUMMARY_FILE)
    print("Rows evaluated:", len(results))


if __name__ == "__main__":
    main()
