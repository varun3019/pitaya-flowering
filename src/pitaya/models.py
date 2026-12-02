"""Model zoo. Hyperparameters are fixed here, in advance, and never tuned on test folds."""
from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, RegressorMixin, clone
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import (
    ExtraTreesClassifier,
    ExtraTreesRegressor,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
    StackingClassifier,
    StackingRegressor,
    VotingClassifier,
    VotingRegressor,
)
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, WhiteKernel
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC, SVR
from xgboost import XGBClassifier, XGBRegressor

from .config import SEED


def _col(X, name):
    return np.asarray(X[name], dtype=float)


# --------------------------------------------------------------------------- baselines
class Persistence(RegressorMixin, BaseEstimator):
    """next = current."""

    def fit(self, X, y):
        return self

    def predict(self, X):
        return _col(X, "length_t")


class PopulationMean(RegressorMixin, BaseEstimator):
    def fit(self, X, y):
        self.mean_ = float(np.mean(y))
        return self

    def predict(self, X):
        return np.full(len(X), self.mean_)


def _curve(keys, values):
    s = pd.Series(np.asarray(values, float)).groupby(np.asarray(keys)).mean().sort_index()
    return s


def _lookup(curve: pd.Series, keys):
    """Exact lookup; days absent from training fall back to log-linear interpolation."""
    k = np.asarray(keys, dtype=float)
    out = curve.reindex(k).to_numpy(dtype=float)
    miss = np.isnan(out)
    if miss.any():
        out[miss] = np.exp(np.interp(k[miss], curve.index.to_numpy(float), np.log(curve.to_numpy(float))))
    return out


class CurveLookup(RegressorMixin, BaseEstimator):
    """Training-group mean length at next_day."""

    def fit(self, X, y):
        self.curve_y_ = _curve(X["next_day"], y)
        return self

    def predict(self, X):
        return _lookup(self.curve_y_, X["next_day"])


class CurveRatio(RegressorMixin, BaseEstimator):
    """length_t * mean_y[next_day] / mean_length_t[day]. The reference model."""

    def fit(self, X, y):
        self.curve_y_ = _curve(X["next_day"], y)
        self.curve_t_ = _curve(X["day"], X["length_t"])
        return self

    def predict(self, X):
        return _col(X, "length_t") * _lookup(self.curve_y_, X["next_day"]) / _lookup(self.curve_t_, X["day"])


class StageByDayLookup(ClassifierMixin, BaseEstimator):
    """Modal training stage at next_day, falling back to stage_t."""

    def fit(self, X, y):
        s = pd.Series(np.asarray(y)).groupby(np.asarray(X["next_day"])).agg(lambda v: v.mode().iloc[0])
        self.table_ = s.to_dict()
        self.classes_ = np.unique(y)
        return self

    def predict(self, X):
        return np.array([self.table_.get(d, s) for d, s in zip(X["next_day"], X["stage_t"])])


class StagePersistence(ClassifierMixin, BaseEstimator):
    def fit(self, X, y):
        self.classes_ = np.unique(y)
        return self

    def predict(self, X):
        return np.asarray(X["stage_t"])


def baselines() -> dict:
    return {
        "persistence": Persistence(),
        "curve_lookup": CurveLookup(),
        "curve_ratio": CurveRatio(),
        "population_mean": PopulationMean(),
    }


def stage_baselines() -> dict:
    return {"stage_by_day_lookup": StageByDayLookup(), "persistence": StagePersistence()}


# --------------------------------------------------------------------------- column selection
class Cols(RegressorMixin, BaseEstimator):
    """Fit `model` on a fixed column subset of a DataFrame."""

    def __init__(self, model, cols):
        self.model = model
        self.cols = cols

    def fit(self, X, y, groups=None):
        self.model_ = clone(self.model)
        _fit(self.model_, X[list(self.cols)], y, groups=groups)
        if hasattr(self.model_, "classes_"):
            self.classes_ = self.model_.classes_
        return self

    def predict(self, X):
        return self.model_.predict(X[list(self.cols)])


