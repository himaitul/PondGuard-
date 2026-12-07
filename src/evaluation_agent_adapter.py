
"""
PondGuard Evaluation Agent Adapter

Runs the real PondGuard agent in an isolated evaluation environment.
Evaluation notifications are suppressed to protect production Telegram.
"""

import tempfile
from pathlib import Path
from collections import deque

from agent_controller import PondGuardAgent
from decision_logger import DecisionLogger
from agent_memory_logger import AgentMemoryLogger
from agent_state_manager import AgentStateManager
from virtual_aerator import VirtualAerator


class EvaluationTelegramNotifier:
    """Suppress all Telegram notifications during evaluation."""

    def send_message(self, message):
        return False

    def notify_warning(self, warning_state, current_do):
        return False

    def notify_critical(self, current_do):
        return False

    def notify_aerator(self, action, status):
        return False

    def notify_recovery(self, current_do):
        return False

    def flush_pending(self):
        return False

    def get_pending_count(self):
        return 0


class EvaluationAgentAdapter:

    def __init__(self):

        # Create an isolated temporary directory.
        self.temp_directory = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_directory.name)

        # Create agent without production initialization.
        self.agent = PondGuardAgent.__new__(PondGuardAgent)

        # Initialize agent components.
        self.agent.aerator = VirtualAerator()
        self.agent.do_history = deque(maxlen=5)
        self.agent.gap_history = deque(maxlen=4)

        # Initialize isolated decision logger.
        self.agent.logger = DecisionLogger.__new__(DecisionLogger)
        self.agent.logger.output_directory = self.temp_path
        self.agent.logger.log_file = self.temp_path / "decision_log.csv"

        self.agent.logger.fieldnames = [
            "timestamp",
            "previous_do",
            "current_do",
            "gap_seconds",
            "validation_status",
            "warning_state",
            "warning_triggered",
            "persistent_low_do",
            "agent_action",
            "aerator_status",
            "decision_reason"
        ]

        self.agent.logger.initialized = True

        # Initialize isolated memory logger.
        self.agent.memory_logger = AgentMemoryLogger.__new__(
            AgentMemoryLogger
        )

        self.agent.memory_logger.output_directory = self.temp_path
        self.agent.memory_logger.log_file = self.temp_path / "memory_log.csv"

        self.agent.memory_logger.fieldnames = [
            "timestamp",
            "do_history",
            "gap_history",
            "memory_readings",
            "agent_action",
            "decision_reason"
        ]

        self.agent.memory_logger.initialized = True

        # Use a temporary state file.
        self.agent.state_manager = AgentStateManager(
            state_file=self.temp_path / "agent_state.json"
        )

        # Completely suppress Telegram during evaluation.
        self.agent.telegram_notifier = EvaluationTelegramNotifier()

        self.agent.last_notified_warning_state = None
        self.agent.last_agent_action = "STARTUP"

        # Start evaluation with a clean agent state.
        self.agent.restore_agent_state = lambda: None

        print("EVALUATION AGENT ADAPTER INITIALIZED")
        print("Temporary directory:", self.temp_path)
        print("Decision log:", self.agent.logger.log_file)
        print("Memory log:", self.agent.memory_logger.log_file)
        print("State file:", self.agent.state_manager.state_file)
        print("Telegram notifications: SUPPRESSED")

    def close(self):
        """Remove temporary evaluation files."""

        self.temp_directory.cleanup()
        print("EVALUATION TEMPORARY FILES CLEANED UP")
