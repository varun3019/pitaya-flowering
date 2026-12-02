import pytest

from pitaya import data


@pytest.fixture(scope="module")
def df():
    return data.load_phenology()


def test_rows(df):
    assert len(df) == 3012


def test_groups(df):
    assert df["group"].nunique() == 9


def test_group_series(df):
    assert len(data.group_series(df)) == 80


def test_lag_samples(df):
    assert len(data.lag_samples(data.group_series(df))) == 62


def test_early_pairs(df):
    assert len(data.early_pairs(df, target=14)) == 138
    assert len(data.early_pairs(df, target=19)) == 106


def test_anthesis_fraction(df):
    assert round(data.anthesis_fraction(df), 3) == 0.374


def test_stage_by_day(df):
    ct = data.stage_by_day(df)
    n_stages = (ct > 0).sum(axis=1)
    for day, k in n_stages.items():
        if day == 19:
            assert k == 2
            assert set(ct.columns[ct.loc[19] > 0]) == {518, 519}
        else:
            assert k == 1, day


def test_fruit_quality_loads():
    assert len(data.load_fruit_quality()) == 95
