
from sensor_validator import validate_sensor_reading
from agent_controller import PondGuardAgent
from warning_policy import SensorReading


# TEST 1: Normal numeric values
print("\n========== TEST 1: NUMERIC VALUES ==========")

result = validate_sensor_reading(5.5, 20)

assert result.is_valid is True
assert result.normalized_do == 5.5
assert result.normalized_gap_seconds == 20.0

print("PASS: Numeric values normalized")


# TEST 2: Numeric strings
print("\n========== TEST 2: NUMERIC STRINGS ==========")

result = validate_sensor_reading("5.5", "20")

assert result.is_valid is True
assert result.normalized_do == 5.5
assert result.normalized_gap_seconds == 20.0

assert isinstance(result.normalized_do, float)
assert isinstance(result.normalized_gap_seconds, float)

print("PASS: Numeric strings converted to floats")


# TEST 3: Boolean DO
print("\n========== TEST 3: BOOLEAN DO ==========")

result = validate_sensor_reading(True, 20)

assert result.is_valid is False

print("PASS: Boolean DO rejected")


# TEST 4: Boolean gap
print("\n========== TEST 4: BOOLEAN GAP ==========")

result = validate_sensor_reading(5.5, False)

assert result.is_valid is False

print("PASS: Boolean gap rejected")


# TEST 5: NaN
print("\n========== TEST 5: NAN ==========")

result = validate_sensor_reading(float("nan"), 20)

assert result.is_valid is False

print("PASS: NaN rejected")


# TEST 6: Infinity
print("\n========== TEST 6: INFINITY ==========")

result = validate_sensor_reading(5.5, float("inf"))

assert result.is_valid is False

print("PASS: Infinity rejected")


# TEST 7: Invalid string
print("\n========== TEST 7: INVALID STRING ==========")

result = validate_sensor_reading("hello", 20)

assert result.is_valid is False

print("PASS: Invalid string rejected")


# TEST 8: Numeric strings through Agent
print("\n========== TEST 8: AGENT NORMALIZATION ==========")

agent = PondGuardAgent()

reading = SensorReading(
    previous_do="5.5",
    current_do="4.0",
    gap_seconds="20"
)

decision = agent.process_reading(reading)

assert decision is not None
assert decision.warning_triggered is True
assert agent.aerator.status.is_on is True

assert isinstance(agent.do_history[-1], float)

print("PASS: Agent accepts numeric strings")
print("PASS: Warning Policy receives normalized values")
print("PASS: Aerator activated correctly")


print("\n==============================================")
print("ALL NORMALIZATION TESTS PASSED")
print("==============================================")
