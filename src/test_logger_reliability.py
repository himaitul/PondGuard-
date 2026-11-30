
from decision_logger import DecisionLogger


print("\n========== TEST 1: LOGGER INITIALIZATION ==========")

logger = DecisionLogger()

assert logger.initialized is True

print("PASS: Logger initialized successfully")


print("\n========== TEST 2: NORMAL LOGGING ==========")

result = logger.log_decision(
    previous_do=5.5,
    current_do=4.0,
    gap_seconds=20,
    validation_status="VALID",
    warning_state="CONFIRMED_WARNING",
    warning_triggered=True,
    persistent_low_do=False,
    agent_action="ACTIVATE_AERATOR",
    aerator_status=True,
    decision_reason="Valid DO drop detected"
)

assert result["success"] is True
assert result["error"] is None

print("PASS: Normal decision logged")


print("\n========== TEST 3: LOGGER FAILURE HANDLING ==========")

failed_logger = DecisionLogger()

# Simulate logger initialization failure
failed_logger.initialized = False

result = failed_logger.log_decision(
    current_do=1.5,
    agent_action="SAFETY_OVERRIDE",
    aerator_status=True,
    decision_reason="Persistent low DO"
)

assert result["success"] is False
assert result["error"] == "Logger is not initialized"

print("PASS: Logger failure handled safely")


print("\n========== TEST 4: RECORD STRUCTURE ==========")

assert len(result["record"]) == 11

assert result["record"]["agent_action"] == "SAFETY_OVERRIDE"

print("PASS: Record structure verified")


print("\n==============================================")
print("ALL LOGGER RELIABILITY TESTS PASSED")
print("==============================================")
