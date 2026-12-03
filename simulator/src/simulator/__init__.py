"""Tank T-101 simulator: entry point."""

import logging
import os
import time

from simulator import process, publisher

log = logging.getLogger(__name__)

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
TOPIC_PREFIX = "demo/plant1/tanks/T101"
CYCLE_S = 1.0  # simulation step and publishing period, in seconds

# Open-loop operating point (S3): fixed commands, no PID yet
VALVE_CMD = 0.61  # FCV-100 opening, 0..1
SPEED_CMD = 0.70  # P-101 speed, 0..1
SUPPLY_BAR = 2.0  # PT-100 supply pressure


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log.info("Simulator starting")

    params = process.PlantParams()
    state = process.PlantState()
    client = publisher.connect(MQTT_HOST, MQTT_PORT)

    try:
        while True:
            # Advance the physics one cycle
            result = process.step(state, params, VALVE_CMD, SPEED_CMD, SUPPLY_BAR, CYCLE_S)

            # Real values of the instruments (no noise yet)
            readings = {
                "LT101": (process.level_pct(state.mass_kg, params), "%"),
                "FT101": (result.outlet_flow_kgh, "kg/h"),
                "PT101": (result.discharge_pressure_bar, "bar"),
                "PT100": (SUPPLY_BAR, "bar"),
                "ZT100": (state.valve_pos * 100, "%"),
                "SC101": (state.pump_speed * 100, "%"),
            }

            # Publish all tags with the same timestamp
            ts_ms = int(time.time() * 1000)
            for tag, (value, unit) in readings.items():
                payload = publisher.build_payload(ts_ms, round(value, 3), unit)
                publisher.publish(client, f"{TOPIC_PREFIX}/{tag}", payload)

            log.debug("Inlet flow (not measured): %.1f kg/h", result.inlet_flow_kgh)
            time.sleep(CYCLE_S)
    except KeyboardInterrupt:
        log.info("Stopping")
    finally:
        client.loop_stop()
        client.disconnect()
