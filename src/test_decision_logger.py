
import csv

from pathlib import Path

from decision_logger import DecisionLogger


print("\n========== TEST 1: LOGGER INITIALIZATION ==========")

logger = DecisionLogger()

assert logger.log_file.exists()

print("PASS: Decision log file created")


# TEST 2: Log normal decision
print("\n========== TEST 2: NORMAL DECISION ==========")

logger.log_decision(
    previous_do=5.9,
    current_do=5.8,
    gap_seconds=20,
    validation_status="VALID",
    warning_state="NORMAL",
    warning_triggered=False,
    persistent_low_do=False,
    agent_action="NO_ACTION",
    aerator_status=False,
    decision_reason="Normal sensor condition"
)

print("PASS: Normal decision logged")


# TEST 3: Log warning decision
print("\n========== TEST 3: WARNING DECISION ==========")

logger.log_decision(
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

print("PASS: Warning decision logged")


# TEST 4: Log safety override
print("\n========== TEST 4: SAFETY OVERRIDE ==========")

logger.log_decision(
    previous_do=1.5,
    current_do=1.4,
    gap_seconds=20,
    validation_status="VALID",
    warning_state="NORMAL",
    warning_triggered=False,
    persistent_low_do=True,
    agent_action="SAFETY_OVERRIDE",
    aerator_status=True,
    decision_reason="Persistent low DO safety override"
)

print("PASS: Safety override logged")


# TEST 5: Verify CSV records
print("\n========== TEST 5: CSV VERIFICATION ==========")

with open(
    logger.log_file,
    mode="r",
    newline="",
    encoding="utf-8"
) as file:

    reader = csv.DictReader(file)

    records = list(reader)

assert len(records) >= 3

assert any(
    row["agent_action"] == "NO_ACTION"
    for row in records
)

assert any(
    row["agent_action"] == "ACTIVATE_AERATOR"
    for row in records
)

assert any(
    row["agent_action"] == "SAFETY_OVERRIDE"
    for row in records
)

print("PASS: CSV records verified")
print("Total records:", len(records))


print("\n==============================================")
print("ALL DECISION LOGGER TESTS PASSED")
print("==============================================")
