"""Receive MQTT sensor messages and pass them into the PondGuard Agent.

Run from the repository root:
    python src/mqtt_subscriber.py
"""
import json
import signal
import time
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt

from multi_sensor_agent import MultiSensorAgent
from mqtt_config import (
    MQTT_HOST,
    MQTT_PORT,
    MQTT_KEEPALIVE,
    SENSOR_TOPIC,
    ACTION_TOPIC,
    STATUS_TOPIC,
    MQTT_USERNAME,
    MQTT_PASSWORD,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "outputs"
EVENT_LOG = OUTPUT_DIR / "mqtt_agent_events.jsonl"


class PondGuardMQTTSubscriber:
    def __init__(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self.agent = MultiSensorAgent()
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="pondguard-agent-subscriber",
            protocol=mqtt.MQTTv311,
        )
        if MQTT_USERNAME:
            self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        self.received = 0
        self.running = True

    def write_event(self, event):
        event["received_at_utc"] = datetime.now(timezone.utc).isoformat()
        with EVENT_LOG.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"MQTT connection failed: {reason_code}")
            return
        print(f"Connected to MQTT broker {MQTT_HOST}:{MQTT_PORT}")
        client.subscribe(SENSOR_TOPIC, qos=1)
        client.subscribe(STATUS_TOPIC, qos=1)
        print(f"Subscribed to {SENSOR_TOPIC} and {STATUS_TOPIC}")

    def on_message(self, client, userdata, message):
        try:
            payload = json.loads(message.payload.decode("utf-8"))
            if message.topic == STATUS_TOPIC:
                print("Replay status:", payload)
                self.write_event({"event_type": "REPLAY_STATUS", "payload": payload})
                return

            processing_started = time.perf_counter()
            result = self.agent.process_reading(payload)
            processing_latency_ms = (
                time.perf_counter() - processing_started
            ) * 1000.0
            self.received += 1

            action_event = {
                "event_type": "AGENT_DECISION",
                "source_topic": message.topic,
                "source_timestamp": result.get("timestamp"),
                "do_value": result.get("do_value"),
                "processing_status": result.get("processing_status"),
                "processing_latency_ms": round(processing_latency_ms, 3),
                "warning_state": result.get("warning_state"),
                "warning_triggered": result.get("warning_triggered"),
                "agent_action": result.get("agent_action"),
                "aerator_on": result.get("aerator_on"),
                "decision_reason": result.get("decision_reason"),
                "sensor_validation": result.get("sensor_validation"),
                "valid_sensor_count": result.get("valid_sensor_count"),
                "invalid_sensor_count": result.get("invalid_sensor_count"),
                "ammonia_used_for_decision": False,
            }
            self.write_event(action_event)

            client.publish(
                ACTION_TOPIC,
                json.dumps(action_event, ensure_ascii=False, default=str),
                qos=1,
            )
            if self.received % 100 == 0:
                print(
                    f"Processed {self.received:,} messages | "
                    f"action={result.get('agent_action')} | "
                    f"aerator={'ON' if result.get('aerator_on') else 'OFF'}"
                )
        except Exception as error:
            self.write_event({
                "event_type": "MESSAGE_ERROR",
                "error": str(error),
                "raw_payload": message.payload.decode("utf-8", errors="replace"),
            })
            print("Could not process MQTT message:", error)

    def on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        if self.running:
            print("Disconnected from MQTT broker:", reason_code)

    def run(self):
        self.client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
        print("PondGuard MQTT subscriber is running. Press Ctrl+C to stop.")
        self.client.loop_forever()

    def stop(self):
        self.running = False
        self.client.disconnect()


def main():
    subscriber = PondGuardMQTTSubscriber()

    def handle_stop(signum, frame):
        subscriber.stop()

    signal.signal(signal.SIGINT, handle_stop)
    signal.signal(signal.SIGTERM, handle_stop)
    subscriber.run()


if __name__ == "__main__":
    main()
