"""Monte Carlo orchard: READY(0) -> BUD(1) -> REST(2) -> READY.

Common random numbers: plant parameters are drawn per plot, seeded on (seed, plot)
only; the weather start offset and forecast noise are seeded on `seed` only. Every
policy therefore sees identical plants and identical weather.

Induction progress uses the TRUE night temperature; only the gating decision of the
adaptive policies sees the forecast."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy import stats

from .config import SEED, LightingParams
from .controller import BUD, POLICIES, READY, REST, PlotState
from .weather import day_temperature, night_temperature

ANTHESIS_19_FRACTION = 0.374  # data.anthesis_fraction(): share of day-19 buds already at BBCH 519


@lru_cache(maxsize=1)
def _observed_record() -> np.ndarray:
    t = night_temperature()
    t.setflags(write=False)
    return t


@dataclass
class Plants:
    required_induction: np.ndarray  # (n_plots, max_cycles + 1)
    A: np.ndarray                   # (n_plots, max_cycles + 1)
    rest_duration: np.ndarray       # (n_plots, max_cycles + 1)
    eps: np.ndarray                 # (n_plots, max_cycles + 1) standard normal, scaled by sigma at use
    start_fraction: np.ndarray      # (n_plots,)


def draw_plants(params: LightingParams, seed: int = SEED) -> Plants:
    """Depends only on (seed, plot) and the plant constants - never on the policy."""
    key = (seed, params.n_plots, params.max_cycles, params.induction_mean, params.induction_sd,
           params.rest_min, params.rest_max)
    if params.plant_draws == "per_quantity":
        return _draw_plants_per_quantity(*key)
    if params.plant_draws != "sequential":
        raise ValueError(f"unknown plant_draws {params.plant_draws!r}")
    return _draw_plants_cached(*key)


@lru_cache(maxsize=256)
def _draw_plants_per_quantity(seed, n_plots, max_cycles, induction_mean, induction_sd, rest_min, rest_max) -> Plants:
    """One stream per (seed, plot, quantity): cycle c's parameters do not depend on max_cycles."""
    k = max_cycles + 1
    ri, A, rest, eps, u = [], [], [], [], []
    for plot in range(n_plots):
        g = [np.random.default_rng([seed, plot, q]) for q in range(6)]
        ri.append(np.maximum(5.0, g[0].normal(induction_mean, induction_sd, k)))
        is19 = g[1].random(k) < ANTHESIS_19_FRACTION
        A.append(np.where(is19, 19, g[2].choice([20, 21], size=k)))
        rest.append(g[3].uniform(rest_min, rest_max, k))
        eps.append(g[4].normal(0.0, 1.0, k))
        u.append(g[5].random())
    return Plants(np.array(ri), np.array(A, dtype=float), np.array(rest), np.array(eps), np.array(u))


@lru_cache(maxsize=256)
def _draw_plants_cached(seed, n_plots, max_cycles, induction_mean, induction_sd, rest_min, rest_max) -> Plants:
    params = LightingParams(n_plots=n_plots, max_cycles=max_cycles, induction_mean=induction_mean,
                            induction_sd=induction_sd, rest_min=rest_min, rest_max=rest_max)
    k = params.max_cycles + 1
    ri, A, rest, eps, u = [], [], [], [], []
    for plot in range(params.n_plots):
        rng = np.random.default_rng([seed, plot])
        ri.append(np.maximum(5.0, rng.normal(params.induction_mean, params.induction_sd, k)))
        is19 = rng.random(k) < ANTHESIS_19_FRACTION
        A.append(np.where(is19, 19, rng.choice([20, 21], size=k)))
        rest.append(rng.uniform(params.rest_min, params.rest_max, k))
        eps.append(rng.normal(0.0, 1.0, k))
        u.append(rng.random())
    return Plants(np.array(ri), np.array(A, dtype=float), np.array(rest), np.array(eps), np.array(u))


@lru_cache(maxsize=1)
def _observed_day_record() -> np.ndarray:
    t = day_temperature()
    t.setflags(write=False)
    return t


