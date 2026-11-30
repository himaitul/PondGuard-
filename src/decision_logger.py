
import csv
from pathlib import Path
from datetime import datetime


class DecisionLogger:

    def __init__(self, log_file=None):

        project_root = Path(__file__).resolve().parent.parent

        if log_file is None:
            self.log_file = (
                project_root / "outputs" / "agent_decision_log.csv"
            )
        else:
            self.log_file = Path(log_file)

        self.output_directory = self.log_file.parent

        self.fieldnames = [
            "timestamp",
            "previous_do",
            "current_do",
            "gap_seconds",
            "validation_status",
            "warning_state",
            "warning_triggered",
            "persistent_low_do",
            "agent_action",
            "aerator_status",
            "decision_reason"
        ]

        self.initialized = False

        try:
            self.output_directory.mkdir(
                parents=True,
                exist_ok=True
            )

            if not self.log_file.exists():

                with open(
                    self.log_file,
                    mode="w",
                    newline="",
                    encoding="utf-8"
                ) as file:

                    writer = csv.DictWriter(
                        file,
                        fieldnames=self.fieldnames
                    )
                    writer.writeheader()

            else:

                with open(
                    self.log_file,
                    mode="r",
                    newline="",
                    encoding="utf-8"
                ) as file:

                    reader = csv.DictReader(file)

                    if reader.fieldnames != self.fieldnames:
                        raise ValueError(
                            "Existing CSV structure does not match"
                        )

            self.initialized = True

            print("DECISION LOGGER INITIALIZED")
            print("Log file:", self.log_file)

        except (OSError, csv.Error, ValueError) as error:

            print("DECISION LOGGER INITIALIZATION FAILED")
            print("Error:", error)

    def log_decision(
        self,
        previous_do=None,
        current_do=None,
        gap_seconds=None,
        validation_status="UNKNOWN",
        warning_state="UNKNOWN",
        warning_triggered=False,
        persistent_low_do=False,
        agent_action="NONE",
        aerator_status=False,
        decision_reason=""
    ):

        record = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "previous_do": previous_do,
            "current_do": current_do,
            "gap_seconds": gap_seconds,
            "validation_status": validation_status,
            "warning_state": warning_state,
            "warning_triggered": warning_triggered,
            "persistent_low_do": persistent_low_do,
            "agent_action": agent_action,
            "aerator_status": aerator_status,
            "decision_reason": decision_reason
        }

        if not self.initialized:

            return {
                "success": False,
                "record": record,
                "error": "Logger is not initialized"
            }

        try:

            with open(
                self.log_file,
                mode="a",
                newline="",
                encoding="utf-8"
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=self.fieldnames
                )
                writer.writerow(record)

            return {
                "success": True,
                "record": record,
                "error": None
            }

        except (OSError, csv.Error, ValueError) as error:

            print("DECISION LOGGING FAILED:", error)

            return {
                "success": False,
                "record": record,
                "error": str(error)
            }
