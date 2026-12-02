import pytest

from pitaya import data, growth


@pytest.fixture(scope="module")
def fits():
    return growth.fit_all(data.load_phenology())


def test_rates(fits):
    assert fits["rate"].between(0.20, 0.21).all()


def test_overlap(fits):
    assert growth.rates_overlap(fits)


def test_gompertz_at_bound(fits):
    assert fits["asymptote_at_bound"].all()


def test_doubling(fits):
    assert fits["doubling_days"].between(3.3, 3.45).all()


def test_exp_dataclass():
    f = growth.fit_exponential(data.load_phenology(), 1)
    assert f.predict(0) == pytest.approx(f.predict([0])[0])
    assert f.rate_lo < f.rate < f.rate_hi
