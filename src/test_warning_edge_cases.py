
from warning_policy import (
    SensorReading,
    WarningState,
    evaluate_warning,
    check_persistent_low_do
)


def run_test(name, condition):
    status = "PASS" if condition else "FAIL"
    print(f"{status}: {name}")


print("\n===== WARNING EDGE CASE TESTS =====")

# Test 1: Exact warning threshold
reading = SensorReading(5.0, 4.0, 20)
decision = evaluate_warning(reading)

run_test(
    "Exact DO drop threshold",
    decision.state == WarningState.CONFIRMED_WARNING
)

# Test 2: Maximum allowed gap
reading = SensorReading(5.0, 3.5, 60)
decision = evaluate_warning(reading)

run_test(
    "Maximum allowed gap",
    decision.warning_triggered
)

# Test 3: Gap exceeds limit
reading = SensorReading(5.0, 3.5, 61)
decision = evaluate_warning(reading)

run_test(
    "Gap above allowed limit",
    not decision.warning_triggered
)

# Test 4: Suspected spike
reading = SensorReading(
    5.0,
    3.5,
    20,
    current_suspected_spike=True
)

decision = evaluate_warning(reading)

run_test(
    "Suspected spike creates provisional warning",
    decision.state == WarningState.PROVISIONAL_WARNING
)

# Test 5: Exactly five low readings
do_readings = [1.9, 1.8, 1.7, 1.6, 1.5]
gaps = [20, 20, 20, 20]

run_test(
    "Exactly five consecutive low readings",
    check_persistent_low_do(do_readings, gaps)
)

# Test 6: Invalid gap interrupts persistence
do_readings = [1.9, 1.8, 1.7, 1.6, 1.5]
gaps = [20, 20, 61, 20]

run_test(
    "Invalid gap interrupts persistence",
    not check_persistent_low_do(do_readings, gaps)
)

# Test 7: Recovery interrupts persistence
do_readings = [1.9, 1.8, 2.5, 1.7, 1.6]
gaps = [20, 20, 20, 20]

run_test(
    "Recovery interrupts persistence",
    not check_persistent_low_do(do_readings, gaps)
)

print("\n===== TESTING COMPLETED =====")
