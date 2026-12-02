import numpy as np
import pytest

from pitaya import data
from pitaya.forecast import BudForecaster


@pytest.fixture(scope="module")
def df():
    return data.load_phenology()


@pytest.fixture(scope="module")
def fc(df):
    return BudForecaster().fit(df)


@pytest.mark.parametrize("tr", [1, 2, 3])
def test_monotonic(fc, tr):
    days = [fc.implied_day(tr, L) for L in np.linspace(1, 400, 200)]
    assert np.all(np.diff(days) >= 0)


@pytest.mark.parametrize("tr", [1, 2, 3])
def test_day14_roundtrip(fc, df, tr):
    L14 = df[(df.treatment == tr) & (df.day == 14)]["length"].mean()
    assert abs(fc.implied_day(tr, L14) - 14) < 0.5


def test_days_to_anthesis(fc, df):
    L21 = df[(df.treatment == 1) & (df.day == 21)]["length"].mean()
    L0 = df[(df.treatment == 1) & (df.day == 0)]["length"].mean()
    assert fc.predict(1, L21)["days_to_anthesis"] == 0
    assert fc.predict(1, L0)["days_to_anthesis"] == pytest.approx(20, abs=0.5)
    p = fc.predict(1, L0)
    assert p["days_to_anthesis_lo"] <= p["days_to_anthesis"] <= p["days_to_anthesis_hi"]
    assert p["bbch_stage"] == 510
