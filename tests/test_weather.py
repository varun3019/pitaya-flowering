import numpy as np

from pitaya import weather
from pitaya.config import LightingParams


def test_rows_and_no_nan():
    w = weather.load_weather()
    assert len(w) == 721
    t = weather.night_temperature()
    assert t.size == 721 and not np.isnan(t).any()


def test_summary():
    s = weather.gate_summary(weather.night_temperature(), LightingParams().gate_c)
    assert abs(s["mean"] - 21.82) <= 0.01
    assert s["nights_below_gate"] == 2


def test_offset_shifts():
    assert np.allclose(weather.night_temperature(-2.0), weather.night_temperature() - 2.0)
