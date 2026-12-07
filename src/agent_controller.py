
from collections import deque
from datetime import datetime

from warning_policy import (
    SensorReading,
    evaluate_warning,
    check_persistent_low_do
)

from recovery_policy import evaluate_recovery
from virtual_aerator import VirtualAerator
from sensor_validator import validate_sensor_reading
from decision_logger import DecisionLogger
from agent_memory_logger import AgentMemoryLogger
from agent_state_manager import AgentStateManager
from telegram_notifier import TelegramNotifier


class PondGuardAgent:

    MAX_STATE_AGE_SECONDS = 60

    def __init__(
        self,
        state_file=None,
        decision_log_file=None,
        memory_log_file=None,
        log_file=None
    ):

        if log_file is not None:
            if decision_log_file is not None:
                raise ValueError(
                    "Use either log_file or decision_log_file, not both."
                )
            decision_log_file = log_file

        self.aerator = VirtualAerator()

        self.do_history = deque(maxlen=5)
        self.gap_history = deque(maxlen=4)

        self.logger = DecisionLogger(
            log_file=decision_log_file
        )

        self.memory_logger = AgentMemoryLogger(
            log_file=memory_log_file
        )

        self.state_manager = AgentStateManager(
            state_file=state_file
        )

        # Telegram notification integration
        self.telegram_notifier = TelegramNotifier()

        self.last_notified_warning_state = None

        self.last_agent_action = "STARTUP"

        self.restore_agent_state()

        print("PONDGUARD AGENT INITIALIZED")
        print("Sensor history initialized")
        print("Decision logger connected")
        print("Agent memory logger connected")
        print("Agent state manager connected")
        print("Telegram notifier connected")

    def restore_agent_state(self):

        print("\n========== RESTORING AGENT STATE ==========")

        result = self.state_manager.load_state()

        if not result["success"]:

            print("No valid previous state available")
            print("Starting with default virtual state")

            return

        state = result["state"]
        aerator_data = state["aerator_status"]

        self.aerator.status.is_on = aerator_data["is_on"]
        self.aerator.status.activation_time = aerator_data[
            "activation_time"
        ]
        self.aerator.status.reason = aerator_data["reason"]

        self.last_agent_action = state["last_agent_action"]

        print("Previous Aerator Status:", self.aerator.status.is_on)
        print("Previous Agent Action:", self.last_agent_action)

        try:

            saved_at = datetime.fromisoformat(state["saved_at"])

            age_seconds = (
                datetime.now() - saved_at
            ).total_seconds()

        except (ValueError, TypeError):

            age_seconds = float("inf")

        if 0 <= age_seconds <= self.MAX_STATE_AGE_SECONDS:

            self.do_history.extend(state["do_history"])
            self.gap_history.extend(state["gap_history"])

            print("Recent sensor history restored")
            print("History Age:", age_seconds, "seconds")

        else:

            self.do_history.clear()
            self.gap_history.clear()

            print("Saved sensor history is stale")
            print("Old sensor history discarded")

        if self.aerator.status.is_on:
            print("SAFETY: Previous Aerator ON status preserved")

        print("Agent state restoration completed")

    def save_agent_state(self):

        return self.state_manager.save_state(
            aerator_status=self.aerator.get_status(),
            do_history=list(self.do_history),
            gap_history=list(self.gap_history),
            last_agent_action=self.last_agent_action
        )

    def log_decision(
        self,
        reading=None,
        validation_status="VALID",
        warning_state="UNKNOWN",
        warning_triggered=False,
        persistent_low_do=False,
        agent_action="NONE",
        decision_reason=""
    ):

        return self.logger.log_decision(
            previous_do=(
                reading.previous_do if reading else None
            ),
            current_do=(
                reading.current_do if reading else None
            ),
            gap_seconds=(
                reading.gap_seconds if reading else None
            ),
            validation_status=validation_status,
            warning_state=warning_state,
            warning_triggered=warning_triggered,
            persistent_low_do=persistent_low_do,
            agent_action=agent_action,
            aerator_status=self.aerator.status.is_on,
            decision_reason=decision_reason
        )

    def log_memory_snapshot(
        self,
        agent_action,
        decision_reason
    ):

        return self.memory_logger.log_memory(
            do_history=list(self.do_history),
            gap_history=list(self.gap_history),
            agent_action=agent_action,
            decision_reason=decision_reason
        )

    def send_telegram_notifications(
        self,
        reading,
        decision,
        persistent_low,
        previous_aerator_status,
        agent_action
    ):
        """Send alerts only when important agent events occur."""

        current_do = reading.current_do
        warning_state = decision.state.value

        # Reset warning notification tracking after recovery to NORMAL.
        if warning_state == "NORMAL":
            self.last_notified_warning_state = None

        # Critical low DO or persistent low DO.
        if (
            warning_state == "CRITICAL_LOW_DO"
            or persistent_low
        ):

            if self.last_notified_warning_state != "CRITICAL_LOW_DO":

                self.telegram_notifier.notify_critical(
                    current_do
                )

                self.last_notified_warning_state = "CRITICAL_LOW_DO"

        # Other warning states.
        elif decision.warning_triggered:

            if self.last_notified_warning_state != warning_state:

                self.telegram_notifier.notify_warning(
                    warning_state,
                    current_do
                )

                self.last_notified_warning_state = warning_state

        # Notify only when virtual aerator status changes.
        current_aerator_status = self.aerator.status.is_on

        if current_aerator_status != previous_aerator_status:

            self.telegram_notifier.notify_aerator(
                agent_action,
                current_aerator_status
            )

        # Explicit recovery notification.
        if (
            previous_aerator_status
            and agent_action == "DEACTIVATE_AERATOR"
        ):

            self.telegram_notifier.notify_recovery(
                current_do
            )

    def process_reading(
        self,
        reading,
        recent_do_readings=None,
        recent_gaps=None
    ):

        print("\n========== PONDGUARD AGENT ==========")

        # Optional backward-compatible history input.
        if recent_do_readings is not None:

            if recent_gaps is None:
                raise ValueError(
                    "recent_gaps is required with recent_do_readings"
                )

            if len(recent_do_readings) != len(recent_gaps) + 1:
                raise ValueError(
                    "DO history and gap history are not aligned"
                )

            if len(recent_do_readings) > 5 or len(recent_gaps) > 4:
                raise ValueError(
                    "Provided history exceeds supported limits"
                )

            self.do_history = deque(
                recent_do_readings,
                maxlen=5
            )

            self.gap_history = deque(
                recent_gaps,
                maxlen=4
            )

        # STEP 1: Validate current DO
        current_validation = validate_sensor_reading(
            reading.current_do, 1
        )

        if not current_validation.is_valid:

            print("SENSOR VALIDATION FAILED")
            print("Reason:", current_validation.reason)

            self.do_history.clear()
            self.gap_history.clear()

            self.log_decision(
                reading=reading,
                validation_status="INVALID",
                agent_action="REJECT_SENSOR_READING",
                decision_reason=current_validation.reason
            )

            self.last_agent_action = "REJECT_SENSOR_READING"

            self.log_memory_snapshot(
                agent_action=self.last_agent_action,
                decision_reason=current_validation.reason
            )

            self.save_agent_state()

            print("Sensor history cleared")
            print("Existing aerator status maintained")

            return None

        # STEP 2: Validate previous DO
        previous_validation = validate_sensor_reading(
            reading.previous_do, 1
        )

        if not previous_validation.is_valid:

            print("PREVIOUS SENSOR VALUE INVALID")
            print("Reason:", previous_validation.reason)

            self.do_history.clear()
            self.gap_history.clear()

            self.do_history.append(
                current_validation.normalized_do
            )

            self.log_decision(
                reading=reading,
                validation_status="INVALID",
                agent_action="REJECT_PREVIOUS_READING",
                decision_reason=previous_validation.reason
            )

            self.last_agent_action = "REJECT_PREVIOUS_READING"

            self.log_memory_snapshot(
                agent_action=self.last_agent_action,
                decision_reason=previous_validation.reason
            )

            self.save_agent_state()

            print("Current DO stored as new baseline")

            return None

        # STEP 3: Validate timestamp gap
        gap_validation = validate_sensor_reading(
            reading.current_do,
            reading.gap_seconds
        )

        if not gap_validation.is_valid:

            print("TIMESTAMP VALIDATION FAILED")
            print("Reason:", gap_validation.reason)

            self.do_history.clear()
            self.gap_history.clear()

            self.do_history.append(
                current_validation.normalized_do
            )

            self.log_decision(
                reading=reading,
                validation_status="INVALID",
                agent_action="REJECT_TIMESTAMP_GAP",
                decision_reason=gap_validation.reason
            )

            self.last_agent_action = "REJECT_TIMESTAMP_GAP"

            self.log_memory_snapshot(
                agent_action=self.last_agent_action,
                decision_reason=gap_validation.reason
            )

            self.save_agent_state()

            print("Current DO stored as new baseline")

            return None

        # STEP 4: Normalize sensor values
        normalized_reading = SensorReading(
            previous_do=previous_validation.normalized_do,
            current_do=current_validation.normalized_do,
            gap_seconds=gap_validation.normalized_gap_seconds,
            current_rapid_change=reading.current_rapid_change,
            previous_rapid_change=reading.previous_rapid_change,
            current_suspected_spike=reading.current_suspected_spike,
            previous_suspected_spike=reading.previous_suspected_spike
        )

        reading = normalized_reading

        print("Sensor Validation: PASSED")
        print("Normalized Current DO:", reading.current_do)
        print("Normalized Previous DO:", reading.previous_do)
        print("Normalized Gap:", reading.gap_seconds)

        # STEP 5: Update sensor history
        if self.do_history:
            self.gap_history.append(reading.gap_seconds)

        self.do_history.append(reading.current_do)

        recent_do_readings = list(self.do_history)
        recent_gaps = list(self.gap_history)

        print("Stored DO History:", recent_do_readings)
        print("Stored Gap History:", recent_gaps)

        # STEP 6: Evaluate warning
        decision = evaluate_warning(reading)

        print("Warning State:", decision.state.value)
        print("Warning Triggered:", decision.warning_triggered)
        print("Warning Reason:", decision.reason)

        # STEP 7: Check persistent low DO
        persistent_low = check_persistent_low_do(
            recent_do_readings,
            recent_gaps
        )

        print("Persistent Low DO:", persistent_low)

        # Capture status before making the new decision.
        previous_aerator_status = self.aerator.status.is_on

        # STEP 8: Agent action
        if persistent_low:

            agent_action = "SAFETY_OVERRIDE"
            decision_reason = "Persistent low DO safety override"

            print("AGENT DECISION: SAFETY OVERRIDE")

            self.aerator.activate(decision_reason)

        elif decision.warning_triggered:

            agent_action = "ACTIVATE_AERATOR"
            decision_reason = decision.reason

            print("AGENT DECISION: WARNING DETECTED")

            self.aerator.activate(decision_reason)

        elif self.aerator.status.is_on:

            recovery = evaluate_recovery(
                recent_do_readings,
                recent_gaps
            )

            print("Recovery Confirmed:", recovery.recovery_confirmed)
            print(
                "Consecutive Normal Readings:",
                recovery.consecutive_normal_readings
            )
            print("Recovery Reason:", recovery.reason)

            if recovery.recovery_confirmed:

                agent_action = "DEACTIVATE_AERATOR"
                decision_reason = recovery.reason

                print("AGENT DECISION: RECOVERY CONFIRMED")

                self.aerator.deactivate(decision_reason)

            else:

                agent_action = "KEEP_AERATOR_ON"
                decision_reason = "Recovery conditions not satisfied"

                print("AGENT DECISION: KEEP AERATOR ON")

        else:

            agent_action = "NO_ACTION"
            decision_reason = "No active warning or persistent low DO"

            print("AGENT DECISION: NORMAL CONDITION")

            self.aerator.deactivate(decision_reason)

        # STEP 9: Save decision log
        self.log_decision(
            reading=reading,
            validation_status="VALID",
            warning_state=decision.state.value,
            warning_triggered=decision.warning_triggered,
            persistent_low_do=persistent_low,
            agent_action=agent_action,
            decision_reason=decision_reason
        )

        # STEP 10: Save agent memory snapshot
        memory_result = self.log_memory_snapshot(
            agent_action=agent_action,
            decision_reason=decision_reason
        )

        print("Memory Snapshot Saved:", memory_result["success"])

        # STEP 11: Save persistent agent state
        self.last_agent_action = agent_action

        state_result = self.save_agent_state()

        print("Agent State Saved:", state_result["success"])
        print("Aerator Status:", self.aerator.get_status())

        # STEP 12: Telegram notifications
        try:
            self.send_telegram_notifications(
                reading=reading,
                decision=decision,
                persistent_low=persistent_low,
                previous_aerator_status=previous_aerator_status,
                agent_action=agent_action
            )

        except Exception as error:
            print("Telegram integration error:", error)
            print("Agent decision remains unchanged.")

        return decision
