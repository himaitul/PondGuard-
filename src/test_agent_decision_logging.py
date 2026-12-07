
import csv
import tempfile

from pathlib import Path
from unittest.mock import patch

import agent_controller


from warning_policy import SensorReading


class MockMemoryLogger:

    def __init__(self):
        self.records = []

    def log_memory(self, **kwargs):

        self.records.append(kwargs)

        return {
            "success": True,
            "record": kwargs,
            "error": None
        }


print("\n========== AGENT DECISION LOGGING TEST ==========")


with tempfile.TemporaryDirectory() as temp_directory:

    test_directory = Path(temp_directory)

    decision_log_file = (
        test_directory / "agent_decision_log.csv"
    )

    state_file = (
        test_directory / "agent_state.json"
    )

    # Initialize the real DecisionLogger with a temporary CSV
    def temporary_decision_logger_init(self, log_file=None):

        self.output_directory = test_directory
        self.log_file = decision_log_file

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

        self.initialized = True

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

        print("TEMPORARY DECISION LOGGER INITIALIZED")
        print("Log file:", self.log_file)

    # Initialize the real AgentStateManager with a temporary JSON file
    def temporary_state_manager_init(self, state_file=None):

        self.state_file = state_file

        print("TEMPORARY STATE MANAGER INITIALIZED")
        print("State file:", self.state_file)

    with patch.object(
        agent_controller.DecisionLogger,
        "__init__",
        temporary_decision_logger_init
    ), patch.object(
        agent_controller.AgentStateManager,
        "__init__",
        temporary_state_manager_init
    ), patch.object(
        agent_controller,
        "AgentMemoryLogger",
        MockMemoryLogger
    ):

        agent = agent_controller.PondGuardAgent()

        # TEST 1: Normal reading
        print("\nTEST 1: NORMAL DECISION")

        agent.process_reading(
            SensorReading(
                previous_do=5.9,
                current_do=5.8,
                gap_seconds=20
            )
        )

        # TEST 2: Warning activation
        print("\nTEST 2: WARNING DECISION")

        agent.process_reading(
            SensorReading(
                previous_do=5.5,
                current_do=4.0,
                gap_seconds=20
            )
        )

        # TEST 3: Invalid sensor reading
        print("\nTEST 3: INVALID SENSOR DECISION")

        agent.process_reading(
            SensorReading(
                previous_do=4.0,
                current_do=None,
                gap_seconds=20
            )
        )

        # TEST 4: Read and verify temporary CSV
        print("\nTEST 4: CSV VERIFICATION")

        with open(
            decision_log_file,
            mode="r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)
            records = list(reader)

        assert len(records) == 3

        actions = [
            record["agent_action"]
            for record in records
        ]

        assert actions == [
            "NO_ACTION",
            "ACTIVATE_AERATOR",
            "REJECT_SENSOR_READING"
        ]

        print("PASS: All three decisions recorded")
        print("Latest actions:", actions)

        # TEST 5: Decision reason verification
        print("\nTEST 5: DECISION REASON VERIFICATION")

        assert (
            records[0]["decision_reason"]
            == "No active warning or persistent low DO"
        )

        assert (
            records[1]["decision_reason"]
            == "Valid DO drop detected: 1.50"
        )

        assert (
            records[2]["decision_reason"]
            == "DO value is missing"
        )

        print("PASS: All decision reasons verified")

        # TEST 6: CSV structure verification
        print("\nTEST 6: CSV STRUCTURE VERIFICATION")

        assert reader.fieldnames == agent.logger.fieldnames

        for record in records:
            assert len(record) == 11

        print("PASS: CSV structure verified")

        # TEST 7: Production file isolation
        print("\nTEST 7: PRODUCTION FILE ISOLATION")

        production_directory = (
            Path(__file__).resolve().parent.parent
            / "outputs"
        )

        assert (
            agent.logger.log_file
            != production_directory / "agent_decision_log.csv"
        )

        assert (
            agent.state_manager.state_file
            != production_directory / "agent_state.json"
        )

        print("PASS: Production files were not used")


print("\n==============================================")
print("ALL AGENT DECISION LOGGING TESTS PASSED")
print("==============================================")
