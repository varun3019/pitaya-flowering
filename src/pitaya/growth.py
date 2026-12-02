"""Exponential and Gompertz growth fits per treatment."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from .config import TREATMENT_NAMES


@dataclass(frozen=True)
class ExpFit:
    treatment: int
    intercept: float
    rate: float
    rate_lo: float
    rate_hi: float
    r2: float
    n: int

    @property
    def doubling_days(self) -> float:
        return float(np.log(2) / self.rate)

    def predict(self, day):
        return np.exp(self.intercept + self.rate * np.asarray(day, dtype=float))


@dataclass(frozen=True)
class GompertzFit:
    treatment: int
    A: float
    b: float
    k: float
    r2: float
    asymptote_at_bound: bool

    def predict(self, day):
        return gompertz(np.asarray(day, dtype=float), self.A, self.b, self.k)


def gompertz(t, A, b, k):
    return A * np.exp(-b * np.exp(-k * t))


def _r2(y, p):
    y, p = np.asarray(y), np.asarray(p)
    return float(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum())


def _rows(df, treatment):
    return df[(df["treatment"] == treatment) & (df["length"] > 0)]


def fit_exponential(df: pd.DataFrame, treatment: int, n_boot: int = 600, seed: int = 0) -> ExpFit:
    s = _rows(df, treatment)
    t, y = s["day"].to_numpy(float), s["length"].to_numpy(float)
    rate, intercept = np.polyfit(t, np.log(y), 1)
    r2 = _r2(y, np.exp(intercept + rate * t))  # original scale, not log scale

    rng = np.random.default_rng(seed)
    groups = s["group"].to_numpy()
    uniq = np.unique(groups)
    idx_by_group = {g: np.flatnonzero(groups == g) for g in uniq}
    boots = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.choice(uniq, len(uniq))
        ii = np.concatenate([idx_by_group[g] for g in pick])
        boots[b] = np.polyfit(t[ii], np.log(y[ii]), 1)[0]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return ExpFit(int(treatment), float(intercept), float(rate), float(lo), float(hi), r2, len(s))


def fit_gompertz(df: pd.DataFrame, treatment: int, asymptote_max: float = 2000.0) -> GompertzFit:
    s = _rows(df, treatment)
    t, y = s["day"].to_numpy(float), s["length"].to_numpy(float)
    lower, upper = [250.0, 0.5, 0.01], [asymptote_max, 50.0, 1.0]
    p0 = [min(max(1.5 * y.max(), lower[0] + 1), asymptote_max - 1), 5.0, 0.1]
    (A, b, k), _ = curve_fit(gompertz, t, y, p0=p0, bounds=(lower, upper), maxfev=20000)
    at_bound = bool(np.isclose(A, asymptote_max, rtol=1e-3))
    return GompertzFit(int(treatment), float(A), float(b), float(k), _r2(y, gompertz(t, A, b, k)), at_bound)


def fit_all(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for tr in sorted(df["treatment"].unique()):
        e, g = fit_exponential(df, tr), fit_gompertz(df, tr)
        rows.append(
            dict(
                treatment=tr,
                name=TREATMENT_NAMES.get(tr, str(tr)),
                rate=e.rate,
                rate_lo=e.rate_lo,
                rate_hi=e.rate_hi,
                doubling_days=e.doubling_days,
                r2_exp=e.r2,
                intercept=e.intercept,
                n=e.n,
                gompertz_A=g.A,
                gompertz_b=g.b,
                gompertz_k=g.k,
                r2_gompertz=g.r2,
                asymptote_at_bound=g.asymptote_at_bound,
            )
        )
    return pd.DataFrame(rows)


def rates_overlap(fits) -> bool:
    """True when all bootstrap rate intervals share a common point."""
    if isinstance(fits, pd.DataFrame):
        lo, hi = fits["rate_lo"], fits["rate_hi"]
    else:
        lo, hi = [f.rate_lo for f in fits], [f.rate_hi for f in fits]
    return bool(max(lo) <= min(hi))
