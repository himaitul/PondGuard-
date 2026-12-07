
from typing import Any, Dict, Mapping, Optional

from agent_controller import PondGuardAgent
from warning_policy import SensorReading
from multi_sensor_validator import (
    SENSOR_FIELDS,
    validate_multi_sensor_reading,
)


class MultiSensorAgent:
    """
    Six-sensor integration for PondGuard.

    DO remains the authoritative safety input.
    Other sensors are independently validated.
    Ammonia is quality-monitoring only.
    """

    def __init__(
        self,
        agent: Optional[PondGuardAgent] = None,
        state_file: Optional[str] = None,
        decision_log_file: Optional[str] = None,
        memory_log_file: Optional[str] = None,
        log_file: Optional[str] = None,
    ):
        if log_file is not None:
            if decision_log_file is not None:
                raise ValueError(
                    "Use either log_file or decision_log_file, not both."
                )
            decision_log_file = log_file

        self.agent = agent or PondGuardAgent(
            state_file=state_file,
            decision_log_file=decision_log_file,
            memory_log_file=memory_log_file,
        )

        self.sensor_fields = tuple(SENSOR_FIELDS)
        self.processed_readings = 0
        self.rejected_readings = 0
        self.rejected_do_readings = 0

    @staticmethod
    def _to_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value

        if isinstance(value, str):
            return value.strip().lower() in (
                "true", "1", "yes"
            )

        return value == 1

    def process_reading(
        self,
        row: Mapping[str, Any]
    ) -> Dict[str, Any]:

        if not isinstance(row, Mapping):
            raise TypeError(
                "Sensor reading must be a mapping."
            )

        # Validate all six sensors independently.
        validation = validate_multi_sensor_reading(row)

        sensor_report = {}

        for sensor in self.sensor_fields:
            result = validation.sensor_results[sensor]

            sensor_report[sensor] = {
                "is_valid": result.is_valid,
                "status": result.status,
                "value": result.normalized_value,
                "reason": result.reason,
            }

        # Existing DO safety policy remains unchanged.
        reading = SensorReading(
            previous_do=row.get("previous_DO"),
            current_do=row.get("DO"),
            gap_seconds=row.get("previous_gap"),
            current_rapid_change=self._to_bool(
                row.get("rapid_change", False)
            ),
            previous_rapid_change=False,
            current_suspected_spike=self._to_bool(
                row.get("suspected_spike", False)
            ),
            previous_suspected_spike=False,
        )

        decision = self.agent.process_reading(reading)

        self.processed_readings += 1

        do_valid = validation.sensor_results["DO"].is_valid

        # Handle rejected readings safely.
        # The original agent can return None when validation fails.
        if decision is None:
            self.rejected_readings += 1

            if not do_valid:
                self.rejected_do_readings += 1

            return {
                "processed": True,
                "processing_status": "REJECTED_BY_EXISTING_AGENT",
                "timestamp": row.get(
                    "timestamp",
                    row.get("created_at")
                ),
                "sensor_validation": sensor_report,
                "valid_sensor_count": validation.valid_count,
                "invalid_sensor_count": validation.invalid_count,
                "all_sensors_valid": validation.all_valid,
                "do_valid": do_valid,
                "ammonia_used_for_decision": False,
                "warning_state": None,
                "warning_triggered": False,
                "provisional": False,
                "decision_reason": (
                    "Existing Agent rejected the reading. "
                    "Check its decision log for the rejection reason."
                ),
                "agent_action": "NO_NEW_ACTION",
                "aerator_on": self.agent.aerator.status.is_on,
                "persistent_low_do_override": False,
            }

        # A valid Agent decision.
        return {
            "processed": True,
            "processing_status": "PROCESSED",
            "timestamp": row.get(
                "timestamp",
                row.get("created_at")
            ),
            "sensor_validation": sensor_report,
            "valid_sensor_count": validation.valid_count,
            "invalid_sensor_count": validation.invalid_count,
            "all_sensors_valid": validation.all_valid,
            "do_valid": do_valid,
            "ammonia_used_for_decision": False,
            "warning_state": decision.state.value,
            "warning_triggered": decision.warning_triggered,
            "provisional": decision.provisional,
            "decision_reason": decision.reason,
            "agent_action": self.agent.last_agent_action,
            "aerator_on": self.agent.aerator.status.is_on,
            "persistent_low_do_override": (
                self.agent.last_agent_action == "SAFETY_OVERRIDE"
            ),
        }

    def get_statistics(self) -> Dict[str, int]:
        return {
            "processed_readings": self.processed_readings,
            "rejected_readings": self.rejected_readings,
            "rejected_do_readings": self.rejected_do_readings,
        }
