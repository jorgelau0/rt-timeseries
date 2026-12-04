"""Tests for the instrument layer (noise, cut-off, range and quality)."""

import random
import statistics

import pytest

from simulator.instruments import BAD, GOOD, UNCERTAIN, Instrument, default_instruments


def make_lt(noise: float = 0.0) -> Instrument:
    return Instrument("LT101", "%", 0.0, 100.0, noise_sigma=noise)


def test_no_noise_reads_real_value():
    reading = make_lt().measure(60.0, random.Random(0))
    assert reading.value == pytest.approx(60.0)
    assert reading.quality == GOOD


def test_noise_has_the_configured_sigma():
    lt = make_lt(noise=0.15)
    rng = random.Random(1)
    values = [lt.measure(60.0, rng).value for _ in range(20_000)]
    assert statistics.mean(values) == pytest.approx(60.0, abs=0.01)
    assert statistics.stdev(values) == pytest.approx(0.15, rel=0.05)


def test_slightly_out_of_range_is_uncertain():
    reading = make_lt().measure(102.0, random.Random(0))
    assert reading.quality == UNCERTAIN
    assert reading.value == pytest.approx(102.0)


def test_far_out_of_range_saturates_and_is_bad():
    reading = make_lt().measure(150.0, random.Random(0))
    assert reading.quality == BAD
    assert reading.value == pytest.approx(105.0)  # saturates 5 % of span above the range


def test_flowmeter_low_cutoff_reads_zero():
    ft = default_instruments()["FT101"]
    reading = ft.measure(3.0, random.Random(0))
    assert reading.value == 0.0
    assert reading.quality == GOOD


def test_same_seed_gives_same_measurements():
    lt = make_lt(noise=0.15)
    first = [lt.measure(60.0, random.Random(42)).value for _ in range(3)]
    second = [lt.measure(60.0, random.Random(42)).value for _ in range(3)]
    assert first == second