# --------------------------------------------------------------------------- hybrids
class CurveResidual(RegressorMixin, BaseEstimator):
    """Fit `base` on `base_cols`, fit `model` on the residual, predict the sum."""

    def __init__(self, base=None, model=None, base_cols=None):
        self.base = base
        self.model = model
        self.base_cols = base_cols

    def fit(self, X, y):
        y = np.asarray(y, float)
        cols = list(self.base_cols) if self.base_cols is not None else list(X.columns)
        self.base_ = clone(self.base).fit(X[cols], y)
        self.model_ = clone(self.model).fit(X, y - self.base_.predict(X[cols]))
        self.cols_ = cols
        return self

    def predict(self, X):
        return self.base_.predict(X[self.cols_]) + self.model_.predict(X)


# --------------------------------------------------------------------------- group-aware stacking
def _accepts_groups(est) -> bool:
    return "groups" in inspect.signature(est.fit).parameters


def _fit(est, X, y, groups=None):
    if groups is not None and _accepts_groups(est):
        return est.fit(X, y, groups=groups)
    return est.fit(X, y)


class GroupStackingRegressor(RegressorMixin, BaseEstimator):
    """StackingRegressor whose internal cv is GroupKFold over the *training* groups,
    so the meta-learner never sees in-group base predictions."""

    def __init__(self, estimators, final_estimator=None, n_splits=None):
        self.estimators = estimators
        self.final_estimator = final_estimator
        self.n_splits = n_splits

    def fit(self, X, y, groups=None):
        if groups is None:
            raise ValueError("GroupStackingRegressor needs groups; plain KFold would leak")
        k = self.n_splits or len(np.unique(groups))
        cv = list(GroupKFold(n_splits=k).split(X, y, groups))
        self.stack_ = StackingRegressor(self.estimators, final_estimator=self.final_estimator, cv=cv)
        self.stack_.fit(X, y)
        return self

    def predict(self, X):
        return self.stack_.predict(X)


class GroupStackingClassifier(ClassifierMixin, BaseEstimator):
    def __init__(self, estimators, final_estimator=None, n_splits=None):
        self.estimators = estimators
        self.final_estimator = final_estimator
        self.n_splits = n_splits

    def fit(self, X, y, groups=None):
        if groups is None:
            raise ValueError("GroupStackingClassifier needs groups; plain KFold would leak")
        k = self.n_splits or len(np.unique(groups))
        cv = list(GroupKFold(n_splits=k).split(X, y, groups))
        self.stack_ = StackingClassifier(self.estimators, final_estimator=self.final_estimator, cv=cv)
        self.stack_.fit(X, y)
        self.classes_ = self.stack_.classes_
        return self

    def predict(self, X):
        return self.stack_.predict(X)


# --------------------------------------------------------------------------- regression zoo
def _scaled(m):
    return make_pipeline(StandardScaler(), m)


def rf(seed=SEED):
    return RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=seed, n_jobs=1)


def et(seed=SEED):
    return ExtraTreesRegressor(n_estimators=300, min_samples_leaf=2, random_state=seed, n_jobs=1)


def xgb(seed=SEED):
    return XGBRegressor(n_estimators=200, max_depth=3, learning_rate=0.05, random_state=seed, n_jobs=1)


def svr():
    return _scaled(SVR(C=100))


def gp(seed=SEED):
    kernel = 1.0 * RBF(length_scale=1.0) + WhiteKernel(noise_level=1.0)
    return _scaled(GaussianProcessRegressor(kernel=kernel, normalize_y=True, random_state=seed))


def mlp(seed=SEED):
    return TransformedTargetRegressor(
        regressor=_scaled(MLPRegressor(hidden_layer_sizes=(32, 16), max_iter=5000, random_state=seed)),
        transformer=StandardScaler(),
    )


