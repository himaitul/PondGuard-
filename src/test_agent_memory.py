
from agent_controller import PondGuardAgent
from warning_policy import SensorReading


agent = PondGuardAgent()


# ==========================================
# TEST 1: NORMAL SENSOR READINGS
# ==========================================

print("\n========== TEST 1: NORMAL SENSOR READINGS ==========")

normal_readings = [
    (6.0, 5.9),
    (5.9, 5.8),
    (5.8, 5.7),
    (5.7, 5.6),
    (5.6, 5.5)
]

for previous_do, current_do in normal_readings:

    reading = SensorReading(
        previous_do=previous_do,
        current_do=current_do,
        gap_seconds=20
    )

    agent.process_reading(reading)


# ==========================================
# TEST 2: WARNING DETECTION
# ==========================================

print("\n========== TEST 2: WARNING DETECTION ==========")

reading = SensorReading(
    previous_do=5.5,
    current_do=4.0,
    gap_seconds=20
)

agent.process_reading(reading)


# ==========================================
# TEST 3: PERSISTENT LOW DO SAFETY OVERRIDE
# ==========================================

print("\n========== TEST 3: PERSISTENT LOW DO ==========")

low_do_values = [1.8, 1.7, 1.6, 1.5, 1.4]

previous_do = 2.0

for current_do in low_do_values:

    reading = SensorReading(
        previous_do=previous_do,
        current_do=current_do,
        gap_seconds=20
    )

    agent.process_reading(reading)

    previous_do = current_do


# ==========================================
# TEST 4: RECOVERY VERIFICATION
# ==========================================

print("\n========== TEST 4: RECOVERY VERIFICATION ==========")

recovery_values = [4.5, 4.6, 4.7, 4.8, 4.9]

previous_do = 4.4

for current_do in recovery_values:

    reading = SensorReading(
        previous_do=previous_do,
        current_do=current_do,
        gap_seconds=20
    )

    agent.process_reading(reading)

    previous_do = current_do


# ==========================================
# FINAL AGENT STATUS
# ==========================================

print("\n========== FINAL AGENT STATUS ==========")

print("DO History:", list(agent.do_history))
print("Gap History:", list(agent.gap_history))

print("Aerator Status:", agent.aerator.get_status())


# ==========================================
# FINAL ASSERTIONS
# ==========================================

assert len(agent.do_history) == 5
assert len(agent.gap_history) == 4

assert agent.aerator.status.is_on is False

print("\n========== ALL AGENT MEMORY TESTS COMPLETED ==========")
