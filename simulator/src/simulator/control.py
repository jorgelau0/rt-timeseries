"""PI(D) controllers for the T-101 loops (FIC-101, LIC-101)."""

from dataclasses import dataclass, field


@dataclass
class PIDController:
    """Positional PI controller with anti-windup and AUTO/MAN modes.

    Error is computed as SP - PV, normalised to % of the PV span, so the gain
    is dimensionless (% output per % error), like in a DCS block.
    """

    kp: float  # proportional gain, % output per % error
    ti_s: float  # integral time in seconds (0 disables the integral action)
    pv_span: float  # PV range used to normalise the error (e.g. 1500 kg/h, 100 %)
    setpoint: float = 0.0
    output: float = 0.0  # % (0..100); in MAN it is the manual value
    out_min: float = 0.0
    out_max: float = 100.0
    mode: str = "AUTO"  # "AUTO" or "MAN"
    _integral: float = field(default=0.0, init=False, repr=False)

    def __post_init__(self) -> None:
        # Start bumpless: the integral holds the initial output
        self._integral = self.output

    def error_pct(self, pv: float) -> float:
        """Control error SP - PV as % of the PV span."""
        return (self.setpoint - pv) / self.pv_span * 100.0

    def update(self, pv: float, dt: float) -> float:
        """Run one controller cycle and return the output in %."""
        error = self.error_pct(pv)
        proportional = self.kp * error

        if self.mode == "MAN":
            # Track the manual output so switching back to AUTO is bumpless
            self._integral = self.output - proportional
            return self.output

        integral = self._integral
        if self.ti_s > 0.0:
            integral += self.kp * error * dt / self.ti_s

        # Anti-windup: if P + I would leave the output range, limit the integral
        # so the output sits exactly on the limit and does not keep winding up
        if proportional + integral > self.out_max:
            integral = self.out_max - proportional
        elif proportional + integral < self.out_min:
            integral = self.out_min - proportional
        self._integral = integral

        self.output = proportional + integral
        return self.output
