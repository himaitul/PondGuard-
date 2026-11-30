
from sensor_validator import validate_sensor_reading


# TEST 1: Valid reading
print("\n========== TEST 1: VALID READING ==========")

result = validate_sensor_reading(5.5, 20)

print(result)
assert result.is_valid is True


# TEST 2: Missing DO
print("\n========== TEST 2: MISSING DO ==========")

result = validate_sensor_reading(None, 20)

print(result)
assert result.is_valid is False


# TEST 3: Negative DO
print("\n========== TEST 3: NEGATIVE DO ==========")

result = validate_sensor_reading(-2.0, 20)

print(result)
assert result.is_valid is False


# TEST 4: Non-numeric DO
print("\n========== TEST 4: NON-NUMERIC DO ==========")

result = validate_sensor_reading("invalid", 20)

print(result)
assert result.is_valid is False


# TEST 5: Zero timestamp gap
print("\n========== TEST 5: ZERO TIMESTAMP GAP ==========")

result = validate_sensor_reading(5.5, 0)

print(result)
assert result.is_valid is False


# TEST 6: Excessive timestamp gap
print("\n========== TEST 6: EXCESSIVE GAP ==========")

result = validate_sensor_reading(5.5, 75)

print(result)
assert result.is_valid is False


# TEST 7: NaN DO
print("\n========== TEST 7: NAN DO ==========")

result = validate_sensor_reading(float("nan"), 20)

print(result)
assert result.is_valid is False


# TEST 8: Infinite DO
print("\n========== TEST 8: INFINITE DO ==========")

result = validate_sensor_reading(float("inf"), 20)

print(result)
assert result.is_valid is False


# TEST 9: Missing timestamp gap
print("\n========== TEST 9: MISSING GAP ==========")

result = validate_sensor_reading(5.5, None)

print(result)
assert result.is_valid is False


print("\n========== ALL SENSOR VALIDATION TESTS PASSED ==========")
