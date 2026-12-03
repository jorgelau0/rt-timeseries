"""Physics of tank T-101: tank, inlet valve FCV-100 and discharge pump P-101.

All equations and parameters come from docs/planta.md.
"""

import math
from dataclasses import dataclass

BAR_PER_M_WATER = 0.0981  # pressure of a 1 m water column, in bar


@dataclass
class PlantParams:
    """Fixed physical parameters of the plant."""

    tank_capacity_kg: float = 1000.0
    tank_area_m2: float = 0.785  # 1 m diameter
    rho: float = 1000.0  # water density, kg/m3
    valve_kv: float = 2.5  # m3/h
    valve_rangeability: float = 50.0  # equal-percentage characteristic
    valve_tau_s: float = 3.0  # actuator time constant
    pump_tau_s: float = 2.0  # VFD ramp time constant
    pump_h0_m: float = 30.0  # shut-off head at 100 % speed
    pump_kb: float = 3.0  # pump curve coefficient
    system_ks: float = 8.1  # system curve coefficient
    static_head_m: float = 10.0  # downstream static head


@dataclass
class PlantState:
    """Values that change from one cycle to the next."""

    mass_kg: float = 600.0  # 60 % level
    valve_pos: float = 0.61  # real FCV-100 position, 0..1 (about 700 kg/h at 2 bar)
    pump_speed: float = 0.70  # real P-101 speed, 0..1


@dataclass
class StepResult:
    """Flows and pressure computed in one step, ready to be published."""

    inlet_flow_kgh: float
    outlet_flow_kgh: float
    discharge_pressure_bar: float


def clamp(value: float, low: float, high: float) -> float:
    """Limit value to the range [low, high]."""
    return max(low, min(high, value))


def first_order(current: float, target: float, tau_s: float, dt: float) -> float:
    """First-order lag (PT1) with exact discretisation.

    alpha = 1 - exp(-dt / tau) is the exact solution of the PT1 over one step:
    it never overshoots, whatever the value of dt.
    """
    if tau_s <= 0.0:
        return target
    alpha = 1.0 - math.exp(-dt / tau_s)
    return current + (target - current) * alpha


def level_pct(mass_kg: float, params: PlantParams) -> float:
    """Tank level in % of capacity."""
    return mass_kg / params.tank_capacity_kg * 100.0


def height_m(mass_kg: float, params: PlantParams) -> float:
    """Height of the liquid column in metres."""
    return mass_kg / (params.rho * params.tank_area_m2)


def valve_characteristic(x: float, rangeability: float) -> float:
    """Modified equal-percentage characteristic: 0 when shut, 1 when fully open.

    f(x) = (R**x - 1) / (R - 1). Behaves like equal-percentage over most of the
    stroke but reaches exactly 0 at x = 0, so closing the valve has no jump.
    """
    x = clamp(x, 0.0, 1.0)
    return (rangeability**x - 1.0) / (rangeability - 1.0)


def inlet_flow_kgh(valve_pos: float, supply_bar: float, params: PlantParams) -> float:
    """Inlet flow through FCV-100 using the liquid valve equation."""
    if valve_pos <= 0.0 or supply_bar <= 0.0:
        return 0.0
    characteristic = valve_characteristic(valve_pos, params.valve_rangeability)
    flow_m3h = params.valve_kv * characteristic * math.sqrt(supply_bar)  # SG = 1
    return flow_m3h * params.rho  # m3/h → kg/h


def pump_flow_kgh(speed: float, h: float, params: PlantParams) -> float:
    """Operating point: intersection of the pump curve and the system curve."""
    available_head = params.pump_h0_m * speed**2 + h - params.static_head_m
    if available_head <= 0.0:
        return 0.0  # pump cannot overcome the static head
    flow_m3h = math.sqrt(available_head / (params.pump_kb + params.system_ks))
    return flow_m3h * params.rho


def discharge_pressure_bar(speed: float, flow_kgh: float, h: float, params: PlantParams) -> float:
    """Pump discharge pressure PT-101."""
    flow_m3h = flow_kgh / params.rho
    pump_head = params.pump_h0_m * speed**2 - params.pump_kb * flow_m3h**2
    return max(0.0, (h + pump_head) * BAR_PER_M_WATER)


def step(
    state: PlantState,
    params: PlantParams,
    valve_cmd: float,
    speed_cmd: float,
    supply_bar: float,
    dt: float,
) -> StepResult:
    """Advance the plant dt seconds. Updates state in place and returns the flows."""
    # 1. Actuators follow their command with a first-order lag
    valve_cmd = clamp(valve_cmd, 0.0, 1.0)
    speed_cmd = clamp(speed_cmd, 0.0, 1.0)
    state.valve_pos = first_order(state.valve_pos, valve_cmd, params.valve_tau_s, dt)
    state.pump_speed = first_order(state.pump_speed, speed_cmd, params.pump_tau_s, dt)

    # 2. Flows with the new actuator positions and the current liquid height
    h = height_m(state.mass_kg, params)
    inlet = inlet_flow_kgh(state.valve_pos, supply_bar, params)
    outlet = pump_flow_kgh(state.pump_speed, h, params) if state.mass_kg > 0.0 else 0.0

    # 3. Mass balance (flows in kg/h, dt in s → divide by 3600)
    state.mass_kg += (inlet - outlet) * dt / 3600.0

    # 4. Physical limits: the tank cannot be below empty or above full (overflow)
    state.mass_kg = clamp(state.mass_kg, 0.0, params.tank_capacity_kg)

    # 5. Discharge pressure for publishing
    pressure = discharge_pressure_bar(state.pump_speed, outlet, h, params)
    return StepResult(inlet, outlet, pressure)
