
import csv
from pathlib import Path
from datetime import datetime


class AgentMemoryLogger:

    def __init__(self, log_file=None):

        project_root = Path(__file__).resolve().parent.parent

        if log_file is None:
            self.log_file = (
                project_root / "outputs" / "agent_memory_log.csv"
            )
        else:
            self.log_file = Path(log_file)

        self.output_directory = self.log_file.parent

        self.fieldnames = [
            "timestamp",
            "do_history",
            "gap_history",
            "memory_readings",
            "agent_action",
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
                    "w",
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
                    "r",
                    newline="",
                    encoding="utf-8"
                ) as file:

                    reader = csv.DictReader(file)

                    if reader.fieldnames != self.fieldnames:
                        raise ValueError(
                            "Memory CSV structure mismatch"
                        )

            self.initialized = True

            print("AGENT MEMORY LOGGER INITIALIZED")
            print("Memory log:", self.log_file)

        except (OSError, csv.Error, ValueError) as error:

            print("MEMORY LOGGER INITIALIZATION FAILED")
            print("Error:", error)

    def log_memory(
        self,
        do_history,
        gap_history,
        agent_action,
        decision_reason
    ):

        record = {
            "timestamp": datetime.now().isoformat(
                timespec="seconds"
            ),
            "do_history": str(list(do_history)),
            "gap_history": str(list(gap_history)),
            "memory_readings": len(do_history),
            "agent_action": agent_action,
            "decision_reason": decision_reason
        }

        if not self.initialized:

            return {
                "success": False,
                "error": "Memory logger is not initialized"
            }

        try:

            with open(
                self.log_file,
                "a",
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

            print("MEMORY SNAPSHOT FAILED:", error)

            return {
                "success": False,
                "error": str(error)
            }
