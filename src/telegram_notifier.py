
import os
import json
import urllib.request
import urllib.parse
import urllib.error

from pathlib import Path
from datetime import datetime, timezone


class TelegramNotifier:
    """Telegram notifications with persistent offline queue."""

    def __init__(self, chat_id=None, queue_file=None):
        self.bot_token = os.getenv("PONDGUARD_TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.getenv("PONDGUARD_TELEGRAM_CHAT_ID")

        # Telegram requires both credentials.
        self.enabled = bool(self.bot_token and self.chat_id)

        # Use a custom queue when supplied (e.g. isolated evaluation).
        if queue_file is None:
            project_root = Path(__file__).resolve().parent.parent
            output_dir = project_root / "outputs"
            output_dir.mkdir(parents=True, exist_ok=True)

            self.queue_file = output_dir / "telegram_pending_alerts.json"
        else:
            self.queue_file = Path(queue_file)
            self.queue_file.parent.mkdir(parents=True, exist_ok=True)

        if not self.queue_file.exists():
            self._save_queue([])

        if self.enabled:
            print("PondGuard Telegram notifier initialized.")
        else:
            print("Telegram notifier disabled: credentials unavailable.")

    def _load_queue(self):
        try:
            with open(self.queue_file, "r", encoding="utf-8") as file:
                data = json.load(file)

            return data if isinstance(data, list) else []

        except (OSError, json.JSONDecodeError):
            print("Warning: Could not read Telegram queue.")
            return []

    def _save_queue(self, queue):
        temporary_file = self.queue_file.with_suffix(".tmp")

        with open(temporary_file, "w", encoding="utf-8") as file:
            json.dump(queue, file, indent=4, ensure_ascii=False)

        os.replace(temporary_file, self.queue_file)

    def _add_to_queue(self, message):
        queue = self._load_queue()

        queue.append({
            "message": message,
            "created_at": datetime.now(timezone.utc).isoformat()
        })

        self._save_queue(queue)

        print(
            f"Telegram offline: alert saved locally. "
            f"Pending alerts: {len(queue)}"
        )

    def _send_direct(self, message):
        if not self.enabled:
            return False

        url = (
            f"https://api.telegram.org/bot"
            f"{self.bot_token}/sendMessage"
        )

        data = urllib.parse.urlencode({
            "chat_id": self.chat_id,
            "text": message
        }).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                result = json.loads(response.read().decode("utf-8"))

            return result.get("ok", False)

        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            ValueError
        ) as error:
            print(f"Telegram delivery failed: {error}")
            return False

    def send_message(self, message):
        """Send immediately or save the alert for later."""

        if not self.enabled:
            print("Telegram unavailable: saving alert locally.")
            self._add_to_queue(message)
            return False

        self.flush_pending()

        if self._send_direct(message):
            print("Telegram notification sent successfully.")
            return True

        self._add_to_queue(message)
        return False

    def flush_pending(self):
        """Retry queued messages when internet is available."""

        if not self.enabled:
            print("Cannot flush queue: Telegram credentials unavailable.")
            return False

        queue = self._load_queue()

        if not queue:
            print("Telegram queue is empty.")
            return True

        print(f"Retrying {len(queue)} pending Telegram alert(s)...")

        remaining = []

        for index, item in enumerate(queue):
            message = item.get("message", "")

            if not message:
                continue

            if self._send_direct(message):
                print(f"Pending alert {index + 1} delivered.")
            else:
                remaining.extend(queue[index:])
                break

        self._save_queue(remaining)

        print(f"Remaining pending alerts: {len(remaining)}")
        return len(remaining) == 0

    def get_pending_count(self):
        return len(self._load_queue())

    def notify_warning(self, warning_state, current_do):
        message = (
            "PONDGUARD WARNING\n\n"
            f"Warning State: {warning_state}\n"
            f"Current DO: {current_do}\n\n"
            "Please check the pond monitoring dashboard."
        )

        return self.send_message(message)

    def notify_critical(self, current_do):
        message = (
            "PONDGUARD CRITICAL ALERT\n\n"
            f"Critical Low DO detected: {current_do}\n"
            "The Agent is evaluating the safety response."
        )

        return self.send_message(message)

    def notify_aerator(self, action, status):
        message = (
            "PONDGUARD AERATOR UPDATE\n\n"
            f"Agent Action: {action}\n"
            f"Virtual Aerator: {'ON' if status else 'OFF'}"
        )

        return self.send_message(message)

    def notify_recovery(self, current_do):
        message = (
            "PONDGUARD RECOVERY CONFIRMED\n\n"
            f"Current DO: {current_do}\n"
            "The Agent has confirmed recovery."
        )

        return self.send_message(message)
