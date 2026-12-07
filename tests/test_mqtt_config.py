import unittest

import mqtt_config


class MQTTConfigTests(unittest.TestCase):
    def test_default_topics_follow_pondguard_namespace(self):
        self.assertEqual(mqtt_config.SENSOR_TOPIC, "pondguard/sensors/reading")
        self.assertEqual(mqtt_config.ACTION_TOPIC, "pondguard/agent/action")
        self.assertEqual(mqtt_config.STATUS_TOPIC, "pondguard/system/status")

    def test_default_port_is_standard_mqtt_port(self):
        self.assertEqual(mqtt_config.MQTT_PORT, 1883)


if __name__ == "__main__":
    unittest.main()
