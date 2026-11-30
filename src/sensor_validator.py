
import math
from dataclasses import dataclass


MAX_ALLOWED_GAP_SECONDS = 60


@dataclass
class ValidationResult:
    is_valid: bool
    reason: str
    normalized_do: float = None
    normalized_gap_seconds: float = None


def validate_sensor_reading(do_value, gap_seconds):

    # Check missing values
    if do_value is None:
        return ValidationResult(
            False,
            "DO value is missing"
        )

    if gap_seconds is None:
        return ValidationResult(
            False,
            "Timestamp gap is missing"
        )

    # Reject Boolean values
    if isinstance(do_value, bool):
        return ValidationResult(
            False,
            "Boolean DO value is invalid"
        )

    if isinstance(gap_seconds, bool):
        return ValidationResult(
            False,
            "Boolean timestamp gap is invalid"
        )

    # Convert values to numeric format
    try:
        do_value = float(do_value)
        gap_seconds = float(gap_seconds)

    except (TypeError, ValueError, OverflowError):
        return ValidationResult(
            False,
            "Sensor values must be numeric"
        )

    # Reject NaN and infinity
    if not math.isfinite(do_value):
        return ValidationResult(
            False,
            "DO value is not finite"
        )

    if not math.isfinite(gap_seconds):
        return ValidationResult(
            False,
            "Timestamp gap is not finite"
        )

    # Reject negative DO
    if do_value < 0:
        return ValidationResult(
            False,
            "Negative DO value is invalid"
        )

    # Validate timestamp gap
    if gap_seconds <= 0:
        return ValidationResult(
            False,
            "Invalid timestamp gap"
        )

    if gap_seconds > MAX_ALLOWED_GAP_SECONDS:
        return ValidationResult(
            False,
            "Timestamp gap exceeds allowed limit"
        )

    # Return normalized values
    return ValidationResult(
        is_valid=True,
        reason="Sensor reading validated successfully",
        normalized_do=do_value,
        normalized_gap_seconds=gap_seconds
    )
