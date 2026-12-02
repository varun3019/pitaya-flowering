"""The six supplemental-lighting policies.

Each policy is `(night_index, plot_state, night_temp, forecast_temp, params) -> bool`.
They are written with numpy operations so that `plot_state` may hold one plot
(scalars) or a whole orchard (arrays); the return value then has the same shape.

`plot_state` exposes:
    state            0 READY, 1 BUD, 2 REST (true state - only the oracle may read it)
    emergence_night  night of the most recent bud emergence, or -1 if none yet
    anthesis_hat     the controller's per-plot anthesis forecast for the current bud
                     (true A + N(0, sigma)); used only by `adaptive_forecast`
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import LightingParams

READY, BUD, REST = 0, 1, 2


@dataclass
class PlotState:
    state: np.ndarray
    emergence_night: np.ndarray
    anthesis_hat: np.ndarray


def _dark_window(n, ps: PlotState, anthesis_days, params: LightingParams):
    """True while the controller believes the plant is budding or resting.
    Emergence is observed with one night of lag, so the window opens at e + 1
    and lamps restart at e + 1 + anthesis + rest_constant."""
    e = np.asarray(ps.emergence_night)
    seen = (e >= 0) & (e < n)
    restart = e + 1 + anthesis_days + params.rest_constant
    return seen & (n < restart)


def fixed_continuous(n, ps, night_temp, forecast_temp, params):
    return np.ones_like(np.asarray(ps.state), dtype=bool)


def fixed_40_20(n, ps, night_temp, forecast_temp, params):
    return np.full(np.shape(ps.state), n % 60 < 40, dtype=bool)


def rule_based(n, ps, night_temp, forecast_temp, params):
    return ~_dark_window(n, ps, params.anthesis_constant, params)


def adaptive_no_forecast(n, ps, night_temp, forecast_temp, params):
    return rule_based(n, ps, night_temp, forecast_temp, params) & (np.asarray(forecast_temp) >= params.gate_c)


def adaptive_forecast(n, ps, night_temp, forecast_temp, params):
    on = ~_dark_window(n, ps, np.asarray(ps.anthesis_hat), params)
    return on & (np.asarray(forecast_temp) >= params.gate_c)


def oracle(n, ps, night_temp, forecast_temp, params):
    return (np.asarray(ps.state) == READY) & (np.asarray(night_temp) >= params.gate_c)


POLICIES = {
    "fixed_continuous": fixed_continuous,
    "fixed_40_20": fixed_40_20,
    "rule_based": rule_based,
    "adaptive_no_forecast": adaptive_no_forecast,
    "adaptive_forecast": adaptive_forecast,
    "oracle": oracle,
}
