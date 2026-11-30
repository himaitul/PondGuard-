
from dataclasses import dataclass
from enum import Enum


# Warning thresholds
WARNING_DROP_THRESHOLD = 1.0

# Persistent low-DO safety settings
LOW_DO_THRESHOLD = 2.0
MIN_CONSECUTIVE_LOW_READINGS = 5
MAX_ALLOWED_GAP_SECONDS = 60


class WarningState(Enum):
    NORMAL = "NORMAL"
    PROVISIONAL_WARNING = "PROVISIONAL_WARNING"
    CONFIRMED_WARNING = "CONFIRMED_WARNING"
    CRITICAL_LOW_DO = "CRITICAL_LOW_DO"


@dataclass
class SensorReading:
    previous_do: float
    current_do: float
    gap_seconds: float
    current_rapid_change: bool = False
    previous_rapid_change: bool = False
    current_suspected_spike: bool = False
    previous_suspected_spike: bool = False


@dataclass
class WarningDecision:
    state: WarningState
    warning_triggered: bool
    provisional: bool
    reason: str


def evaluate_warning(reading: SensorReading) -> WarningDecision:

    # Validate the sensor reading interval
    if reading.gap_seconds <= 0:
        return WarningDecision(
            WarningState.NORMAL,
            False,
            False,
            "Invalid timestamp interval"
        )

    if reading.gap_seconds > MAX_ALLOWED_GAP_SECONDS:
        return WarningDecision(
            WarningState.NORMAL,
            False,
            False,
            "Reading gap exceeds allowed limit"
        )

    # Calculate dissolved oxygen drop
    do_drop = reading.previous_do - reading.current_do

    # Check warning threshold
    if do_drop < WARNING_DROP_THRESHOLD:
        return WarningDecision(
            WarningState.NORMAL,
            False,
            False,
            "No warning threshold reached"
        )

    # Check sensor quality flags
    suspicious = (
        reading.current_rapid_change
        or reading.previous_rapid_change
        or reading.current_suspected_spike
        or reading.previous_suspected_spike
    )

    if suspicious:
        return WarningDecision(
            WarningState.PROVISIONAL_WARNING,
            True,
            True,
            f"DO drop of {do_drop:.2f}; sensor quality requires verification"
        )

    return WarningDecision(
        WarningState.CONFIRMED_WARNING,
        True,
        False,
        f"Valid DO drop detected: {do_drop:.2f}"
    )


def check_persistent_low_do(
    do_readings: list[float],
    gap_seconds: list[float]
) -> bool:

    if len(do_readings) != len(gap_seconds) + 1:
        return False

    consecutive_count = 1 if do_readings and do_readings[0] < LOW_DO_THRESHOLD else 0

    for index in range(1, len(do_readings)):

        valid_gap = (
            0 < gap_seconds[index - 1] <= MAX_ALLOWED_GAP_SECONDS
        )

        if not valid_gap:
            consecutive_count = 0

        if do_readings[index] < LOW_DO_THRESHOLD and valid_gap:
            consecutive_count += 1
        elif do_readings[index] >= LOW_DO_THRESHOLD:
            consecutive_count = 0

        if consecutive_count >= MIN_CONSECUTIVE_LOW_READINGS:
            return True

    return False
