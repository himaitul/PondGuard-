
from warning_policy import (
    SensorReading,
    WarningState,
    evaluate_warning,
    check_persistent_low_do
)


print("\n===== TEST 1: Confirmed Warning =====")

reading = SensorReading(
    previous_do=5.0,
    current_do=3.5,
    gap_seconds=20
)

decision = evaluate_warning(reading)
print(decision)


print("\n===== TEST 2: Provisional Warning =====")

reading = SensorReading(
    previous_do=5.0,
    current_do=3.5,
    gap_seconds=20,
    current_rapid_change=True
)

decision = evaluate_warning(reading)
print(decision)


print("\n===== TEST 3: No Warning =====")

reading = SensorReading(
    previous_do=5.0,
    current_do=4.5,
    gap_seconds=20
)

decision = evaluate_warning(reading)
print(decision)


print("\n===== TEST 4: Persistent Low DO =====")

do_readings = [1.8, 1.7, 1.6, 1.5, 1.4]
gaps = [20, 20, 20, 20]

result = check_persistent_low_do(do_readings, gaps)
print("Persistent low DO:", result)


print("\n===== TEST 5: Interrupted Low DO =====")

do_readings = [1.8, 1.7, 3.0, 1.5, 1.4]
gaps = [20, 20, 20, 20]

result = check_persistent_low_do(do_readings, gaps)
print("Persistent low DO:", result)
