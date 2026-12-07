"""Replay the historical PondGuard dataset as MQTT sensor messages.

Run from the repository root:
    python src/mqtt_publisher.py --interval 0.5 --limit 500
"""
import argparse
import json
import math
import time
from pathlib import Path

import pandas as pd
import paho.mqtt.client as mqtt

from mqtt_config import (
    MQTT_HOST,
    MQTT_PORT,
    MQTT_KEEPALIVE,
    SENSOR_TOPIC,
    STATUS_TOPIC,
    MQTT_USERNAME,
    MQTT_PASSWORD,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET = PROJECT_ROOT / "outputs" / "pondguard_multisensor_segment31.csv"


def clean_value(value):
    """Convert pandas/numpy values into strict JSON-compatible values.

    Non-finite numeric values are encoded as strings so the downstream
    validator can still distinguish NaN and infinity without invalid JSON.
    """
    if value is None:
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float) and not math.isfinite(value):
        if math.isnan(value):
            return "NaN"
        return "Infinity" if value > 0 else "-Infinity"

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    return value


def build_payload(row):
    """Build a strict JSON-safe sensor message from a dataset row."""
    return {key: clean_value(value) for key, value in row.items()}


def build_client():
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="pondguard-csv-publisher",
        protocol=mqtt.MQTTv311,
    )
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    return client


def replay(dataset_path, interval=0.5, limit=None):
    path = Path(dataset_path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")
    if interval < 0:
        raise ValueError("Replay interval cannot be negative.")

    frame = pd.read_csv(path)
    required = {
        "timestamp", "DO", "Temperature", "Turbidity", "pH",
        "Ammonia", "Nitrate", "previous_DO", "previous_gap",
    }
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")

    if limit is not None:
        if limit <= 0:
            raise ValueError("--limit must be greater than zero.")
        frame = frame.head(limit)

    client = build_client()
    client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
    client.loop_start()

    try:
        client.publish(
            STATUS_TOPIC,
            json.dumps({"status": "CSV_REPLAY_STARTED", "rows": len(frame)}),
            qos=1,
            retain=True,
        ).wait_for_publish()

        sent = 0
        for _, row in frame.iterrows():
            payload = build_payload(row.to_dict())
            info = client.publish(
                SENSOR_TOPIC,
                json.dumps(payload, allow_nan=False),
                qos=1,
            )
            info.wait_for_publish()
            if info.rc != mqtt.MQTT_ERR_SUCCESS:
                raise RuntimeError(f"MQTT publish failed with code {info.rc}")
            sent += 1
            if sent % 100 == 0 or sent == len(frame):
                print(f"Published {sent:,}/{len(frame):,} sensor readings")
            if interval:
                time.sleep(interval)

        client.publish(
            STATUS_TOPIC,
            json.dumps({"status": "CSV_REPLAY_COMPLETED", "published": sent}),
            qos=1,
            retain=True,
        ).wait_for_publish()
        print(f"CSV replay completed: {sent:,} messages -> {SENSOR_TOPIC}")
    finally:
        client.loop_stop()
        client.disconnect()


def main():
    parser = argparse.ArgumentParser(description="PondGuard MQTT CSV replay publisher")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--interval", type=float, default=0.5)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    replay(args.dataset, args.interval, args.limit)


if __name__ == "__main__":
    main()
