from evaluation_agent_adapter import EvaluationAgentAdapter
from warning_policy import SensorReading


def main():

    adapter = EvaluationAgentAdapter()

    try:

        agent = adapter.agent

        reading = SensorReading(
            previous_do=5.0,
            current_do=3.5,
            gap_seconds=24,
            current_rapid_change=False,
            previous_rapid_change=False,
            current_suspected_spike=False,
            previous_suspected_spike=False
        )

        result = agent.process_reading(reading)

        print("\n========== EVALUATION AGENT TEST ==========")

        print("Warning result:", result)
        print("Agent action:", agent.last_agent_action)
        print("Aerator ON:", agent.aerator.status.is_on)

        assert agent.last_agent_action == "ACTIVATE_AERATOR"
        assert agent.aerator.status.is_on is True

        print("\nPASS: Evaluation agent processed reading successfully")

    finally:
        adapter.close()


if __name__ == "__main__":
    main()
