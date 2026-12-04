"""Instruments: turn real process values into measured values (noise, range, quality)."""

import random
from dataclasses import dataclass

GOOD = "good"
UNCERTAIN = "uncertain"
BAD = "bad"


@dataclass
class Reading:
    """What an instrument reports: a value and its quality."""

    value: float
    quality: str


@dataclass
class Instrument:
    """A transmitter with a calibrated range, measurement noise and quality rules."""

    tag: str
    unit: str
    range_min: float
    range_max: float
    noise_sigma: float = 0.0  # standard deviation of the noise, engineering units
    low_cutoff: float = 0.0  # |real value| below this reads exactly 0 (flowmeters)
    saturation_pct: float = 5.0  # output saturates this % of span outside the range

    @property
    def span(self) -> float:
        return self.range_max - self.range_min

    def measure(self, real: float, rng: random.Random) -> Reading:
        """Measure a real value: add noise, apply cut-off, saturation and quality."""
        if abs(real) < self.low_cutoff:
            return Reading(0.0, GOOD)

        value = real
        if self.noise_sigma > 0.0:
            value += rng.gauss(0.0, self.noise_sigma)

        margin = self.span * self.saturation_pct / 100.0
        low, high = self.range_min - margin, self.range_max + margin
        if value <= low or value >= high:
            return Reading(min(max(value, low), high), BAD)  # transmitter saturated
        if value < self.range_min or value > self.range_max:
            return Reading(value, UNCERTAIN)  # slightly out of the calibrated range
        return Reading(value, GOOD)


def default_instruments() -> dict[str, Instrument]:
    """Instruments of tank T-101 (ranges and noise from docs/planta.md)."""
    instruments = [
        Instrument("LT101", "%", 0.0, 100.0, noise_sigma=0.15),
        Instrument("FT101", "kg/h", 0.0, 1500.0, noise_sigma=0.7, low_cutoff=5.0),
        Instrument("PT101", "bar", 0.0, 4.0, noise_sigma=0.01),
        Instrument("PT100", "bar", 0.0, 4.0, noise_sigma=0.01),
        Instrument("ZT100", "%", 0.0, 100.0, noise_sigma=0.1),
        Instrument("SC101", "%", 0.0, 100.0),  # VFD speed feedback: digital, no noise
    ]
    return {instrument.tag: instrument for instrument in instruments}
