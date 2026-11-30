
from warning_policy import (
    SensorReading,
    WarningState,
    evaluate_warning,
    check_persistent_low_do
)


print("\n===== PERSISTENT LOW-DO OVERRIDE TEST =====")

# Simulate five consecutive low-DO readings
do_readings = [1.8, 1.7, 1.6, 1.5, 1.4]
gaps = [20, 20, 20, 20]

persistent = check_persistent_low_do(
    do_readings,
    gaps
)

# Simulate a provisional warning at the same time
reading = SensorReading(
    previous_do=2.8,
    current_do=1.4,
    gap_seconds=20,
    current_rapid_change=True
)

decision = evaluate_warning(reading)

print("Warning state:", decision.state.value)
print("Warning triggered:", decision.warning_triggered)
print("Persistent low DO:", persistent)

# Safety override decision
safety_override = persistent

print("Safety override:", safety_override)

if safety_override:
    print("AGENT ACTION: ACTIVATE VIRTUAL AERATOR")
else:
    print("AGENT ACTION: CONTINUE MONITORING")

assert decision.state == WarningState.PROVISIONAL_WARNING
assert persistent is True
assert safety_override is True

print("\nPASS: Persistent low-DO override works independently")
