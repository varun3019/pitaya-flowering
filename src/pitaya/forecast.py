"""Deployable inference: time-to-anthesis from one caliper reading.

Inverts the *empirical* mean-length curve, not the exponential equation: the
exponential overshoots the last two sampling days (~495 mm predicted at day 21
against ~315 observed), and the empirical curve is also what wins the benchmark."""
from __future__ import annotations

import numpy as np
import pandas as pd

ANTHESIS_LO, ANTHESIS_POINT, ANTHESIS_HI = 19.0, 20.0, 21.0
DAY_MIN, DAY_MAX = 0.0, 21.0


class BudForecaster:
    """Time-to-anthesis from one caliper reading."""

    def fit(self, df: pd.DataFrame) -> "BudForecaster":
        m = df.groupby(["treatment", "day"])["length"].mean()
        self.curves_ = {}
        for tr, s in m.groupby(level=0):
            s = s.droplevel(0).sort_index()
            # enforce monotone curve so the inverse is well defined
            self.curves_[int(tr)] = (s.index.to_numpy(float), np.maximum.accumulate(s.to_numpy(float)))
        st = df.groupby("day")["state"].agg(lambda v: v.mode().iloc[0])
        self.stage_days_ = st.index.to_numpy(float)
        self.stage_codes_ = st.to_numpy(int)
        return self

    def implied_day(self, treatment, length_mm) -> float:
        days, lengths = self.curves_[int(treatment)]
        d = float(np.interp(float(length_mm), lengths, days))
        return float(np.clip(d, DAY_MIN, DAY_MAX))

    def predict(self, treatment, length_mm) -> dict:
        d = self.implied_day(treatment, length_mm)
        # BBCH stage: modal stage of the latest sampling day not after the implied day
        k = max(int(np.searchsorted(self.stage_days_, d, side="right")) - 1, 0)
        return dict(
            implied_day=d,
            bbch_stage=int(self.stage_codes_[k]),
            days_to_anthesis=max(0.0, ANTHESIS_POINT - d),
            days_to_anthesis_lo=max(0.0, ANTHESIS_LO - d),
            days_to_anthesis_hi=max(0.0, ANTHESIS_HI - d),
        )
