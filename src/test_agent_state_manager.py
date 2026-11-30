
import json
import tempfile

from pathlib import Path

from agent_state_manager import AgentStateManager


print("\n========== TEST 1: STATE MANAGER INITIALIZATION ==========")

with tempfile.TemporaryDirectory() as temporary_directory:

    test_file = Path(temporary_directory) / "agent_state.json"

    manager = AgentStateManager(test_file)

    assert manager.state_file == test_file

    print("PASS: State manager initialized")


    print("\n========== TEST 2: SAVE AGENT STATE ==========")

    aerator_status = {
        "is_on": True,
        "activation_time": "2026-11-22T03:00:00",
        "reason": "Persistent low DO safety override"
    }

    do_history = [1.8, 1.7, 1.6, 1.5, 1.4]
    gap_history = [20.0, 20.0, 20.0, 20.0]

    save_result = manager.save_state(
        aerator_status=aerator_status,
        do_history=do_history,
        gap_history=gap_history,
        last_agent_action="SAFETY_OVERRIDE"
    )

    assert save_result["success"] is True
    assert test_file.exists()

    print("PASS: Agent state saved")


    print("\n========== TEST 3: RESTORE AGENT STATE ==========")

    load_result = manager.load_state()

    assert load_result["success"] is True

    restored = load_result["state"]

    assert restored["aerator_status"] == aerator_status
    assert restored["do_history"] == do_history
    assert restored["gap_history"] == gap_history
    assert restored["last_agent_action"] == "SAFETY_OVERRIDE"

    print("PASS: Agent state restored correctly")


    print("\n========== TEST 4: INVALID STATE REJECTION ==========")

    invalid_result = manager.save_state(
        aerator_status=aerator_status,
        do_history=[1.8, -1.0],
        gap_history=[20.0],
        last_agent_action="SAFETY_OVERRIDE"
    )

    assert invalid_result["success"] is False

    print("PASS: Invalid DO history rejected")


    print("\n========== TEST 5: CORRUPTED JSON HANDLING ==========")

    with open(test_file, "w", encoding="utf-8") as file:
        file.write("{ invalid json data")

    corrupted_result = manager.load_state()

    assert corrupted_result["success"] is False
    assert corrupted_result["state"] is None

    print("PASS: Corrupted JSON handled safely")


    print("\n========== TEST 6: MISSING STATE HANDLING ==========")

    missing_file = Path(temporary_directory) / "missing.json"

    missing_manager = AgentStateManager(missing_file)

    missing_result = missing_manager.load_state()

    assert missing_result["success"] is False

    print("PASS: Missing state handled safely")


print("\n==============================================")
print("ALL AGENT STATE MANAGER TESTS PASSED")
print("==============================================")
