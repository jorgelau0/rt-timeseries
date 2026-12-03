"""Tank T-101 simulator: entry point."""

import logging
import os
import time

from simulator import publisher

log = logging.getLogger(__name__)

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
TOPIC_PREFIX = "demo/plant1/tanks/T101"


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log.info("Simulator starting")

    client = publisher.connect(MQTT_HOST, MQTT_PORT)

    try:
        while True:
            # Current time in milliseconds since 1970 (Unix epoch, UTC)
            ts_ms = int(time.time() * 1000)
            payload = publisher.build_payload(ts_ms, 60.0, "%")
            publisher.publish(client, f"{TOPIC_PREFIX}/LT101", payload)
            payload = publisher.build_payload(ts_ms, 700.0, "kg/h")
            publisher.publish(client, f"{TOPIC_PREFIX}/FT101", payload)
            time.sleep(1)
    except KeyboardInterrupt:
        # Ctrl+C raises KeyboardInterrupt: we catch it to stop cleanly
        log.info("Stopping")
    finally:
        # 'finally' always runs, whether the loop ended normally or with an error
        client.loop_stop()
        client.disconnect()
