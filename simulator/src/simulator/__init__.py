"""Tank T-101 simulator: entry point."""

import logging
import os
import random
import time

from simulator import process, publisher
from simulator.control import PIDController
from simulator.instruments import BAD, default_instruments

log = logging.getLogger(__name__)

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
SIM_SEED = int(os.environ.get("SIM_SEED", "42"))  # same seed → same noise sequence
TOPIC_PREFIX = "demo/plant1/tanks/T101"
CYCLE_S = 1.0  # simulation step and publishing period, in seconds
SUPPLY_BAR = 2.0  # PT-100 supply pressure (constant for now)


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log.info("Simulator starting (seed %s)", SIM_SEED)

    rng = random.Random(SIM_SEED)
    params = process.PlantParams()
    state = process.PlantState()
    instruments = default_instruments()

    # FIC-101: discharge flow → pump speed. LIC-101: level → inlet valve.
    fic = PIDController(kp=0.5, ti_s=5.0, pv_span=1500.0, setpoint=700.0, output=70.0)
    lic = PIDController(kp=4.0, ti_s=600.0, pv_span=100.0, setpoint=60.0, output=61.0)

    # A step with dt = 0 changes nothing but gives the initial flows and pressure
    last = process.step(state, params, lic.output / 100, fic.output / 100, SUPPLY_BAR, 0.0)

    client = publisher.connect(MQTT_HOST, MQTT_PORT)

    try:
        while True:
            # 1. Measure: real values → instruments → measured values with quality
            real = {
                "LT101": process.level_pct(state.mass_kg, params),
                "FT101": last.outlet_flow_kgh,
                "PT101": last.discharge_pressure_bar,
                "PT100": SUPPLY_BAR,
                "ZT100": state.valve_pos * 100,
                "SC101": state.pump_speed * 100,
            }
            measured = {tag: instruments[tag].measure(value, rng) for tag, value in real.items()}

            # 2. Control with MEASURED values; a bad PV freezes the output (hold)
            if measured["FT101"].quality != BAD:
                fic.update(measured["FT101"].value, CYCLE_S)
            if measured["LT101"].quality != BAD:
                lic.update(measured["LT101"].value, CYCLE_S)

            # 3-4. Actuate and integrate the physics
            last = process.step(
                state, params, lic.output / 100, fic.output / 100, SUPPLY_BAR, CYCLE_S
            )

            # 5. Publish measurements (with quality) and controller values
            ts_ms = int(time.time() * 1000)
            for tag, reading in measured.items():
                payload = publisher.build_payload(
                    ts_ms, round(reading.value, 3), instruments[tag].unit, reading.quality
                )
                publisher.publish(client, f"{TOPIC_PREFIX}/{tag}", payload)

            controller_values = {
                "FIC101.SP": (fic.setpoint, "kg/h"),
                "FIC101.OUT": (fic.output, "%"),
                "LIC101.SP": (lic.setpoint, "%"),
                "LIC101.OUT": (lic.output, "%"),
            }
            for tag, (value, unit) in controller_values.items():
                payload = publisher.build_payload(ts_ms, round(value, 3), unit)
                publisher.publish(client, f"{TOPIC_PREFIX}/{tag}", payload)

            log.debug("Inlet flow (not measured): %.1f kg/h", last.inlet_flow_kgh)
            time.sleep(CYCLE_S)
    except KeyboardInterrupt:
        log.info("Stopping")
    finally:
        client.loop_stop()
        client.disconnect()
