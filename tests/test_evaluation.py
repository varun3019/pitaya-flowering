import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin

from pitaya import evaluation as ev


class SpyModel(BaseEstimator, RegressorMixin):
    seen = []

    def fit(self, X, y, groups=None):
        self.train_groups_ = set(np.unique(groups))
        return self

    def predict(self, X):
        SpyModel.seen.append(self.train_groups_)
        return np.zeros(len(X))


def _toy(seed=0):
    rng = np.random.default_rng(seed)
    groups = np.repeat(np.arange(9), 10)
    # strong per-group offset -> within-group errors correlated
    y = rng.normal(size=groups.size) + 3 * rng.normal(size=9)[groups]
    return np.c_[groups], y, groups


def test_logo_disjoint():
    X, y, groups = _toy()
    SpyModel.seen = []
    _, folds = ev.leave_one_group_out(X, y, groups, SpyModel, return_folds=True)
    assert len(folds) == 9
    for (tr, te), seen in zip(folds, SpyModel.seen):
        assert not set(groups[tr]) & set(groups[te])
        assert set(groups[te]) not in seen and groups[te][0] not in seen


def test_perfect_prediction():
    _, y, groups = _toy()
    m, lo, hi = ev.group_bootstrap_ci(y, y, groups)
    assert m == 0 and lo == 0 and hi == 0


def test_group_bootstrap_wider_than_row():
    _, y, groups = _toy()
    pred = np.zeros_like(y)
    _, glo, ghi = ev.group_bootstrap_ci(y, pred, groups)
    _, rlo, rhi = ev.row_bootstrap_ci(y, pred)
    assert ghi - glo > rhi - rlo


def test_paired_identical_is_zero():
    _, y, groups = _toy()
    d, lo, hi = ev.paired_group_bootstrap(y, y + 1, y + 1, groups)
    assert d == lo == hi == 0


def test_classification_metrics():
    m = ev.classification_metrics([1, 2, 2, 3], [1, 2, 3, 3])
    assert m["accuracy"] == 0.75 and m["n_errors"] == 1
