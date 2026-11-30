
import csv
from pathlib import Path

from agent_memory_logger import AgentMemoryLogger


print("\n========== TEST 1: MEMORY LOGGER INITIALIZATION ==========")

logger = AgentMemoryLogger()

assert logger.initialized is True

print("PASS: Memory logger initialized")


print("\n========== TEST 2: SAVE MEMORY SNAPSHOT ==========")

do_history = [4.5, 4.6, 4.7, 4.8, 4.9]
gap_history = [20.0, 20.0, 20.0, 20.0]

result = logger.log_memory(
    do_history=do_history,
    gap_history=gap_history,
    agent_action="DEACTIVATE_AERATOR",
    decision_reason="Recovery confirmed"
)

assert result["success"] is True

print("PASS: Memory snapshot saved")


print("\n========== TEST 3: VERIFY MEMORY DATA ==========")

log_file = (
    Path(__file__).resolve().parent.parent
    / "outputs"
    / "agent_memory_log.csv"
)

with open(
    log_file,
    "r",
    newline="",
    encoding="utf-8"
) as file:

    records = list(csv.DictReader(file))

latest = records[-1]

assert latest["do_history"] == str(do_history)
assert latest["gap_history"] == str(gap_history)
assert latest["memory_readings"] == "5"
assert latest["agent_action"] == "DEACTIVATE_AERATOR"

print("PASS: Memory data verified")


print("\n========== TEST 4: LOGGER FAILURE HANDLING ==========")

logger.initialized = False

result = logger.log_memory(
    do_history=[1.5, 1.4],
    gap_history=[20],
    agent_action="SAFETY_OVERRIDE",
    decision_reason="Persistent low DO"
)

assert result["success"] is False

print("PASS: Memory logging failure handled")


print("\n==============================================")
print("ALL AGENT MEMORY LOGGER TESTS PASSED")
print("==============================================")
