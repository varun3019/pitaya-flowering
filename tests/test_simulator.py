from dataclasses import replace

import numpy as np
import pytest

from pitaya import simulator as S
from pitaya.config import LightingParams
from pitaya.controller import POLICIES

P = LightingParams(n_plots=80)


def test_reproducible():
    a = S.simulate("adaptive_forecast", P, sigma=1.0, seed=3)
    b = S.simulate("adaptive_forecast", P, sigma=1.0, seed=3)
    assert a == b


def test_common_random_numbers():
    a = S.simulate("rule_based", P, seed=4, return_trace=True)["plants"]
    b = S.simulate("oracle", P, seed=4, return_trace=True)["plants"]
    for f in ("required_induction", "A", "rest_duration", "eps", "start_fraction"):
        assert np.array_equal(getattr(a, f), getattr(b, f))
    # weather depends on seed only
    for pol in POLICIES:
        assert np.array_equal(S.draw_weather(P, 4)[0], S.draw_weather(P, 4)[0])


def test_oracle_zero_waste():
    for seed in range(3):
        assert S.simulate("oracle", P, seed=seed)["wasted_total"] == 0


@pytest.fixture(scope="module")
def table():
    return S.run_policies(P, sigma=0.5, n_seeds=5)


def test_oracle_lowest(table):
    t = table.set_index("policy")["lamp_nights_per_cycle"]
    assert t.idxmin() == "oracle"
    assert (t.drop("oracle") > t["oracle"]).all()


def test_day_night_gate_reduces_to_night_when_days_are_warm():
    tmin = np.linspace(15, 25, 50)
    warm = np.full(50, 40.0)
    pn = replace(P, gate_mode="night", forecast_temp_sd=0.0)
    pd_ = replace(P, gate_mode="day_night", day_gate_c=29.0, forecast_temp_sd=0.0)
    a = S.draw_weather(pn, 2, tmin)
    b = S.draw_weather(pd_, 2, tmin, warm)
    assert np.array_equal(a[0] >= P.gate_c, b[0] >= P.gate_c)
    assert np.array_equal(a[1] >= P.gate_c, b[1] >= P.gate_c)


def test_day_night_gate_needs_both_halves():
    tmin = np.array([20.0, 20.0, 17.0, 17.0] * 10)
    tmax = np.array([30.0, 28.0, 30.0, 28.0] * 10)
    p = replace(P, gate_mode="day_night", gate_c=19.0, day_gate_c=29.0, n_nights=40, forecast_temp_sd=0.0)
    true, fc = S.draw_weather(p, 0, tmin, tmax)
    rng = np.random.default_rng(0)
    start = int(rng.integers(0, 40))
    idx = (start + np.arange(40)) % 40
    expect = (tmin[idx] >= 19) & (tmax[idx] >= 29)
    assert np.array_equal(true >= 19.0, expect)
    assert np.array_equal(fc >= 19.0, expect)


def test_day_night_gate_slows_induction_on_observed_weather():
    night = S.simulate("rule_based", P, seed=1)
    both = S.simulate("rule_based", replace(P, gate_mode="day_night", gate_c=19.0), seed=1)
    assert both["cycles_per_plot"] < night["cycles_per_plot"]
    assert both["fraction_nights_below_gate"] > night["fraction_nights_below_gate"]


def test_gate_band_bounds_and_inactive_lower_bound():
    from pitaya.config import GATE_BAND_C
    assert GATE_BAND_C[0] == 15.0 and GATE_BAND_C[-1] == 19.0
    # no observed night is below 15 C, so the gated controller equals rule_based there
    p = replace(P, gate_c=15.0)
    assert S.simulate("adaptive_no_forecast", p, seed=0) == S.simulate("rule_based", p, seed=0)


def test_per_quantity_draws_do_not_depend_on_max_cycles():
    a = S.draw_plants(replace(P, plant_draws="per_quantity", max_cycles=10), 3)
    b = S.draw_plants(replace(P, plant_draws="per_quantity", max_cycles=40), 3)
    for f in ("required_induction", "A", "rest_duration", "eps"):
        assert np.array_equal(getattr(a, f), getattr(b, f)[:, :11])
    assert np.array_equal(a.start_fraction, b.start_fraction)


def test_burn_in_only_removes_counted_nights():
    base = replace(P, n_nights=400)
    full = S.simulate("fixed_continuous", base, seed=2)
    warm = S.simulate("fixed_continuous", replace(base, burn_in=100), seed=2)
    assert warm["lamp_nights_total"] == 300 * P.n_plots
    assert full["lamp_nights_total"] == 400 * P.n_plots


def test_steady_preset_never_runs_out_of_cycle_parameters():
    from pitaya.config import STEADY
    p = replace(P, **STEADY)
    r = S.simulate("oracle", p, seed=0)
    # counted cycles + warm-up cycles stay below the per-plot parameter table
    assert r["cycles_per_plot"] + p.burn_in / 45 < p.max_cycles


def test_plant_draws():
    pl = S.draw_plants(P, 0)
    assert pl.required_induction.min() >= 5
    assert set(np.unique(pl.A)) <= {19.0, 20.0, 21.0}
    assert ((pl.rest_duration >= P.rest_min) & (pl.rest_duration <= P.rest_max)).all()
