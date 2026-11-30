
from dataclasses import dataclass


RECOVERY_DO_THRESHOLD = 4.0
MIN_CONSECUTIVE_NORMAL_READINGS = 5
MAX_ALLOWED_GAP_SECONDS = 60


@dataclass
class RecoveryDecision:
    recovery_confirmed: bool
    consecutive_normal_readings: int
    reason: str


def evaluate_recovery(do_readings, gap_seconds):

    if len(do_readings) != len(gap_seconds) + 1:
        return RecoveryDecision(
            False,
            0,
            "Invalid reading and gap count"
        )

    consecutive_count = 0

    for index, current_do in enumerate(do_readings):

        if current_do < RECOVERY_DO_THRESHOLD:
            consecutive_count = 0
            continue

        if index > 0:

            gap = gap_seconds[index - 1]

            if gap <= 0 or gap > MAX_ALLOWED_GAP_SECONDS:
                consecutive_count = 0
                continue

        consecutive_count += 1

    if consecutive_count >= MIN_CONSECUTIVE_NORMAL_READINGS:
        return RecoveryDecision(
            True,
            consecutive_count,
            "Recovery confirmed: consecutive normal DO readings"
        )

    return RecoveryDecision(
        False,
        consecutive_count,
        "Recovery not yet confirmed"
    )
