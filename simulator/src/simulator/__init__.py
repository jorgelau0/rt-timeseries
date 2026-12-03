"""Tank T-101 simulator: entry point."""

import logging
import os
import time

from simulator import process, publisher
from simulator.control import PIDController

log = logging.getLogger(__name__)

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
TOPIC_PREFIX = "demo/plant1/tanks/T101"
CYCLE_S = 1.0  # simulation step and publishing period, in seconds
SUPPLY_BAR = 2.0  # PT-100 supply pressure (constant for now)


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log.info("Simulator starting")

    params = process.PlantParams()
    state = process.PlantState()

    # FIC-101: discharge flow → pump speed. LIC-101: level → inlet valve.
    fic = PIDController(kp=0.5, ti_s=5.0, pv_span=1500.0, setpoint=700.0, output=70.0)
    lic = PIDController(kp=4.0, ti_s=600.0, pv_span=100.0, setpoint=60.0, output=61.0)

    # Measured outlet flow before the first cycle
    h = process.height_m(state.mass_kg, params)
    outlet_flow = process.pump_flow_kgh(state.pump_speed, h, params)

    client = publisher.connect(MQTT_HOST, MQTT_PORT)

    try:
        while True:
            # 1. Measure (real values for now, noise comes in S5)
            level = process.level_pct(state.mass_kg, params)

            # 2. Control
            speed_out = fic.update(outlet_flow, CYCLE_S)
            valve_out = lic.update(level, CYCLE_S)

            # 3-4. Actuate and integrate the physics
            result = process.step(
                state, params, valve_out / 100, speed_out / 100, SUPPLY_BAR, CYCLE_S
            )
            outlet_flow = result.outlet_flow_kgh

            # 5. Publish
            readings = {
                "LT101": (process.level_pct(state.mass_kg, params), "%"),
                "FT101": (result.outlet_flow_kgh, "kg/h"),
                "PT101": (result.discharge_pressure_bar, "bar"),
                "PT100": (SUPPLY_BAR, "bar"),
                "ZT100": (state.valve_pos * 100, "%"),
                "SC101": (state.pump_speed * 100, "%"),
                "FIC101.SP": (fic.setpoint, "kg/h"),
                "FIC101.OUT": (fic.output, "%"),
                "LIC101.SP": (lic.setpoint, "%"),
                "LIC101.OUT": (lic.output, "%"),
            }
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
