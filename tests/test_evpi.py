from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pitaya import evpi as E
from pitaya.config import LightingParams

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "evpi_decomposition.csv"  # output of the original exploratory script


def test_reproducible():
    assert E.simulate(("A",), sigma=0.5, seed=2) == E.simulate(("A",), sigma=0.5, seed=2)


def test_unknown_quantity_rejected():
    with pytest.raises(ValueError):
        E.simulate(("X",))


def test_readiness_matches_oracle_within_1pct():
    p19 = E.p_anthesis_19()
    for seed in range(3):
        ready = E.simulate(("STATE",), sigma=0.5, seed=seed, p19=p19)
        orc = E.simulate(seed=seed, oracle=True, p19=p19)
        assert abs(ready[0] / orc[0] - 1) < 0.01
        assert abs(ready[1] / orc[1] - 1) < 0.01


def test_readiness_plus_temperature_is_the_oracle():
    p19 = E.p_anthesis_19()
    assert E.simulate(("STATE", "W"), seed=1, p19=p19) == E.simulate(seed=1, oracle=True, p19=p19)


def test_perfect_observer_equals_readiness_variant():
    p19 = E.p_anthesis_19()
    a = E.simulate(("STATE",), sigma=0.5, seed=4, p19=p19)
    b = E.simulate(("STATE",), sigma=0.5, seed=4, p19=p19, p_detect=1.0, p_false=0.0)
    assert a == b


def test_observer_noise_does_not_touch_other_variants():
    p19 = E.p_anthesis_19()
    a = E.simulate(sigma=0.5, seed=4, p19=p19)
    b = E.simulate(sigma=0.5, seed=4, p19=p19, p_detect=0.5, p_false=0.1)  # ignored without STATE
    assert a == b


def test_observer_noise_rejects_non_probabilities():
    with pytest.raises(ValueError):
        E.simulate(("STATE",), p_detect=1.2)


def test_missed_detections_cost_cycles():
    p19 = E.p_anthesis_19()
    full = E.simulate(("STATE",), sigma=0.5, seed=0, p19=p19)
    half = E.simulate(("STATE",), sigma=0.5, seed=0, p19=p19, p_detect=0.5)
    assert half[1] < full[1]


def test_steady_draws_do_not_depend_on_horizon():
    """per_quantity draws: the first 300 nights are the same whatever the horizon."""
    p19 = E.p_anthesis_19()
    short = replace(LightingParams(), plant_draws="per_quantity", n_nights=300, max_cycles=10)
    long_ = replace(short, n_nights=300, max_cycles=40)
    assert E.simulate(sigma=0.5, seed=1, params=short, p19=p19) == E.simulate(sigma=0.5, seed=1, params=long_, p19=p19)


DAYNIGHT = replace(LightingParams(), gate_mode="day_night", gate_c=19.0, day_gate_c=29.0)


@pytest.mark.parametrize("params", [LightingParams(), DAYNIGHT], ids=["night", "daynight"])
def test_readiness_recovers_at_least_95pct_of_evpi(params):
    """Under the evpi3.py information structure (day_info="oracle_only"), which is the default.
    Under day_info="forecast" this does not hold for the day/night gate; see the next test."""
    p19 = E.p_anthesis_19()
    base, orc, ready = [], [], []
    for s in range(5):
        base.append(E.simulate(sigma=0.5, seed=s, params=params, p19=p19)[0])
        orc.append(E.simulate(seed=s, oracle=True, params=params, p19=p19)[0])
        ready.append(E.simulate(("STATE",), sigma=0.5, seed=s, params=params, p19=p19)[0])
    share = (np.mean(base) - np.mean(ready)) / (np.mean(base) - np.mean(orc))
    assert share >= 0.95


def test_daynight_forecast_controllers_see_the_day_forecast():
    """With day_info="forecast" the adaptive controller gates on a day forecast, so it lights far
    fewer nights than the evpi3 structure, where it cannot see the day temperature."""
    p19 = E.p_anthesis_19()
    blind = E.simulate(sigma=0.5, seed=0, params=DAYNIGHT, p19=p19)[0]
    sees = E.simulate(sigma=0.5, seed=0, params=DAYNIGHT, p19=p19,
                      settings=E.EvpiSettings(day_info="forecast"))[0]
    assert sees < 0.7 * blind
    # readiness + exact temperature is the oracle under either structure
    for info in ("oracle_only", "forecast"):
        st = E.EvpiSettings(day_info=info)
        assert (E.simulate(("STATE", "W"), seed=1, params=DAYNIGHT, p19=p19, settings=st)
                == E.simulate(seed=1, oracle=True, params=DAYNIGHT, p19=p19, settings=st))


def test_daynight_reproduces_evpi3():
    """evpi3.py daynight, 20 seeds: EVPI 95.4 (69.7% of use), readiness 100.0%, A + REST 2.1%."""
    t, tot = E.decomposition(n_seeds=20, params=DAYNIGHT,
                             variants=[v for v in E.VARIANTS if v[0] in
                                       ("A + REST (all usable params)", "plot READINESS (observed)")])
    assert round(tot["evpi"], 1) == 95.4
    assert round(tot["evpi_pct_of_adaptive"], 1) == 69.7
    pct = dict(zip(t["knows"], t["pct_of_EVPI"]))
    assert round(pct["plot READINESS (observed)"], 1) == 100.0
    assert round(pct["A + REST (all usable params)"], 1) == 2.1


@pytest.mark.skipif(not REFERENCE.exists(), reason="reference CSV from the original script not present")
def test_reproduces_original_decomposition():
    """Full 30-seed run (~25 s): must equal the original script's CSV."""
    table, totals = E.decomposition(n_seeds=30, sigma=0.5)
    ref = pd.read_csv(REFERENCE)
    assert list(table["knows"]) == list(ref["knows"])
    num = [c for c in ref.columns if c != "knows"]
    np.testing.assert_allclose(table[num].to_numpy(), ref[num].to_numpy(), rtol=0, atol=1e-9)
    assert round(totals["evpi"], 2) == 6.51
