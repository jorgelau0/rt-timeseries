"""Tests for the tank T-101 physics (values from docs/planta.md)."""

import math

import pytest

from simulator.process import (
    PlantParams,
    PlantState,
    discharge_pressure_bar,
    first_order,
    height_m,
    inlet_flow_kgh,
    level_pct,
    pump_flow_kgh,
    step,
    valve_characteristic,
)

PARAMS = PlantParams()
H_AT_60_PCT = height_m(600.0, PARAMS)  # liquid height with 600 kg in the tank


def test_level_pct():
    assert level_pct(600.0, PARAMS) == pytest.approx(60.0)


def test_pump_gives_no_flow_below_threshold():
    # At 50 % speed the pump cannot overcome the 10 m static head
    assert pump_flow_kgh(0.50, H_AT_60_PCT, PARAMS) == 0.0


def test_pump_operating_point():
    # 70 % speed with the tank at 60 % gives about 700 kg/h
    assert pump_flow_kgh(0.70, H_AT_60_PCT, PARAMS) == pytest.approx(700, abs=20)


def test_valve_characteristic_limits():
    # Shut gives exactly 0, fully open gives exactly 1
    assert valve_characteristic(0.0, 50.0) == pytest.approx(0.0)
    assert valve_characteristic(1.0, 50.0) == pytest.approx(1.0)


def test_valve_operating_point():
    # 61 % opening with 2 bar supply gives about 700 kg/h
    assert inlet_flow_kgh(0.61, 2.0, PARAMS) == pytest.approx(700, abs=20)


def test_closed_valve_gives_no_flow():
    assert inlet_flow_kgh(0.0, 2.0, PARAMS) == 0.0


def test_valve_closes_without_jump():
    # Almost shut (1 %) lets through only a few kg/h: no step when closing
    assert inlet_flow_kgh(0.01, 2.0, PARAMS) < 10.0


def test_discharge_pressure_at_operating_point():
    flow = pump_flow_kgh(0.70, H_AT_60_PCT, PARAMS)
    pressure = discharge_pressure_bar(0.70, flow, H_AT_60_PCT, PARAMS)
    assert pressure == pytest.approx(1.37, abs=0.05)


def test_tank_drains_with_inlet_closed():
    # Inlet already closed, pump at 70 %: about 700 kg/h out → about 1.17 % per minute
    state = PlantState(mass_kg=600.0, valve_pos=0.0, pump_speed=0.70)
    for _ in range(60):  # 60 steps of 1 s = 1 minute
        step(state, PARAMS, valve_cmd=0.0, speed_cmd=0.70, supply_bar=2.0, dt=1.0)
    drop = 60.0 - level_pct(state.mass_kg, PARAMS)
    assert drop == pytest.approx(1.17, abs=0.05)


def test_tank_cannot_overflow_above_capacity():
    # Full tank, valve wide open, pump stopped: mass stays at capacity
    state = PlantState(mass_kg=1000.0, valve_pos=1.0, pump_speed=0.0)
    for _ in range(60):
        step(state, PARAMS, valve_cmd=1.0, speed_cmd=0.0, supply_bar=2.0, dt=1.0)
    assert state.mass_kg == pytest.approx(1000.0)


def test_first_order_reaches_63_pct_after_one_tau():
    # Defining property of a PT1: after one time constant it covers 63.2 % of the step
    value = 0.0
    for _ in range(3):  # tau = 3 s, three steps of 1 s
        value = first_order(value, 1.0, tau_s=3.0, dt=1.0)
    assert value == pytest.approx(1.0 - math.exp(-1.0))


def test_first_order_does_not_overshoot_with_large_dt():
    # dt (10 s) much larger than tau (3 s): close to the target but never past it
    value = first_order(0.0, 1.0, tau_s=3.0, dt=10.0)
    assert value <= 1.0
    assert value == pytest.approx(0.964, abs=0.01)