def draw_weather(params: LightingParams, seed: int = SEED, t_record: np.ndarray | None = None,
                 tmax_record: np.ndarray | None = None):
    """Returns (true, forecast) gate temperatures, one per night.

    In "night" mode this is the night minimum. In "day_night" mode it is a night-equivalent
    temperature, gate_c + min(t_min - gate_c, t_max - day_gate_c), which reaches gate_c exactly
    when both halves of the day/night threshold are met, so the policies need no change.
    Night n is paired with the same calendar day's maximum. The day forecast gets its own
    error, drawn after the night errors so the night-mode stream is unchanged."""
    t = _observed_record() if t_record is None else np.asarray(t_record, float)
    t = t + params.temp_offset_c
    rng = np.random.default_rng(seed)
    start = int(rng.integers(0, t.size))
    idx = (start + np.arange(params.n_nights)) % t.size
    true = t[idx]
    forecast = true + rng.normal(0.0, params.forecast_temp_sd, params.n_nights)
    if params.gate_mode == "night":
        return true, forecast
    if params.gate_mode != "day_night":
        raise ValueError(f"unknown gate_mode {params.gate_mode!r}")
    tx = _observed_day_record() if tmax_record is None else np.asarray(tmax_record, float)
    if tx.size != t.size:
        raise ValueError("day and night records must have the same length")
    tx = tx + params.temp_offset_c
    true_max = tx[idx]
    fc_max = true_max + rng.normal(0.0, params.forecast_temp_sd, params.n_nights)
    g, d = params.gate_c, params.day_gate_c
    return g + np.minimum(true - g, true_max - d), g + np.minimum(forecast - g, fc_max - d)


def simulate(policy, params: LightingParams = LightingParams(), sigma: float = 0.5, seed: int = SEED,
             t_record: np.ndarray | None = None, return_trace: bool = False,
             tmax_record: np.ndarray | None = None):
    if isinstance(policy, str):
        policy = POLICIES[policy]
    P = params.n_plots
    plants = draw_plants(params, seed)
    true_t, fc_t = draw_weather(params, seed, t_record, tmax_record)
    rows = np.arange(P)

    state = np.full(P, REST)
    cycle = np.zeros(P, dtype=int)
    if params.phase_spread_nights > 0:
        # remaining first rest uniform on [0, phase_spread_nights]: phases spread over a cycle
        rest_elapsed = plants.rest_duration[:, 0] - plants.start_fraction * params.phase_spread_nights
    else:
        rest_elapsed = plants.start_fraction * plants.rest_duration[:, 0]
    induction = np.zeros(P)
    bud_age = np.zeros(P)
    emergence = np.full(P, -1)
    lamp = np.zeros(P)
    wasted = np.zeros(P)
    cycles = np.zeros(P)
    trace = []

    for n in range(params.n_nights):
        c = np.minimum(cycle, params.max_cycles)
        A = plants.A[rows, c]
        ps = PlotState(state=state.copy(), emergence_night=emergence.copy(), anthesis_hat=A + sigma * plants.eps[rows, c])
        ready = state == READY
        on = np.broadcast_to(np.asarray(policy(n, ps, true_t[n], fc_t[n], params), dtype=bool), (P,))
        progress = ready & on & (true_t[n] >= params.gate_c)
        counted = n >= params.burn_in  # warm-up nights are simulated but not counted
        if counted:
            lamp += on
            wasted += on & ~progress
        induction += progress
        if return_trace:
            trace.append(dict(night=n, on=on.copy(), state=state.copy(), emergence=emergence.copy()))

        # READY -> BUD
        emerge = ready & (induction >= plants.required_induction[rows, c])
        state = np.where(emerge, BUD, state)
        bud_age = np.where(emerge, 0, bud_age)
        emergence = np.where(emerge, n, emergence)
        induction = np.where(emerge, 0, induction)

        # BUD -> REST
        in_bud = (state == BUD) & ~emerge
        bud_age = np.where(in_bud, bud_age + 1, bud_age)
        done = in_bud & (bud_age >= A)
        if counted:
            cycles += done
        state = np.where(done, REST, state)
        rest_elapsed = np.where(done, 0.0, rest_elapsed)
        cycle = np.where(done, cycle + 1, cycle)

        # REST -> READY
        in_rest = (state == REST) & ~done
        rest_elapsed = np.where(in_rest, rest_elapsed + 1, rest_elapsed)
        c2 = np.minimum(cycle, params.max_cycles)
        back = in_rest & (rest_elapsed >= plants.rest_duration[rows, c2])
        state = np.where(back, READY, state)

    total_cycles = cycles.sum()
    lamp_total = lamp.sum()
    lnpc = lamp_total / total_cycles if total_cycles > 0 else np.inf
    out = dict(
        lamp_nights_per_cycle=float(lnpc),
        cycles_per_plot=float(total_cycles / P),
        wasted_fraction=float(wasted.sum() / lamp_total) if lamp_total > 0 else 0.0,
        kwh_per_cycle=float(lnpc * params.kwh_per_lit_night),
        fraction_nights_below_gate=float(np.mean(true_t[params.burn_in:] < params.gate_c)),
        lamp_nights_total=float(lamp_total),
        wasted_total=float(wasted.sum()),
    )
    if return_trace:
        out["trace"] = trace
        out["plants"] = plants
    return out


