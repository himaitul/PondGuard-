
import tempfile
from pathlib import Path

from unittest.mock import patch

from agent_controller import PondGuardAgent
from warning_policy import SensorReading
from agent_state_manager import AgentStateManager


def create_test_agent():

    temporary_directory = tempfile.TemporaryDirectory()

    state_file = (
        Path(temporary_directory.name) / "agent_state.json"
    )

    with patch.object(
        AgentStateManager,
        "__init__",
        lambda self, state_file=None: (
            setattr(self, "state_file", state_file)
        )
    ):

        agent = PondGuardAgent()

    return agent, temporary_directory


def close_test_agent(temporary_directory):

    temporary_directory.cleanup()


print("\n========== TEST 1: WARNING ACTIVATION ==========")

agent, temp_dir = create_test_agent()

try:

    reading = SensorReading(
        previous_do=5.5,
        current_do=4.0,
        gap_seconds=20
    )

    decision = agent.process_reading(reading)

    assert decision.warning_triggered is True

    print("PASS: Warning detected")

    assert agent.aerator.status.is_on is True

    print("PASS: Virtual aerator activated")

finally:

    close_test_agent(temp_dir)


print("\n========== TEST 2: INVALID READING SAFETY ==========")

agent, temp_dir = create_test_agent()

try:

    agent.aerator.activate("Test activation")

    reading = SensorReading(
        previous_do=5.0,
        current_do=None,
        gap_seconds=20
    )

    decision = agent.process_reading(reading)

    assert decision is None

    print("PASS: Invalid reading rejected")

    assert agent.aerator.status.is_on is True

    print("PASS: Aerator remains ON")

    assert len(agent.do_history) == 0

    print("PASS: Invalid reading not stored")

finally:

    close_test_agent(temp_dir)


print("\n========== TEST 3: SAFETY OVERRIDE ==========")

agent, temp_dir = create_test_agent()

try:

    readings = [1.8, 1.7, 1.6, 1.5, 1.4]

    for index, current_do in enumerate(readings):

        previous_do = (
            2.1 if index == 0 else readings[index - 1]
        )

        reading = SensorReading(
            previous_do=previous_do,
            current_do=current_do,
            gap_seconds=20
        )

        agent.process_reading(reading)

    assert agent.aerator.status.is_on is True

    print("PASS: Persistent low DO activated aerator")

    assert agent.last_agent_action == "SAFETY_OVERRIDE"

    print("PASS: Safety override action recorded")

finally:

    close_test_agent(temp_dir)


print("\n========== TEST 4: RECOVERY CONFIRMATION ==========")

agent, temp_dir = create_test_agent()

try:

    agent.aerator.activate("Test recovery")

    recovery_readings = [4.5, 4.6, 4.7, 4.8, 4.9]

    for index, current_do in enumerate(recovery_readings):

        previous_do = (
            4.4 if index == 0
            else recovery_readings[index - 1]
        )

        reading = SensorReading(
            previous_do=previous_do,
            current_do=current_do,
            gap_seconds=20
        )

        agent.process_reading(reading)

    assert agent.aerator.status.is_on is False

    print("PASS: Recovery confirmed")

    assert agent.last_agent_action == "DEACTIVATE_AERATOR"

    print("PASS: Aerator deactivation recorded")

finally:

    close_test_agent(temp_dir)


print("\n========== TEST 5: FINAL HISTORY VALIDATION ==========")

agent, temp_dir = create_test_agent()

try:

    readings = [4.5, 4.6, 4.7, 4.8, 4.9]

    for index, current_do in enumerate(readings):

        previous_do = (
            4.4 if index == 0
            else readings[index - 1]
        )

        reading = SensorReading(
            previous_do=previous_do,
            current_do=current_do,
            gap_seconds=20
        )

        agent.process_reading(reading)

    assert len(agent.do_history) == 5

    assert len(agent.gap_history) == 4

    assert all(value >= 4.0 for value in agent.do_history)

    print("PASS: DO history contains 5 readings")
    print("PASS: Gap history contains 4 readings")
    print("PASS: All final DO readings are normal")

finally:

    close_test_agent(temp_dir)


print("\n==============================================")
print("ALL AGENT SAFETY TESTS PASSED")
print("==============================================")
