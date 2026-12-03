"""Tests for the PI controllers and the closed-loop behaviour of T-101."""

import pytest

from simulator import process
from simulator.control import PIDController


def make_fic() -> PIDController:
    return PIDController(kp=0.5, ti_s=5.0, pv_span=1500.0, setpoint=700.0, output=70.0)


def make_lic() -> PIDController:
    return PIDController(kp=4.0, ti_s=600.0, pv_span=100.0, setpoint=60.0, output=61.0)


def test_no_error_keeps_initial_output():
    # PV equal to SP: the output stays where it started (bumpless start)
    fic = make_fic()
    assert fic.update(pv=700.0, dt=1.0) == pytest.approx(70.0)


def test_proportional_kick_on_error():
    # 150 kg/h below SP = 10 % of span → Kp 0.5 gives +5 % immediately
    fic = make_fic()
    assert fic.update(pv=550.0, dt=1.0) == pytest.approx(70.0 + 5.0 + 0.5 * 10.0 / 5.0)


def test_output_is_limited_to_0_100():
    fic = make_fic()
    for _ in range(100):
        out = fic.update(pv=0.0, dt=1.0)  # huge positive error
    assert out == pytest.approx(100.0)


def test_anti_windup_recovers_quickly():
    # After a long saturation, the output must leave 100 % as soon as the error changes sign
    fic = make_fic()
    for _ in range(600):
        fic.update(pv=0.0, dt=1.0)
    out = fic.update(pv=900.0, dt=1.0)  # PV now above SP
    assert out < 100.0


def test_manual_mode_holds_output_and_is_bumpless():
    lic = make_lic()
    lic.mode = "MAN"
    lic.output = 30.0
    assert lic.update(pv=50.0, dt=1.0) == pytest.approx(30.0)
    lic.mode = "AUTO"
    # First AUTO cycle with the same PV: no jump from the manual value
    assert lic.update(pv=50.0, dt=1.0) == pytest.approx(30.0, abs=0.1)


def run_closed_loop(seconds: int, flow_sp: float = 700.0, supply_bar: float = 2.0):
    params = process.PlantParams()
    state = process.PlantState()
    fic, lic = make_fic(), make_lic()
    fic.setpoint = flow_sp
    h = process.height_m(state.mass_kg, params)
    outlet = process.pump_flow_kgh(state.pump_speed, h, params)
    for _ in range(seconds):
        speed = fic.update(outlet, dt=1.0)
        valve = lic.update(process.level_pct(state.mass_kg, params), dt=1.0)
        result = process.step(state, params, valve / 100, speed / 100, supply_bar, dt=1.0)
        outlet = result.outlet_flow_kgh
    return state, params, outlet


def test_flow_loop_reaches_new_setpoint():
    # SP 700 → 800 kg/h: after 2 minutes the flow is on target
    _, _, outlet = run_closed_loop(120, flow_sp=800.0)
    assert outlet == pytest.approx(800.0, abs=2.0)


def test_level_loop_rejects_supply_pressure_drop():
    # Supply drops 2.0 → 1.7 bar: after 1 hour the level is back at 60 %
    state, params, _ = run_closed_loop(3600, supply_bar=1.7)
    assert process.level_pct(state.mass_kg, params) == pytest.approx(60.0, abs=0.2)
