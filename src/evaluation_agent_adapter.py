
"""
PondGuard Evaluation Agent Adapter

Provides an isolated environment for evaluating
the real PondGuard agent without modifying production files.
"""

import tempfile
from pathlib import Path
from collections import deque

from agent_controller import PondGuardAgent
from decision_logger import DecisionLogger
from agent_memory_logger import AgentMemoryLogger
from agent_state_manager import AgentStateManager
from virtual_aerator import VirtualAerator
from telegram_notifier import TelegramNotifier


class EvaluationAgentAdapter:

    def __init__(self):

        # Create an isolated temporary directory
        self.temp_directory = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_directory.name)

        # Create agent without running production initialization
        self.agent = PondGuardAgent.__new__(PondGuardAgent)

        # Initialize agent components
        self.agent.aerator = VirtualAerator()
        self.agent.do_history = deque(maxlen=5)
        self.agent.gap_history = deque(maxlen=4)

        # Initialize isolated decision logger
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

        # Initialize isolated memory logger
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

        # Initialize a real state manager using a temporary state file
        self.agent.state_manager = AgentStateManager(
            state_file=self.temp_path / "agent_state.json"
        )

        # Initialize Telegram integration
        self.agent.telegram_notifier = TelegramNotifier()
        self.agent.last_notified_warning_state = None

        # Initialize agent state
        self.agent.last_agent_action = "STARTUP"

        # Skip production state restoration.
        # Evaluation starts with a clean agent state.
        self.agent.restore_agent_state = lambda: None

        print("EVALUATION AGENT ADAPTER INITIALIZED")
        print("Temporary directory:", self.temp_path)
        print("Decision log:", self.agent.logger.log_file)
        print("Memory log:", self.agent.memory_logger.log_file)
        print(
            "State file:",
            self.agent.state_manager.state_file
        )
        print("Telegram notifier initialized for evaluation")

    def close(self):

        # Remove temporary evaluation files
        self.temp_directory.cleanup()
        print("EVALUATION TEMPORARY FILES CLEANED UP")
