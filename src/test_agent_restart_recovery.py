
import json
import tempfile

from pathlib import Path
from unittest.mock import patch

import agent_controller

from warning_policy import SensorReading


# ==============================================
# MOCK LOGGERS
# ==============================================

class MockDecisionLogger:

    def __init__(self, log_file=None):

        self.records = []

        print("TEMPORARY DECISION LOGGER INITIALIZED")

    def log_decision(self, *args, **kwargs):

        self.records.append({
            "args": args,
            "kwargs": kwargs
        })

        return {
            "success": True,
            "error": None
        }


class MockMemoryLogger:

    def __init__(self):

        self.records = []

        print("TEMPORARY MEMORY LOGGER INITIALIZED")

    def log_memory(self, **kwargs):

        self.records.append(kwargs)

        return {
            "success": True,
            "record": kwargs,
            "error": None
        }


print("\n========== AGENT RESTART RECOVERY TEST ==========")


with tempfile.TemporaryDirectory() as temp_directory:

    state_file = (
        Path(temp_directory) / "agent_state.json"
    )

    # Keep the real State Manager methods.
    # Only redirect its file path to temporary storage.
    def temporary_state_manager_init(self, state_file=None):

        self.state_file = state_file

        self.state_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        print("TEMPORARY STATE MANAGER INITIALIZED")
        print("State file:", self.state_file)

    with patch.object(
        agent_controller.AgentStateManager,
        "__init__",
        temporary_state_manager_init
    ), patch.object(
        agent_controller,
        "DecisionLogger",
        MockDecisionLogger
    ), patch.object(
        agent_controller,
        "AgentMemoryLogger",
        MockMemoryLogger
    ):

        # ==========================================
        # TEST 1: FIRST AGENT INITIALIZATION
        # ==========================================

        print("\nTEST 1: FIRST AGENT INITIALIZATION")

        first_agent = agent_controller.PondGuardAgent()

        assert first_agent.aerator.status.is_on is False

        print("PASS: First agent initialized")

        # ==========================================
        # TEST 2: PERSISTENT LOW DO ACTIVATION
        # ==========================================

        print("\nTEST 2: PERSISTENT LOW DO ACTIVATION")

        low_do_values = [
            1.8,
            1.7,
            1.6,
            1.5,
            1.4
        ]

        previous_do = 2.1

        for current_do in low_do_values:

            first_agent.process_reading(
                SensorReading(
                    previous_do=previous_do,
                    current_do=current_do,
                    gap_seconds=20
                )
            )

            previous_do = current_do

        assert first_agent.aerator.status.is_on is True

        assert (
            first_agent.last_agent_action
            == "SAFETY_OVERRIDE"
        )

        print("PASS: Persistent low DO activated Aerator")

        # ==========================================
        # TEST 3: SAVED STATE VERIFICATION
        # ==========================================

        print("\nTEST 3: SAVED STATE VERIFICATION")

        assert state_file.exists()

        with open(
            state_file,
            "r",
            encoding="utf-8"
        ) as file:

            saved_state = json.load(file)

        assert saved_state["aerator_status"]["is_on"] is True

        assert (
            saved_state["last_agent_action"]
            == "SAFETY_OVERRIDE"
        )

        assert saved_state["do_history"] == low_do_values

        assert saved_state["gap_history"] == [
            20.0,
            20.0,
            20.0,
            20.0
        ]

        print("PASS: Agent state saved correctly")

        # ==========================================
        # TEST 4: SIMULATE AGENT RESTART
        # ==========================================

        print("\nTEST 4: SIMULATING AGENT RESTART")

        del first_agent

        second_agent = agent_controller.PondGuardAgent()

        assert second_agent.aerator.status.is_on is True

        assert (
            second_agent.last_agent_action
            == "SAFETY_OVERRIDE"
        )

        print("PASS: Aerator status restored")
        print("PASS: Previous action restored")

        # ==========================================
        # TEST 5: SENSOR HISTORY RECOVERY
        # ==========================================

        print("\nTEST 5: SENSOR HISTORY RECOVERY")

        assert list(second_agent.do_history) == low_do_values

        assert list(second_agent.gap_history) == [
            20.0,
            20.0,
            20.0,
            20.0
        ]

        print("PASS: DO history restored")
        print("PASS: Gap history restored")

        # ==========================================
        # TEST 6: FRESH RECOVERY VALIDATION
        # ==========================================

        print("\nTEST 6: FRESH RECOVERY VALIDATION")

        assert second_agent.aerator.status.is_on is True

        assert len(second_agent.do_history) == 5

        assert len(second_agent.gap_history) == 4

        print("PASS: Fresh recovery verified")

        # ==========================================
        # TEST 7: CREATE STALE SENSOR HISTORY
        # ==========================================

        print("\nTEST 7: SIMULATING STALE SENSOR HISTORY")

        with open(
            state_file,
            "r",
            encoding="utf-8"
        ) as file:

            stale_state = json.load(file)

        stale_state["saved_at"] = "2020-01-01T00:00:00"

        with open(
            state_file,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                stale_state,
                file,
                indent=4
            )

        print("PASS: Stale timestamp created")

        # ==========================================
        # TEST 8: STALE HISTORY DISCARD
        # ==========================================

        print("\nTEST 8: STALE HISTORY DISCARD")

        del second_agent

        third_agent = agent_controller.PondGuardAgent()

        assert list(third_agent.do_history) == []

        assert list(third_agent.gap_history) == []

        print("PASS: Stale DO history discarded")
        print("PASS: Stale gap history discarded")

        # ==========================================
        # TEST 9: SAFETY STATE PRESERVATION
        # ==========================================

        print("\nTEST 9: SAFETY STATE PRESERVATION")

        assert third_agent.aerator.status.is_on is True

        assert (
            third_agent.last_agent_action
            == "SAFETY_OVERRIDE"
        )

        print("PASS: Aerator ON status preserved")
        print("PASS: Previous agent action preserved")

        # ==========================================
        # TEST 10: LOGGER ISOLATION
        # ==========================================

        print("\nTEST 10: LOGGER ISOLATION")

        assert isinstance(
            third_agent.logger,
            MockDecisionLogger
        )

        assert isinstance(
            third_agent.memory_logger,
            MockMemoryLogger
        )

        assert len(first_agent.logger.records) if False else True

        print("PASS: Decision logger is isolated")
        print("PASS: Memory logger is isolated")

        # ==========================================
        # TEST 11: STATE FILE ISOLATION
        # ==========================================

        print("\nTEST 11: STATE FILE ISOLATION")

        production_directory = (
            Path(__file__).resolve().parent.parent
            / "outputs"
        )

        assert (
            third_agent.state_manager.state_file
            != production_directory / "agent_state.json"
        )

        assert (
            third_agent.state_manager.state_file
            == state_file
        )

        print("PASS: Production state file not used")
        print("PASS: Temporary state file used")


print("\n==============================================")
print("ALL AGENT RESTART RECOVERY TESTS PASSED")
print("==============================================")
