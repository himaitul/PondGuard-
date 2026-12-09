import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from mqtt_subscriber import PondGuardMQTTSubscriber


class MQTTSubscriberDOFieldTests(unittest.TestCase):
    def setUp(self):
        self.subscriber = PondGuardMQTTSubscriber.__new__(
            PondGuardMQTTSubscriber
        )
        self.subscriber.agent = Mock()
        self.subscriber.received = 0
        self.subscriber.write_event = Mock()

        self.client = Mock()
        self.message = SimpleNamespace(
            topic="pondguard/sensors/reading",
            payload=b'{"DO": 5.08, "timestamp": "2021-07-20 19:40:38"}',
        )

    def test_do_value_is_included_in_agent_decision_event(self):
        self.subscriber.agent.process_reading.return_value = {
            "timestamp": "2021-07-20 19:40:38",
            "do_value": 5.08,
            "processing_status": "PROCESSED",
            "warning_state": "NORMAL",
            "warning_triggered": False,
            "agent_action": "NO_ACTION",
            "aerator_on": False,
            "decision_reason": "No warning threshold reached",
            "sensor_validation": "PASSED",
            "valid_sensor_count": 6,
            "invalid_sensor_count": 0,
        }

        self.subscriber.on_message(self.client, None, self.message)

        event = self.subscriber.write_event.call_args.args[0]

        self.assertEqual(event["do_value"], 5.08)
        self.assertEqual(event["agent_action"], "NO_ACTION")
        self.assertEqual(event["warning_state"], "NORMAL")
        self.assertEqual(event["processing_status"], "PROCESSED")

        published = json.loads(self.client.publish.call_args.args[1])
        self.assertEqual(published["do_value"], 5.08)

    def test_missing_do_value_is_preserved_as_none(self):
        self.subscriber.agent.process_reading.return_value = {
            "timestamp": "2021-07-20 19:40:38",
            "processing_status": "PROCESSED",
            "warning_state": "NORMAL",
            "agent_action": "NO_ACTION",
            "aerator_on": False,
        }

        self.subscriber.on_message(self.client, None, self.message)

        event = self.subscriber.write_event.call_args.args[0]
        self.assertIsNone(event["do_value"])


if __name__ == "__main__":
    unittest.main()
