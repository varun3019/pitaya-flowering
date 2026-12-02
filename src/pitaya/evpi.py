"""Expected value of perfect information (EVPI), decomposed by source of uncertainty.

Ported from `src/pitaya/evpi2.py` (an exploratory script). Not in BUILD_SPEC. It keeps that
script's own simulator, random streams and weather windowing, so that it reproduces
`evpi_decomposition.csv` exactly; it does NOT share `simulator.simulate`, whose plant draws
and seeding differ. Its numbers are therefore close to, not identical with, Table 2.

Uncertain to the controller:
    A     anthesis delay after emergence      (data: 19-21 d)
    R     lit nights needed to induce         (literature: mean 32, SD 4)
    REST  recovery length before next cycle   (assumed: U(25, 45))
    W     night temperature                   (observed; forecast with 1 C error)
    STATE whether a plot is ready to be induced (observed directly by the oracle only)

The adaptive controller forecasts A and nothing else. Each variant gives it perfect
knowledge of one or more quantities; the gain over the adaptive controller, as a share of
the total EVPI (adaptive minus oracle), says which quantity is worth predicting.

Lamp-nights per cycle is a ratio, so a variant can use fewer lamp-nights per cycle than
the oracle: the oracle lights every ready night whose TRUE temperature passes the gate,
which maximises cycles, not lamp-nights per cycle. Shares above 100% are possible."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .config import SEED, LightingParams
from .data import anthesis_fraction, load_phenology
from .weather import day_temperature, night_temperature

KNOWABLE = frozenset({"A", "R", "REST", "W", "STATE"})
READY, BUD, REST = 0, 1, 2

# (label, quantities known). The first six are the rows of evpi_decomposition.csv.
VARIANTS = [
    ("anthesis delay A", ("A",)),
    ("rest duration REST", ("REST",)),
    ("night temperature W", ("W",)),
    ("A + REST (all usable params)", ("A", "REST")),
    ("plot READINESS (observed)", ("STATE",)),
    ("readiness + temperature", ("STATE", "W")),
]
# Not in the original script's table: the induction requirement R, alone and combined.
EXTRA_VARIANTS = [
    ("induction requirement R", ("R",)),
    ("A + R + REST (all plant parameters)", ("A", "R", "REST")),
    ("A + R + REST + W (all four parameters)", ("A", "R", "REST", "W")),
]


@dataclass(frozen=True)
class EvpiSettings:
    n_orchards: int = 10       # orchards per seed, each with its own weather window
    rng2_offset: int = 10_000  # second stream (forecast and anthesis noise) = seed + offset
    obs_offset: int = 20_000   # third stream (readiness-observation noise) = seed + offset
    # Only used when params.gate_mode == "day_night". Who sees the same calendar day's maximum:
    #   "oracle_only" (as in evpi3.py): the oracle and the readiness variant gate on the TRUE
    #       day maximum; the adaptive controller does not see it at all and gates on the night
    #       forecast only.
    #   "forecast" (as in simulator.draw_weather): the adaptive and readiness controllers gate on
    #       a forecast of the day maximum with forecast_temp_sd error (exact when "W" is known);
    #       the oracle gates on the truth.
    day_info: str = "oracle_only"


def p_anthesis_19() -> float:
    return anthesis_fraction(load_phenology())


def simulate(know=(), sigma: float = 0.0, seed: int = SEED, oracle: bool = False,
             params: LightingParams = LightingParams(), settings: EvpiSettings = EvpiSettings(),
             t_record: np.ndarray | None = None, p19: float | None = None,
             tmax_record: np.ndarray | None = None,
             p_detect: float = 1.0, p_false: float = 0.0) -> tuple[float, float]:
    """Returns (lamp-nights per cycle, cycles per plot), averaged over orchards.

    know: subset of KNOWABLE the controller knows exactly. With "STATE" the controller lights
    every ready plot whose forecast temperature passes the gate.

    With params.gate_mode == "day_night", a night counts toward induction only if its minimum
    reaches params.gate_c and the same calendar day's maximum reaches params.day_gate_c;
    settings.day_info says which controllers see the day maximum."""
    know = frozenset(know)
    if not know <= KNOWABLE:
        raise ValueError(f"unknown quantities {sorted(know - KNOWABLE)}")
    if params.gate_mode not in ("night", "day_night"):
        raise ValueError(f"unknown gate_mode {params.gate_mode!r}")
    if settings.day_info not in ("oracle_only", "forecast"):
        raise ValueError(f"unknown day_info {settings.day_info!r}")
    day_gated = params.gate_mode == "day_night"
    W = night_temperature() if t_record is None else np.asarray(t_record, float)
    p19 = p_anthesis_19() if p19 is None else p19
    O, P, T, K = settings.n_orchards, params.n_plots, params.n_nights, params.max_cycles
    gate = params.gate_c

    rng = np.random.default_rng(seed)
    rng2 = np.random.default_rng(seed + settings.rng2_offset)
    if not (0.0 <= p_false <= 1.0 and 0.0 <= p_detect <= 1.0):
        raise ValueError("p_detect and p_false must be probabilities")
    # Imperfect readiness observation ("STATE" only): its own stream, one uniform per plot per
    # night, shared by every (p_detect, p_false) setting. With the defaults (1, 0) the observer
    # is perfect, because u < 1 always holds and u < 0 never does.
    obs_u = None
    if "STATE" in know:
        obs_u = np.random.default_rng(seed + settings.obs_offset).random(
            (params.n_nights, settings.n_orchards, params.n_plots))
    start = rng.integers(0, W.size, O)
    idx = [(start[o] + np.arange(T)) % W.size for o in range(O)]
    true_t = np.stack([np.take(W, i) for i in idx])
    if params.plant_draws == "sequential":
        # the original script's draw order; draws depend on max_cycles and n_nights
        fc_t = true_t.copy() if "W" in know else true_t + rng2.normal(0, params.forecast_temp_sd, (O, T))
        required = np.maximum(5, rng.normal(params.induction_mean, params.induction_sd, (O, P, K)))
        A_all = np.where(rng.random((O, P, K)) < p19, 19, rng.choice([20, 21], (O, P, K))).astype(float)
        rest_all = rng.uniform(params.rest_min, params.rest_max, (O, P, K))
        rest_init = rng.uniform(params.rest_min, params.rest_max, (O, P))
        rest_elapsed = rng.uniform(0, 1, (O, P)) * rest_init
        eps = rng2.standard_normal((O, P, K))
    elif params.plant_draws == "per_quantity":
        # one stream per quantity, cycle (or night) as the leading axis, so cycle c and night n
        # get the same values whatever max_cycles and n_nights are
        g = [np.random.default_rng([seed, 100 + q]) for q in range(8)]

        def per_cycle(a):  # (K, O, P) -> (O, P, K)
            return np.moveaxis(a, 0, -1)
        fc_noise = g[0].normal(0, params.forecast_temp_sd, (T, O)).T
        fc_t = true_t.copy() if "W" in know else true_t + fc_noise
        required = np.maximum(5, per_cycle(g[1].normal(params.induction_mean, params.induction_sd, (K, O, P))))
        A_all = np.where(per_cycle(g[2].random((K, O, P))) < p19, 19,
                         per_cycle(g[3].choice([20, 21], (K, O, P)))).astype(float)
        rest_all = per_cycle(g[4].uniform(params.rest_min, params.rest_max, (K, O, P)))
        rest_init = g[5].uniform(params.rest_min, params.rest_max, (O, P))
        u0 = g[6].uniform(0, 1, (O, P))
        rest_elapsed = (rest_init - u0 * params.phase_spread_nights if params.phase_spread_nights > 0
                        else u0 * rest_init)
        eps = per_cycle(g[7].standard_normal((K, O, P)))
    else:
        raise ValueError(f"unknown plant_draws {params.plant_draws!r}")

    # Day gate. All draws come after the night-mode draws, so night-mode results are unchanged.
    true_ok = np.ones((O, T), bool)      # truth: does the day maximum pass?
    seen_ok = np.ones((O, T), bool)      # what the adaptive and readiness controllers see
    if day_gated:
        WD = day_temperature() if tmax_record is None else np.asarray(tmax_record, float)
        if WD.size != W.size:
            raise ValueError("day and night records must have the same length")
        true_d = np.stack([np.take(WD, i) for i in idx])
        true_ok = true_d >= params.day_gate_c
        if settings.day_info == "forecast":
            fc_d = true_d.copy() if "W" in know else true_d + rng2.normal(0, params.forecast_temp_sd, (O, T))
            seen_ok = fc_d >= params.day_gate_c
    # evpi3.py: the readiness variant sees the true day maximum; the adaptive controller none.
    adaptive_ok = seen_ok
    ready_ok = true_ok if settings.day_info == "oracle_only" else seen_ok

    cycle = np.zeros((O, P), int)

    def current(a):
        return np.take_along_axis(a, np.minimum(cycle, K - 1)[..., None], 2)[..., 0]

    state = np.full((O, P), REST)
    rest_now = rest_init.copy()
    induction = np.zeros((O, P))
    bud_age = np.zeros((O, P))
    cycles = np.zeros((O, P))
    lamp = np.zeros((O, P))
    restart = np.zeros((O, P))
    emergence = np.full((O, P), -1.0)
    seen = np.zeros((O, P), bool)

    for n in range(T):
        tn, tf = true_t[:, n][:, None], fc_t[:, n][:, None]
        day_true, day_seen = true_ok[:, n][:, None], adaptive_ok[:, n][:, None]
        ready = state == READY
        Ri, A, RE = current(required), current(A_all), current(rest_all)
        if oracle:
            on = ready & (tn >= gate) & day_true
        elif "STATE" in know:
            u = obs_u[n]
            seen_ready = np.where(ready, u < p_detect, u < p_false)
            on = seen_ready & (tf >= gate) & ready_ok[:, n][:, None]
        else:
            newly = (state == BUD) & (emergence >= 0) & (emergence < n) & ~seen
            if newly.any():
                if "A" in know:
                    A_hat = A
                elif sigma > 0:
                    A_hat = A + sigma * current(eps)
                else:
                    A_hat = np.full((O, P), float(params.anthesis_constant))
                RE_hat = RE if "REST" in know else np.full((O, P), float(params.rest_constant))
                restart = np.where(newly, emergence + 1 + A_hat + RE_hat, restart)
                seen = seen | newly
            on = (n >= restart) & (tf >= gate) & day_seen
            if "R" in know:
                on = on & (induction < Ri)  # stop once this cycle's induction quota is met
        progress = ready & on & (tn >= gate) & day_true
        counted = n >= params.burn_in  # warm-up nights are simulated but not counted
        if counted:
            lamp += on
        induction += progress

        emerge = ready & (induction >= Ri)
        state = np.where(emerge, BUD, state)
        bud_age = np.where(emerge, 0, bud_age)
        emergence = np.where(emerge, n, emergence)
        seen = np.where(emerge, False, seen)
        induction = np.where(emerge, 0, induction)

        in_bud = (state == BUD) & ~emerge
        bud_age = np.where(in_bud, bud_age + 1, bud_age)
        done = in_bud & (bud_age >= A)
        if counted:
            cycles += done
        rest_now = np.where(done, RE, rest_now)
        state = np.where(done, REST, state)
        rest_elapsed = np.where(done, 0, rest_elapsed)

        in_rest = (state == REST) & ~done
        rest_elapsed = np.where(in_rest, rest_elapsed + 1, rest_elapsed)
        back = in_rest & (rest_elapsed >= rest_now)
        cycle = cycle + back
        state = np.where(back, READY, state)

    per_orchard_cycles = cycles.sum(1)
    lnpc = lamp.sum(1) / np.maximum(per_orchard_cycles, 1)
    return float(lnpc.mean()), float(per_orchard_cycles.mean() / P)


def _t_interval(x, level=0.95):
    x = np.asarray(x, float)
    m = x.mean()
    h = stats.t.ppf(0.5 + level / 2, x.size - 1) * x.std(ddof=1) / np.sqrt(x.size)
    return m, m - h, m + h


def _over_seeds(n_seeds, n_jobs, **call):
    """simulate(**call, seed=s) for each seed, in order; n_jobs > 1 uses worker processes."""
    if n_jobs == 1:
        return [simulate(seed=s, **call) for s in range(n_seeds)]
    from joblib import Parallel, delayed
    return Parallel(n_jobs=n_jobs)(delayed(simulate)(seed=s, **call) for s in range(n_seeds))


def decomposition(n_seeds: int = 30, sigma: float = 0.5, variants=VARIANTS,
                  params: LightingParams = LightingParams(), n_jobs: int = 1, **kw):
    """Returns (table, totals). Gains are paired by seed against the adaptive controller."""
    p19 = kw.pop("p19", None) or p_anthesis_19()
    base = np.array([r[0] for r in _over_seeds(n_seeds, n_jobs, sigma=sigma, params=params, p19=p19, **kw)])
    orc = np.array([r[0] for r in _over_seeds(n_seeds, n_jobs, oracle=True, params=params, p19=p19, **kw)])
    evpi = base - orc
    rows = []
    for label, know in variants:
        runs = _over_seeds(n_seeds, n_jobs, know=know, sigma=sigma, params=params, p19=p19, **kw)
        npc = np.array([r[0] for r in runs])
        gain = base - npc
        m, lo, hi = _t_interval(gain)
        rows.append(dict(knows=label, npc=npc.mean(), gain=m, gain_lo=lo, gain_hi=hi,
                         pct_of_EVPI=100 * gain.mean() / evpi.mean(), cycles=np.mean([r[1] for r in runs])))
    m, lo, hi = _t_interval(evpi)
    totals = dict(adaptive=base.mean(), oracle=orc.mean(), evpi=m, evpi_lo=lo, evpi_hi=hi,
                  evpi_pct_of_adaptive=100 * m / base.mean())
    return pd.DataFrame(rows), totals


P_DETECT_SWEEP = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5)
P_FALSE_SWEEP = (0.0, 0.1)


def readiness_noise_sweep(n_seeds: int = 30, sigma: float = 0.5, p_detects=P_DETECT_SWEEP,
                          p_falses=P_FALSE_SWEEP, params: LightingParams = LightingParams(),
                          n_jobs: int = 1, **kw):
    """Readiness variant with imperfect observation. Gains are paired by seed against the
    adaptive controller; shares are of the total EVPI (adaptive minus oracle)."""
    p19 = kw.pop("p19", None) or p_anthesis_19()
    base = np.array([r[0] for r in _over_seeds(n_seeds, n_jobs, sigma=sigma, params=params, p19=p19, **kw)])
    orc = np.array([r[0] for r in _over_seeds(n_seeds, n_jobs, oracle=True, params=params, p19=p19, **kw)])
    evpi = (base - orc).mean()
    rows = []
    for pf in p_falses:
        for pd_ in p_detects:
            runs = _over_seeds(n_seeds, n_jobs, know=("STATE",), sigma=sigma, params=params, p19=p19,
                               p_detect=pd_, p_false=pf, **kw)
            npc = np.array([r[0] for r in runs])
            m, lo, hi = _t_interval(base - npc)
            rows.append(dict(p_detect=pd_, p_false=pf, npc=npc.mean(), gain=m, gain_lo=lo, gain_hi=hi,
                             pct_of_EVPI=100 * m / evpi, pct_lo=100 * lo / evpi, pct_hi=100 * hi / evpi,
                             cycles=np.mean([r[1] for r in runs]), evpi_total=evpi))
    return pd.DataFrame(rows)