def _t_interval(x, level=0.95):
    x = np.asarray(x, float)
    m = x.mean()
    if x.size < 2:
        return m, m, m
    h = stats.t.ppf(0.5 + level / 2, x.size - 1) * x.std(ddof=1) / np.sqrt(x.size)
    return m, m - h, m + h


METRICS = ["lamp_nights_per_cycle", "cycles_per_plot", "wasted_fraction", "kwh_per_cycle", "fraction_nights_below_gate"]


def run_policies(params: LightingParams = LightingParams(), sigma: float = 0.5, n_seeds: int = 30,
                 policies=None, t_record=None, n_jobs: int = 1) -> pd.DataFrame:
    """Mean and 95% t-interval across seeds. The intervals describe simulation
    variability only - every orchard draws from the same two-year weather record."""
    policies = list(POLICIES) if policies is None else list(policies)
    rows = []
    for name in policies:
        if n_jobs == 1:
            runs = [simulate(name, params, sigma, seed, t_record) for seed in range(n_seeds)]
        else:
            from joblib import Parallel, delayed
            runs = Parallel(n_jobs=n_jobs)(delayed(simulate)(name, params, sigma, seed, t_record)
                                           for seed in range(n_seeds))
        row = dict(policy=name, sigma=sigma, n_seeds=n_seeds, temp_offset_c=params.temp_offset_c)
        for m in METRICS:
            mean, lo, hi = _t_interval([r[m] for r in runs])
            row[m], row[f"{m}_lo"], row[f"{m}_hi"] = mean, lo, hi
        rows.append(row)
    return pd.DataFrame(rows)


def forecast_sweep(params: LightingParams = LightingParams(), sigmas=(0, 0.5, 1, 2, 3, 5, 7.5, 10), n_seeds: int = 30,
                   n_jobs: int = 1):
    out = [run_policies(params, s, n_seeds, policies=["adaptive_forecast"], n_jobs=n_jobs) for s in sigmas]
    return pd.concat(out, ignore_index=True)


def site_counterfactual(params: LightingParams = LightingParams(), offsets=(0, -1, -2, -3, -4, -5, -6),
                        sigma: float = 0.5, n_seeds: int = 30,
                        policies=("rule_based", "adaptive_no_forecast", "adaptive_forecast", "oracle"),
                        n_jobs: int = 1) -> pd.DataFrame:
    base_mean = float(night_temperature().mean())
    frames = []
    for off in offsets:
        p = replace(params, temp_offset_c=float(off))
        df = run_policies(p, sigma, n_seeds, policies=policies, n_jobs=n_jobs)
        df["mean_t_min"] = base_mean + off
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    # at very cold offsets almost no cycle completes and lamp-nights/cycle explodes;
    # threshold: one cycle per plot per 300 counted nights
    out["interpretable"] = out["cycles_per_plot"] >= counted_nights(params) / 300.0
    return out


def counted_nights(params: LightingParams) -> int:
    return params.n_nights - params.burn_in


def counterfactual_summary(cf: pd.DataFrame, counted: int = 300) -> pd.DataFrame:
    """One row per temperature offset. Gate benefit = lamp-night saving over rule_based,
    for both adaptive controllers. Cycle columns expose the flowering cost: the gate can
    skip nights forecast cold that are actually warm, which slows induction."""
    w = cf.pivot(index="temp_offset_c", columns="policy", values="lamp_nights_per_cycle")
    cyc = cf.pivot(index="temp_offset_c", columns="policy", values="cycles_per_plot")
    s = pd.DataFrame({
        "mean_t_min": cf.groupby("temp_offset_c")["mean_t_min"].first(),
        "rule_based": w["rule_based"],
        "adaptive_no_forecast": w["adaptive_no_forecast"],
        "adaptive_forecast": w["adaptive_forecast"],
        "oracle": w["oracle"],
        "gate_benefit_pct": 100 * (1 - w["adaptive_forecast"] / w["rule_based"]),
        "gate_benefit_no_forecast_pct": 100 * (1 - w["adaptive_no_forecast"] / w["rule_based"]),
        "cycles_rule_based": cyc["rule_based"],
        "cycles_adaptive_no_forecast": cyc["adaptive_no_forecast"],
        "cycles_adaptive_forecast": cyc["adaptive_forecast"],
        "cycle_loss_no_forecast_pct": 100 * (1 - cyc["adaptive_no_forecast"] / cyc["rule_based"]),
        "min_cycles_per_plot": cyc.min(axis=1),
    })
    s = s.reset_index().sort_values("temp_offset_c", ascending=False)
    s["interpretable"] = s["min_cycles_per_plot"] >= counted / 300.0
    return s
