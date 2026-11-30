
"""
Regression tests for PondGuard warning sensor flags.
"""

from warning_policy import (
    SensorReading,
    WarningState,
    evaluate_warning
)


def run_test(name, reading, expected_state):

    decision = evaluate_warning(reading)

    assert decision.state == expected_state, (
        f"{name} FAILED: "
        f"Expected {expected_state}, got {decision.state}"
    )

    print(f"PASS: {name}")


def main():

    print("\n========== SENSOR FLAG REGRESSION TESTS ==========")

    # Test 1: Current rapid change
    run_test(
        "Current rapid change produces provisional warning",
        SensorReading(
            previous_do=6.0,
            current_do=4.0,
            gap_seconds=20,
            current_rapid_change=True
        ),
        WarningState.PROVISIONAL_WARNING
    )

    # Test 2: Previous rapid change
    run_test(
        "Previous rapid change produces provisional warning",
        SensorReading(
            previous_do=6.0,
            current_do=4.0,
            gap_seconds=20,
            previous_rapid_change=True
        ),
        WarningState.PROVISIONAL_WARNING
    )

    # Test 3: Current suspected spike
    run_test(
        "Current suspected spike produces provisional warning",
        SensorReading(
            previous_do=6.0,
            current_do=4.0,
            gap_seconds=20,
            current_suspected_spike=True
        ),
        WarningState.PROVISIONAL_WARNING
    )

    # Test 4: Previous suspected spike
    run_test(
        "Previous suspected spike produces provisional warning",
        SensorReading(
            previous_do=6.0,
            current_do=4.0,
            gap_seconds=20,
            previous_suspected_spike=True
        ),
        WarningState.PROVISIONAL_WARNING
    )

    # Test 5: No sensor flags
    run_test(
        "No sensor flags produces confirmed warning",
        SensorReading(
            previous_do=6.0,
            current_do=4.0,
            gap_seconds=20
        ),
        WarningState.CONFIRMED_WARNING
    )

    # Test 6: Insufficient DO drop
    run_test(
        "Insufficient DO drop produces normal state",
        SensorReading(
            previous_do=6.0,
            current_do=5.5,
            gap_seconds=20,
            current_rapid_change=True
        ),
        WarningState.NORMAL
    )

    # Test 7: Invalid gap
    run_test(
        "Invalid gap produces normal state",
        SensorReading(
            previous_do=6.0,
            current_do=4.0,
            gap_seconds=0,
            current_rapid_change=True
        ),
        WarningState.NORMAL
    )

    # Test 8: Gap exceeds maximum
    run_test(
        "Excessive gap produces normal state",
        SensorReading(
            previous_do=6.0,
            current_do=4.0,
            gap_seconds=61,
            previous_rapid_change=True
        ),
        WarningState.NORMAL
    )

    print("\nALL 8 SENSOR FLAG REGRESSION TESTS PASSED")


if __name__ == "__main__":
    main()
