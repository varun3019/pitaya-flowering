"""NASA POWER daily weather. Simulator forcing only: never a predictor, never joined
to bud records (the phenology sheet has no calendar dates)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import WEATHER_CSV

_RENAME = {
    "T2M": "t_mean",
    "T2M_MIN": "t_min",
    "T2M_MAX": "t_max",
    "RH2M": "rh",
    "ALLSKY_SFC_SW_DWN": "srad",
    "PRECTOTCORR": "precip",
}


def load_weather(path=WEATHER_CSV) -> pd.DataFrame:
    w = pd.read_csv(path, skiprows=14).replace(-999, np.nan)
    w["date"] = pd.to_datetime(w["YEAR"].astype(str), format="%Y") + pd.to_timedelta(w["DOY"] - 1, unit="D")
    w = w.rename(columns=_RENAME)
    return w[["date", "YEAR", "DOY", *_RENAME.values()]]


def night_temperature(offset_c: float = 0.0, path=WEATHER_CSV) -> np.ndarray:
    t = load_weather(path)["t_min"].to_numpy(dtype=float)
    if np.isnan(t).any():
        raise ValueError("night temperature series contains missing values")
    return t + offset_c


def day_temperature(offset_c: float = 0.0, path=WEATHER_CSV) -> np.ndarray:
    t = load_weather(path)["t_max"].to_numpy(dtype=float)
    if np.isnan(t).any():
        raise ValueError("day temperature series contains missing values")
    return t + offset_c


def gate_summary(t_min: np.ndarray, gate_c: float) -> dict:
    t = np.asarray(t_min, dtype=float)
    below = int((t < gate_c).sum())
    return dict(
        n=int(t.size),
        mean=float(t.mean()),
        sd=float(t.std(ddof=1)),
        min=float(t.min()),
        max=float(t.max()),
        nights_below_gate=below,
        fraction_below=below / t.size,
        lag1_autocorr=float(np.corrcoef(t[:-1], t[1:])[0, 1]),
    )