def regression_zoo(seed=SEED) -> dict:
    return {
        "Ridge": _scaled(Ridge(alpha=1.0)),
        "Lasso": _scaled(Lasso(alpha=0.05, max_iter=50000)),
        "ElasticNet": _scaled(ElasticNet(alpha=0.05, l1_ratio=0.5, max_iter=50000)),
        "KNN": _scaled(KNeighborsRegressor(n_neighbors=5)),
        "SVR": svr(),
        "GaussianProcess": gp(seed),
        "RandomForest": rf(seed),
        "ExtraTrees": et(seed),
        "GradientBoosting": GradientBoostingRegressor(n_estimators=200, max_depth=2, learning_rate=0.05, random_state=seed),
        "HistGradientBoosting": HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=150, random_state=seed),
        "XGBoost": xgb(seed),
        "MLP": mlp(seed),
    }


def linear():
    return LinearRegression()


def hybrids(feature_cols, seed=SEED) -> dict:
    """Curve-ratio base plus an ML residual model on `feature_cols`."""
    return {
        "Hybrid curve_ratio + XGB residual": CurveResidual(
            base=CurveRatio(), model=Cols(xgb(seed), feature_cols), base_cols=["day", "next_day", "length_t"]
        )
    }


def ensembles(seed=SEED) -> dict:
    return {
        "Stacking (RF, XGB, SVR, GP)": GroupStackingRegressor(
            [("rf", rf(seed)), ("xgb", xgb(seed)), ("svr", svr()), ("gp", gp(seed))]
        ),
        "Voting (RF, ET, XGB)": VotingRegressor([("rf", rf(seed)), ("et", et(seed)), ("xgb", xgb(seed))]),
    }


# --------------------------------------------------------------------------- classifiers
class LabelEncoded(ClassifierMixin, BaseEstimator):
    """Wrap a classifier that needs 0..K-1 labels (XGBoost) around BBCH codes."""

    def __init__(self, model):
        self.model = model

    def fit(self, X, y):
        self.le_ = LabelEncoder().fit(y)
        self.classes_ = self.le_.classes_
        self.model_ = clone(self.model).fit(X, self.le_.transform(y))
        return self

    def predict_proba(self, X):
        p = self.model_.predict_proba(X)
        # pad columns for classes the inner model never saw
        if p.shape[1] < len(self.classes_):
            full = np.zeros((len(X), len(self.classes_)))
            full[:, : p.shape[1]] = p
            p = full
        return p

    def predict(self, X):
        return self.le_.inverse_transform(np.asarray(self.model_.predict(X), dtype=int))


def xgb_clf(seed=SEED):
    return LabelEncoded(XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, random_state=seed, n_jobs=1))


def classifier_zoo(seed=SEED) -> dict:
    rf_c = lambda: RandomForestClassifier(n_estimators=300, random_state=seed, n_jobs=1)  # noqa: E731
    lr_c = lambda: _scaled(LogisticRegression(max_iter=5000))  # noqa: E731
    return {
        "LogisticRegression": lr_c(),
        "KNN": _scaled(KNeighborsClassifier(n_neighbors=3)),
        "SVC": _scaled(SVC(C=10)),
        "RandomForest": rf_c(),
        "ExtraTrees": ExtraTreesClassifier(n_estimators=300, random_state=seed, n_jobs=1),
        "GradientBoosting": GradientBoostingClassifier(random_state=seed),
        "MLP": _scaled(MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=5000, random_state=seed)),
        "XGBoost": xgb_clf(seed),
        "Voting soft (RF, XGB, LogReg)": VotingClassifier(
            [("rf", rf_c()), ("xgb", xgb_clf(seed)), ("lr", lr_c())], voting="soft"
        ),
        "Stacking (RF, XGB, LogReg)": GroupStackingClassifier([("rf", rf_c()), ("xgb", xgb_clf(seed)), ("lr", lr_c())]),
    }
