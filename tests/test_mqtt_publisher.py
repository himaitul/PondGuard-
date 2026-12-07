import json
import unittest

import pandas as pd

from mqtt_publisher import build_payload


class MQTTPublisherPayloadTests(unittest.TestCase):
    def test_payload_converts_missing_values_to_json_null(self):
        payload = build_payload({
            "DO": 4.8,
            "Ammonia": float("inf"),
            "Nitrate": pd.NA,
            "pH": float("nan"),
            "timestamp": "2021-07-20 19:37:42",
        })

        self.assertEqual(payload["Ammonia"], "Infinity")
        self.assertIsNone(payload["Nitrate"])
        self.assertEqual(payload["pH"], "NaN")
        self.assertEqual(payload["DO"], 4.8)
        self.assertEqual(payload["timestamp"], "2021-07-20 19:37:42")

        encoded = json.dumps(payload, allow_nan=False)
        self.assertIn('"Ammonia": "Infinity"', encoded)
        self.assertIn('"Nitrate": null', encoded)
        self.assertIn('"pH": "NaN"', encoded)

    def test_payload_converts_numpy_scalars(self):
        payload = build_payload({
            "entry_id": pd.Series([123], dtype="int64").iloc[0],
            "DO": pd.Series([5.1], dtype="float64").iloc[0],
        })

        self.assertEqual(payload["entry_id"], 123)
        self.assertEqual(payload["DO"], 5.1)


if __name__ == "__main__":
    unittest.main()
