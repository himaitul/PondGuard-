
from dataclasses import dataclass
from datetime import datetime


@dataclass
class AeratorStatus:
    is_on: bool = False
    activation_time: str = ""
    reason: str = ""


class VirtualAerator:

    def __init__(self):
        self.status = AeratorStatus()

    def activate(self, reason):

        if not self.status.is_on:
            self.status.is_on = True

            self.status.activation_time = datetime.now().isoformat(
                timespec="seconds"
            )

            print("VIRTUAL AERATOR: ON")

        else:
            print("VIRTUAL AERATOR: ALREADY ON")

        # Always update the latest activation reason
        self.status.reason = reason

        print("Reason:", reason)

    def deactivate(self, reason):

        if self.status.is_on:
            self.status.is_on = False
            print("VIRTUAL AERATOR: OFF")

        else:
            print("VIRTUAL AERATOR: ALREADY OFF")

        self.status.reason = reason

        print("Reason:", reason)

    def get_status(self):

        return {
            "is_on": self.status.is_on,
            "activation_time": self.status.activation_time,
            "reason": self.status.reason
        }
