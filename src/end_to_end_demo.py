
"""
PondGuard End-to-End Agent Demonstration

Demonstrates:
1. Simulated sensor input
2. Sensor validation
3. Autonomous warning detection
4. Virtual aerator activation
5. Recovery detection
6. Virtual aerator deactivation

All files are isolated in a temporary directory.
No production logs or agent state are modified.
"""

from evaluation_agent_adapter import EvaluationAgentAdapter
from warning_policy import SensorReading


def display_agent_result(agent, reading, decision, step_name):

    print("\n" + "=" * 60)
    print("DEMONSTRATION:", step_name)
    print("=" * 60)

    print("Previous DO:", reading.previous_do)
    print("Current DO:", reading.current_do)
    print("Time Gap:", reading.gap_seconds, "seconds")

    if decision is None:
        print("Processing Status: REJECTED")
    else:
        print("Processing Status: ACCEPTED")
        print("Warning State:", decision.state.value)
        print("Warning Triggered:", decision.warning_triggered)

    print("Agent Action:", agent.last_agent_action)
    print("Virtual Aerator ON:", agent.aerator.status.is_on)
    print("Decision Reason:", agent.aerator.status.reason)


def main():

    print("\n" + "=" * 60)
    print("PONDGUARD END-TO-END DEMONSTRATION")
    print("=" * 60)

    adapter = EvaluationAgentAdapter()

    agent = adapter.agent

    try:

        # Scenario 1: Sudden DO decrease
        print("\n\nSCENARIO 1: LOW DO WARNING")

        warning_reading = SensorReading(
            previous_do=5.0,
            current_do=3.5,
            gap_seconds=24
        )

        warning_decision = agent.process_reading(
            warning_reading
        )

        display_agent_result(
            agent,
            warning_reading,
            warning_decision,
            "LOW DO DETECTION"
        )

        if not agent.aerator.status.is_on:
            raise RuntimeError(
                "Expected aerator activation did not occur."
            )

        # Scenario 2: Gradual recovery
        print("\n\nSCENARIO 2: DO RECOVERY")

        recovery_values = [
            4.5,
            4.6,
            4.7,
            4.8,
            4.9
        ]

        previous_do = 3.5

        for index, current_do in enumerate(
            recovery_values,
            start=1
        ):

            reading = SensorReading(
                previous_do=previous_do,
                current_do=current_do,
                gap_seconds=24
            )

            decision = agent.process_reading(reading)

            display_agent_result(
                agent,
                reading,
                decision,
                f"RECOVERY READING {index}"
            )

            previous_do = current_do

        # Final demonstration summary
        print("\n\n" + "=" * 60)
        print("FINAL DEMONSTRATION SUMMARY")
        print("=" * 60)

        print("Last Agent Action:", agent.last_agent_action)
        print("Final Aerator Status:", agent.aerator.status.is_on)

        print("\nVALIDATION:")

        if agent.last_agent_action == "DEACTIVATE_AERATOR":
            print("PASS: Agent detected low DO and activated aerator.")
            print("PASS: Agent detected recovery and deactivated aerator.")
            print("PASS: Autonomous decision cycle completed.")
        else:
            print("CHECK: Recovery was not confirmed as expected.")
            print("Last action:", agent.last_agent_action)

        print("\nNOTE:")
        print("Sensor values are simulated demonstration inputs.")
        print("Aerator operation is virtual, not physical.")
        print("No measured DO improvement is claimed.")

    finally:

        adapter.close()


if __name__ == "__main__":
    main()
