"""MQTT publishing for the simulator."""

import json
import logging

import paho.mqtt.client as mqtt

log = logging.getLogger(__name__)


def connect(host: str, port: int) -> mqtt.Client:
    """Create an MQTT client, connect to the broker and start its network loop."""
    # paho-mqtt 2.x requires choosing the callback API version explicitly
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    # Open the TCP connection to the broker (raises an error if it is not running)
    client.connect(host, port)
    # Start a background thread that handles the network traffic
    client.loop_start()
    log.info("Connected to MQTT broker at %s:%s", host, port)
    return client


def build_payload(ts_ms: int, value: float, unit: str, quality: str = "good") -> str:
    """Build the JSON message for one tag reading."""
    message = {"ts": ts_ms, "value": value, "unit": unit, "quality": quality}
    # json.dumps turns the Python dict into a JSON text string
    return json.dumps(message)


def publish(client: mqtt.Client, topic: str, payload: str) -> None:
    """Publish one message and log it at DEBUG level."""
    client.publish(topic, payload)
    log.debug("Published to %s: %s", topic, payload)
