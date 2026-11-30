from dataclasses import dataclass
from math import isfinite, isnan
from typing import Any, Dict, Mapping


# --------------------------------------------------
# Configuration
# --------------------------------------------------

SENSOR_FIELDS = (
    "DO",
    "Temperature",
    "Turbidity",
    "pH",
    "Ammonia",
    "Nitrate",
)


# --------------------------------------------------
# Validation result models
# --------------------------------------------------

@dataclass(frozen=True)
class SensorFieldValidation:
    sensor: str
    is_valid: bool
    status: str
    normalized_value: float = None
    reason: str = ""


@dataclass(frozen=True)
class MultiSensorValidationResult:
    sensor_results: Dict[str, SensorFieldValidation]
    valid_sensors: tuple
    invalid_sensors: tuple

    @property
    def all_valid(self) -> bool:
        return len(self.invalid_sensors) == 0

    @property
    def valid_count(self) -> int:
        return len(self.valid_sensors)

    @property
    def invalid_count(self) -> int:
        return len(self.invalid_sensors)


# --------------------------------------------------
# Individual sensor validation
# --------------------------------------------------

def validate_sensor_value(
    sensor: str,
    value: Any
) -> SensorFieldValidation:

    if sensor not in SENSOR_FIELDS:
        return SensorFieldValidation(
            sensor=sensor,
            is_valid=False,
            status="UNKNOWN_SENSOR",
            reason="Sensor is not registered."
        )

    # Detect missing values
    if value is None:
        return SensorFieldValidation(
            sensor=sensor,
            is_valid=False,
            status="MISSING",
            reason="Sensor value is missing."
        )

    if type(value).__name__ == "NAType":
        return SensorFieldValidation(
            sensor=sensor,
            is_valid=False,
            status="MISSING",
            reason="Sensor value is missing."
        )

    if isinstance(value, str) and not value.strip():
        return SensorFieldValidation(
            sensor=sensor,
            is_valid=False,
            status="MISSING",
            reason="Sensor value is empty."
        )

    # Boolean values must not be treated as numeric readings
    if isinstance(value, bool) or type(value).__name__ == "bool_":
        return SensorFieldValidation(
            sensor=sensor,
            is_valid=False,
            status="BOOLEAN",
            reason="Boolean values are not valid sensor readings."
        )

    # Convert numeric input
    try:
        normalized_value = float(value)

    except (TypeError, ValueError, OverflowError):
        return SensorFieldValidation(
            sensor=sensor,
            is_valid=False,
            status="NON_NUMERIC",
            reason="Sensor value cannot be converted to a number."
        )

    # Detect NaN
    if isnan(normalized_value):
        return SensorFieldValidation(
            sensor=sensor,
            is_valid=False,
            status="NAN",
            reason="Sensor value is NaN."
        )

    # Detect positive and negative infinity
    if not isfinite(normalized_value):
        return SensorFieldValidation(
            sensor=sensor,
            is_valid=False,
            status="INFINITE",
            reason="Sensor value is positive or negative infinity."
        )

    return SensorFieldValidation(
        sensor=sensor,
        is_valid=True,
        status="VALID",
        normalized_value=normalized_value,
        reason="Finite numeric value."
    )


# --------------------------------------------------
# Multi-sensor validation
# --------------------------------------------------

def validate_multi_sensor_reading(
    reading: Mapping[str, Any]
) -> MultiSensorValidationResult:

    if not isinstance(reading, Mapping):
        raise TypeError(
            "Reading must be a mapping containing sensor values."
        )

    sensor_results = {}

    valid_sensors = []
    invalid_sensors = []

    for sensor in SENSOR_FIELDS:

        if sensor not in reading:
            result = SensorFieldValidation(
                sensor=sensor,
                is_valid=False,
                status="MISSING",
                reason="Sensor field is absent from the reading."
            )

        else:
            result = validate_sensor_value(
                sensor,
                reading[sensor]
            )

        sensor_results[sensor] = result

        if result.is_valid:
            valid_sensors.append(sensor)
        else:
            invalid_sensors.append(sensor)

    return MultiSensorValidationResult(
        sensor_results=sensor_results,
        valid_sensors=tuple(valid_sensors),
        invalid_sensors=tuple(invalid_sensors)
    )


# --------------------------------------------------
# Standalone validation tests
# --------------------------------------------------

if __name__ == "__main__":

    print("\n" + "=" * 65)
    print("PONDGUARD MULTI-SENSOR VALIDATOR")
    print("=" * 65)

    test_reading = {
        "DO": 5.08,
        "Temperature": 24.4375,
        "Turbidity": 100,
        "pH": 7.32602,
        "Ammonia": float("inf"),
        "Nitrate": 362
    }

    result = validate_multi_sensor_reading(
        test_reading
    )

    print("\nSENSOR VALIDATION RESULTS")

    for sensor, validation in result.sensor_results.items():

        print(
            f"{sensor}: "
            f"status={validation.status}, "
            f"valid={validation.is_valid}, "
            f"value={validation.normalized_value}, "
            f"reason={validation.reason}"
        )

    print("\nSUMMARY")
    print("Valid sensors:", result.valid_count)
    print("Invalid sensors:", result.invalid_count)
    print("All sensors valid:", result.all_valid)

    print("\nINDEPENDENT SENSOR TESTS")

    test_cases = [
        ("Normal value", "DO", 5.08, "VALID"),
        ("Missing value", "Ammonia", None, "MISSING"),
        ("NaN value", "DO", float("nan"), "NAN"),
        ("Positive infinity", "Ammonia", float("inf"), "INFINITE"),
        ("Negative infinity", "Nitrate", float("-inf"), "INFINITE"),
        ("Boolean value", "DO", True, "BOOLEAN"),
        ("Text value", "pH", "invalid", "NON_NUMERIC"),
        ("Numeric string", "Temperature", "24.5", "VALID"),
        ("Unknown sensor", "Salinity", 10, "UNKNOWN_SENSOR")
    ]

    passed = 0

    for name, sensor, value, expected in test_cases:

        actual = validate_sensor_value(
            sensor,
            value
        )

        test_passed = actual.status == expected

        if test_passed:
            passed += 1

        print(
            f"{name}: "
            f"expected={expected}, "
            f"actual={actual.status}, "
            f"{'PASS' if test_passed else 'FAIL'}"
        )

    print("\nFINAL TEST RESULT")
    print(f"Passed: {passed}/{len(test_cases)}")

    if passed != len(test_cases):
        raise RuntimeError(
            "Multi-sensor validator tests failed."
        )

    if result.valid_count != 5:
        raise RuntimeError(
            "Independent sensor validation test failed."
        )

    if result.invalid_sensors != ("Ammonia",):
        raise RuntimeError(
            "Ammonia isolation test failed."
        )

    print("\nPASS: Multi-sensor validator is working.")
    print("No physical sensor thresholds were applied.")
    print("Existing Agent and validator files were not modified.")
