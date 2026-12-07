"""Shared MQTT settings for the PondGuard CSV-replay pipeline."""
import os

MQTT_HOST = os.getenv("PONDGUARD_MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("PONDGUARD_MQTT_PORT", "1883"))
MQTT_KEEPALIVE = int(os.getenv("PONDGUARD_MQTT_KEEPALIVE", "60"))
SENSOR_TOPIC = os.getenv(
    "PONDGUARD_MQTT_SENSOR_TOPIC",
    "pondguard/sensors/reading",
)
ACTION_TOPIC = os.getenv(
    "PONDGUARD_MQTT_ACTION_TOPIC",
    "pondguard/agent/action",
)
STATUS_TOPIC = os.getenv(
    "PONDGUARD_MQTT_STATUS_TOPIC",
    "pondguard/system/status",
)
MQTT_USERNAME = os.getenv("PONDGUARD_MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("PONDGUARD_MQTT_PASSWORD")
