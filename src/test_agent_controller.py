
import unittest
import tempfile
from pathlib import Path

from agent_controller import PondGuardAgent
from warning_policy import SensorReading


class TestAgentController(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        base = Path(self.temp_dir.name)

        self.agent = PondGuardAgent(
            state_file=base / "agent_state.json",
            decision_log_file=base / "decision_log.csv",
            memory_log_file=base / "memory_log.csv"
        )

    def test_normal_condition(self):

        reading = SensorReading(
            previous_do=6.0,
            current_do=5.5,
            gap_seconds=20
        )

        decision = self.agent.process_reading(
            reading,
            recent_do_readings=[6.0, 6.1, 6.2],
            recent_gaps=[20, 20]
        )

        self.assertIsNotNone(decision)
        self.assertFalse(decision.warning_triggered)
        self.assertFalse(self.agent.aerator.status.is_on)

    def test_warning_condition(self):

        reading = SensorReading(
            previous_do=5.0,
            current_do=3.5,
            gap_seconds=20
        )

        decision = self.agent.process_reading(
            reading,
            recent_do_readings=[5.0, 4.8, 4.5],
            recent_gaps=[20, 20]
        )

        self.assertIsNotNone(decision)
        self.assertTrue(decision.warning_triggered)
        self.assertTrue(self.agent.aerator.status.is_on)

    def test_persistent_low_do(self):

        reading = SensorReading(
            previous_do=2.5,
            current_do=1.8,
            gap_seconds=20
        )

        self.agent.process_reading(
            reading,
            recent_do_readings=[1.8, 1.7, 1.6, 1.5, 1.4],
            recent_gaps=[20, 20, 20, 20]
        )

        self.assertTrue(self.agent.aerator.status.is_on)
        self.assertEqual(
            self.agent.last_agent_action,
            "SAFETY_OVERRIDE"
        )

    def test_recovery_condition(self):

        self.agent.aerator.activate("Test recovery setup")

        reading = SensorReading(
            previous_do=5.0,
            current_do=5.2,
            gap_seconds=20
        )

        decision = self.agent.process_reading(
            reading,
            recent_do_readings=[5.0, 5.2, 5.3, 5.4, 5.5],
            recent_gaps=[20, 20, 20, 20]
        )

        self.assertIsNotNone(decision)
        self.assertFalse(self.agent.aerator.status.is_on)
        self.assertEqual(
            self.agent.last_agent_action,
            "DEACTIVATE_AERATOR"
        )


if __name__ == "__main__":
    unittest.main()
