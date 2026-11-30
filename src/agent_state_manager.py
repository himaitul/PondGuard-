
import json
import math
import os

from pathlib import Path
from datetime import datetime


class AgentStateManager:

    MAX_DO_HISTORY = 5
    MAX_GAP_HISTORY = 4
    MAX_ALLOWED_GAP_SECONDS = 60

    def __init__(self, state_file=None):

        project_root = Path(__file__).resolve().parent.parent

        if state_file is None:
            self.state_file = (
                project_root / "outputs" / "agent_state.json"
            )
        else:
            self.state_file = Path(state_file)

        self.state_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        print("AGENT STATE MANAGER INITIALIZED")
        print("State file:", self.state_file)

    def validate_state(self, state):

        if not isinstance(state, dict):
            return False

        if state.get("schema_version") != 1:
            return False

        aerator = state.get("aerator_status")

        if not isinstance(aerator, dict):
            return False

        if type(aerator.get("is_on")) is not bool:
            return False

        if not isinstance(
            aerator.get("activation_time"), str
        ):
            return False

        if not isinstance(aerator.get("reason"), str):
            return False

        do_history = state.get("do_history")
        gap_history = state.get("gap_history")

        if not isinstance(do_history, list):
            return False

        if not isinstance(gap_history, list):
            return False

        if len(do_history) > self.MAX_DO_HISTORY:
            return False

        if len(gap_history) > self.MAX_GAP_HISTORY:
            return False

        if len(gap_history) != max(
            len(do_history) - 1, 0
        ):
            return False

        for value in do_history:

            if isinstance(value, bool):
                return False

            if not isinstance(value, (int, float)):
                return False

            if not math.isfinite(value) or value < 0:
                return False

        for gap in gap_history:

            if isinstance(gap, bool):
                return False

            if not isinstance(gap, (int, float)):
                return False

            if (
                not math.isfinite(gap)
                or gap <= 0
                or gap > self.MAX_ALLOWED_GAP_SECONDS
            ):
                return False

        if not isinstance(
            state.get("last_agent_action"), str
        ):
            return False

        if not isinstance(state.get("saved_at"), str):
            return False

        return True

    def save_state(
        self,
        aerator_status,
        do_history,
        gap_history,
        last_agent_action
    ):

        state = {
            "schema_version": 1,
            "saved_at": datetime.now().isoformat(
                timespec="seconds"
            ),
            "aerator_status": aerator_status,
            "do_history": list(do_history),
            "gap_history": list(gap_history),
            "last_agent_action": last_agent_action
        }

        if not self.validate_state(state):

            print("STATE SAVE REJECTED: INVALID DATA")

            return {
                "success": False,
                "error": "Invalid agent state"
            }

        temporary_file = self.state_file.with_suffix(
            ".tmp"
        )

        try:

            with open(
                temporary_file,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    state,
                    file,
                    indent=4,
                    allow_nan=False
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(
                temporary_file,
                self.state_file
            )

            print("AGENT STATE SAVED")

            return {
                "success": True,
                "state": state,
                "error": None
            }

        except (OSError, TypeError, ValueError) as error:

            print("AGENT STATE SAVE FAILED")
            print("Error:", error)

            try:
                if temporary_file.exists():
                    temporary_file.unlink()
            except OSError:
                pass

            return {
                "success": False,
                "error": str(error)
            }

    def load_state(self):

        if not self.state_file.exists():

            print("NO PREVIOUS AGENT STATE FOUND")

            return {
                "success": False,
                "state": None,
                "error": "State file does not exist"
            }

        try:

            with open(
                self.state_file,
                "r",
                encoding="utf-8"
            ) as file:

                state = json.load(file)

            if not self.validate_state(state):

                print("AGENT STATE REJECTED: INVALID DATA")

                return {
                    "success": False,
                    "state": None,
                    "error": "Saved state validation failed"
                }

            print("AGENT STATE RESTORED")

            return {
                "success": True,
                "state": state,
                "error": None
            }

        except (OSError, json.JSONDecodeError, ValueError) as error:

            print("AGENT STATE LOAD FAILED")
            print("Error:", error)

            return {
                "success": False,
                "state": None,
                "error": str(error)
            }
