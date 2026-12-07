import tempfile
import unittest
from pathlib import Path

import pandas as pd

from agent_controller import PondGuardAgent
from multi_sensor_agent import MultiSensorAgent
from report_export import count_processed_readings, count_rejected_readings
from warning_policy import SensorReading


class ReportExportCountTests(unittest.TestCase):
    def test_rejected_variants_are_counted(self):
        frame = pd.DataFrame({
            "processing_status": [
                "PROCESSED",
                "REJECTED_BY_EXISTING_AGENT",
                "REJECTED_SENSOR_VALIDATION",
                "ERROR",
                None,
            ]
        })
        self.assertEqual(count_rejected_readings(frame), 2)
        self.assertEqual(count_processed_readings(frame), 1)


class AgentRegressionTests(unittest.TestCase):
    def make_agent(self, directory, **kwargs):
        root = Path(directory)
        return PondGuardAgent(
            state_file=str(root / "state.json"),
            decision_log_file=str(root / "decisions.csv"),
            memory_log_file=str(root / "memory.csv"),
            **kwargs,
        )

    def test_legacy_log_file_argument_is_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            agent = PondGuardAgent(
                state_file=str(root / "state.json"),
                log_file=str(root / "legacy-decisions.csv"),
                memory_log_file=str(root / "memory.csv"),
            )
            self.assertEqual(agent.logger.log_file, root / "legacy-decisions.csv")

            multi = MultiSensorAgent(
                state_file=str(root / "multi-state.json"),
                log_file=str(root / "multi-decisions.csv"),
                memory_log_file=str(root / "multi-memory.csv"),
            )
            self.assertEqual(multi.agent.logger.log_file, root / "multi-decisions.csv")

    def test_agent_decision_logging_uses_injected_path(self):
        with tempfile.TemporaryDirectory() as directory:
            agent = self.make_agent(directory)
            result = agent.log_decision(
                agent_action="NO_ACTION",
                decision_reason="Regression test",
            )
            self.assertTrue(result["success"])
            self.assertEqual(
                agent.logger.log_file,
                Path(directory) / "decisions.csv",
            )

    def test_agent_memory_integration_uses_injected_path(self):
        with tempfile.TemporaryDirectory() as directory:
            agent = self.make_agent(directory)
            result = agent.log_memory_snapshot(
                agent_action="NO_ACTION",
                decision_reason="Regression test",
            )
            self.assertTrue(result["success"])
            self.assertEqual(
                agent.memory_logger.log_file,
                Path(directory) / "memory.csv",
            )

    def test_agent_restart_restores_saved_state(self):
        with tempfile.TemporaryDirectory() as directory:
            first = self.make_agent(directory)
            first.aerator.activate("Restart recovery test")
            first.last_agent_action = "SAFETY_OVERRIDE"
            first.do_history.extend([1.8, 1.7])
            first.gap_history.append(20.0)
            self.assertTrue(first.save_agent_state()["success"])

            second = self.make_agent(directory)
            self.assertTrue(second.aerator.status.is_on)
            self.assertEqual(second.last_agent_action, "SAFETY_OVERRIDE")
            self.assertEqual(list(second.do_history), [1.8, 1.7])
            self.assertEqual(list(second.gap_history), [20.0])

    def test_invalid_do_does_not_activate_virtual_aerator(self):
        with tempfile.TemporaryDirectory() as directory:
            agent = self.make_agent(directory)
            reading = SensorReading(
                previous_do=4.0,
                current_do=-1.0,
                gap_seconds=20.0,
                current_rapid_change=False,
                previous_rapid_change=False,
                current_suspected_spike=False,
                previous_suspected_spike=False,
            )
            result = agent.process_reading(reading)
            self.assertIsNone(result)
            self.assertFalse(agent.aerator.status.is_on)
            self.assertEqual(agent.last_agent_action, "REJECT_SENSOR_READING")


if __name__ == "__main__":
    unittest.main()
