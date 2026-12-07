
from unittest.mock import patch

from warning_policy import SensorReading
import agent_controller


class MockDecisionLogger:

    def __init__(self, log_file=None):
        self.records = []

    def log_decision(self, **kwargs):
        self.records.append(kwargs)
        return {"success": True}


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


class MockStateManager:

    def __init__(self, state_file=None):
        self.saved_states = []

    def load_state(self):

        return {
            "success": False,
            "state": None,
            "error": "No previous test state"
        }

    def save_state(
        self,
        aerator_status,
        do_history,
        gap_history,
        last_agent_action
    ):

        state = {
            "aerator_status": aerator_status,
            "do_history": list(do_history),
            "gap_history": list(gap_history),
            "last_agent_action": last_agent_action
        }

        self.saved_states.append(state)

        return {
            "success": True,
            "state": state,
            "error": None
        }


print("\n========== AGENT MEMORY INTEGRATION TEST ==========")

with patch.object(
    agent_controller,
    "DecisionLogger",
    MockDecisionLogger
), patch.object(
    agent_controller,
    "AgentMemoryLogger",
    MockMemoryLogger
), patch.object(
    agent_controller,
    "AgentStateManager",
    MockStateManager
):

    agent = agent_controller.PondGuardAgent()

    # TEST 1: Normal decision
    print("\nTEST 1: NORMAL DECISION")

    agent.process_reading(
        SensorReading(
            previous_do=5.9,
            current_do=5.8,
            gap_seconds=20
        )
    )

    assert len(agent.logger.records) == 1
    assert len(agent.memory_logger.records) == 1
    assert len(agent.state_manager.saved_states) == 1

    first_memory = agent.memory_logger.records[-1]

    assert first_memory["do_history"] == [5.8]
    assert first_memory["gap_history"] == []
    assert first_memory["agent_action"] == "NO_ACTION"

    print("PASS: Normal decision memory verified")

    # TEST 2: Warning decision
    print("\nTEST 2: WARNING DECISION")

    agent.process_reading(
        SensorReading(
            previous_do=5.5,
            current_do=4.0,
            gap_seconds=20
        )
    )

    assert len(agent.logger.records) == 2
    assert len(agent.memory_logger.records) == 2
    assert len(agent.state_manager.saved_states) == 2

    second_memory = agent.memory_logger.records[-1]

    assert second_memory["do_history"] == [5.8, 4.0]
    assert second_memory["gap_history"] == [20.0]
    assert second_memory["agent_action"] == "ACTIVATE_AERATOR"

    print("PASS: Warning decision memory verified")

    # TEST 3: Invalid sensor reading
    print("\nTEST 3: INVALID SENSOR READING")

    agent.process_reading(
        SensorReading(
            previous_do=4.0,
            current_do=None,
            gap_seconds=20
        )
    )

    assert len(agent.logger.records) == 3
    assert len(agent.memory_logger.records) == 3
    assert len(agent.state_manager.saved_states) == 3

    third_memory = agent.memory_logger.records[-1]

    assert third_memory["do_history"] == []
    assert third_memory["gap_history"] == []
    assert third_memory["agent_action"] == "REJECT_SENSOR_READING"

    print("PASS: Cleared memory snapshot verified")

    # TEST 4: Decision and memory consistency
    print("\nTEST 4: DECISION-MEMORY CONSISTENCY")

    for decision, memory in zip(
        agent.logger.records,
        agent.memory_logger.records
    ):

        assert (
            decision["agent_action"]
            == memory["agent_action"]
        )

        assert (
            decision["decision_reason"]
            == memory["decision_reason"]
        )

    print("PASS: All decision and memory records match")

    # TEST 5: Temporary component verification
    print("\nTEST 5: COMPONENT ISOLATION")

    assert isinstance(
        agent.logger,
        MockDecisionLogger
    )

    assert isinstance(
        agent.memory_logger,
        MockMemoryLogger
    )

    assert isinstance(
        agent.state_manager,
        MockStateManager
    )

    print("PASS: All real persistence components isolated")

    # TEST 6: State persistence verification
    print("\nTEST 6: STATE SAVE VERIFICATION")

    assert len(agent.state_manager.saved_states) == 3

    last_state = agent.state_manager.saved_states[-1]

    assert last_state["do_history"] == []
    assert last_state["gap_history"] == []

    assert (
        last_state["last_agent_action"]
        == "REJECT_SENSOR_READING"
    )

    print("PASS: Agent state saved after every decision")


print("\n==============================================")
print("ALL AGENT MEMORY INTEGRATION TESTS PASSED")
print("==============================================")
