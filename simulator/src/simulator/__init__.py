#Tank T-101 simulator: entry point
import logging
import os

log = logging.getLogger(__name__)

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log.info("Simulator starting")
    log.debug("MQTT broker: %s:%s", MQTT_HOST, MQTT_PORT)
    # ... here comes the publisher loop