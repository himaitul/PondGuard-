
import unittest
import tempfile
from pathlib import Path

from agent_controller import PondGuardAgent
from warning_policy import SensorReading


class TestAgentValidation(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        base = Path(self.temp_dir.name)

        self.agent = PondGuardAgent(
            state_file=base / "agent_state.json",
            decision_log_file=base / "decision_log.csv",
            memory_log_file=base / "memory_log.csv"
        )

    def test_valid_readings_update_history(self):

        readings = [
            SensorReading(5.9, 5.8, 20),
            SensorReading(5.8, 5.7, 20),
            SensorReading(5.7, 5.6, 20)
        ]

        for reading in readings:

            result = self.agent.process_reading(reading)

            self.assertIsNotNone(result)

        self.assertEqual(len(self.agent.do_history), 3)
        self.assertEqual(len(self.agent.gap_history), 2)

    def test_missing_do_clears_history(self):

        self.agent.process_reading(
            SensorReading(5.9, 5.8, 20)
        )

        result = self.agent.process_reading(
            SensorReading(5.8, None, 20)
        )

        self.assertIsNone(result)
        self.assertEqual(len(self.agent.do_history), 0)
        self.assertEqual(len(self.agent.gap_history), 0)

    def test_negative_do_clears_history(self):

        self.agent.process_reading(
            SensorReading(5.9, 5.8, 20)
        )

        result = self.agent.process_reading(
            SensorReading(5.8, -1.0, 20)
        )

        self.assertIsNone(result)
        self.assertEqual(len(self.agent.do_history), 0)
        self.assertEqual(len(self.agent.gap_history), 0)

    def test_excessive_gap_stores_new_baseline(self):

        result = self.agent.process_reading(
            SensorReading(5.8, 5.5, 120)
        )

        self.assertIsNone(result)
        self.assertEqual(len(self.agent.do_history), 1)
        self.assertEqual(self.agent.do_history[-1], 5.5)
        self.assertEqual(len(self.agent.gap_history), 0)

    def test_invalid_reading_does_not_turn_off_aerator(self):

        self.agent.aerator.activate("Safety preservation test")

        result = self.agent.process_reading(
            SensorReading(5.0, None, 20)
        )

        self.assertIsNone(result)
        self.assertTrue(self.agent.aerator.status.is_on)

    def test_valid_reading_after_reset_creates_new_baseline(self):

        self.agent.process_reading(
            SensorReading(5.0, None, 20)
        )

        result = self.agent.process_reading(
            SensorReading(5.0, 4.8, 20)
        )

        self.assertIsNotNone(result)
        self.assertEqual(len(self.agent.do_history), 1)
        self.assertEqual(len(self.agent.gap_history), 0)


if __name__ == "__main__":
    unittest.main()
