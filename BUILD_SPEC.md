# Build spec: `pitaya-flowering`

Hand this file to Claude Code together with the two data files. It is written to be
executed, not read for inspiration. **Every number in section 8 is a real result already
computed from this data — treat them as acceptance tests. If your build does not
reproduce them, your build is wrong, not the spec.**

---

## 0. Prompt to paste into Claude Code

> Read `BUILD_SPEC.md` in this folder and build the project exactly as specified.
> Put `pitaya_phenology.xlsx` and `nasa_power_daily.csv` in `data/raw/`.
> Work module by module: write the module, write its tests, run `pytest`, then move on.
> When everything passes, run `make all` and check every value in section 8 of the spec
> against the generated files in `results/`. Report any that do not match rather than
> adjusting the test to fit.

---

## 1. What this project is

A forecasting benchmark and lighting-controller simulation for pitaya (*Hylocereus
undatus*) flower-bud development. It answers three questions:

1. How accurately can bud development be forecast, measured without leakage?
2. How much forecast accuracy does a supplemental-lighting controller actually need?
3. Which component of an adaptive controller produces the saving?

The headline findings the code must reproduce: no model beats a growth-curve baseline;
a reported 98.4% stage accuracy is a calendar lookup; and almost all achievable lamp
saving comes from one state-triggered rule, not from a forecast.

## 2. Data

**`data/raw/pitaya_phenology.xlsx`** — Vargas, Y. (2025), *Phenological and fruit quality
evaluation of red pitahaya (Hylocereus undatus)*, Mendeley Data V1,
DOI 10.17632/b5wjz4s77j.1, CC BY 4.0. Site: La Joya de los Sachas, Orellana, Ecuador.

- Sheet 0 "Phenology Phase 5": 3,012 rows. Columns `State, Phenology, Days, Treatment,
  Replication, Description, Branch Number, Number of Shoots, Diameter, Length`.
  `Days` is days after bud emergence (0,2,5,7,10,12,14,16,19,21), **not a calendar date**.
  `State` is extended BBCH, 510 to 519. Treatments 1/2/3 are jobo live stake,
  *Erythrina* live stake, concrete stake. 3 replications → 9 groups.
- Sheet 1 "Phenology Phases 7 and 8": 95 rows of harvest fruit quality. Load it, do not
  model it.

**`data/raw/nasa_power_daily.csv`** — NASA POWER daily, point 0.28 S / 76.89 W,
2023-01-01 to 2024-12-21. **14 header lines to skip.** `-999` means missing.
Columns `YEAR, DOY, T2M, T2M_MIN, T2M_MAX, RH2M, ALLSKY_SFC_SW_DWN, PRECTOTCORR`.

> Weather **cannot** be joined to bud records: the phenology sheet has no calendar dates.
> Weather is only the simulator's forcing. Never use it as a predictor. Never pair it with
> bud observations from any other location.

## 3. Repo layout

```
pitaya-flowering/
├── README.md  Makefile  requirements.txt  pyproject.toml  .gitignore
├── data/raw/{pitaya_phenology.xlsx,nasa_power_daily.csv}
├── src/pitaya/
│   ├── config.py      paths, seeds, LightingParams dataclass
│   ├── data.py        loading and reshaping
│   ├── weather.py     NASA POWER loading
│   ├── growth.py      exponential + Gompertz fits
│   ├── features.py    feature sets for each task
│   ├── models.py      model zoo, residual hybrids, ensembles
│   ├── evaluation.py  leave-one-group-out, bootstrap CIs, paired tests
│   ├── forecast.py    deployable inference API
│   ├── controller.py  the six lighting policies
│   ├── simulator.py   Monte Carlo orchard
│   └── plots.py       figures
├── scripts/   run_growth.py run_benchmark.py run_ablations.py run_simulation.py make_figures.py
├── tests/     test_data.py test_weather.py test_growth.py test_evaluation.py
│              test_controller.py test_simulator.py test_forecast.py
└── results/   (generated; git-ignored except .gitkeep)
```

`requirements.txt`: `pandas numpy scipy scikit-learn xgboost matplotlib openpyxl pytest`.
No GPU, no deep learning. Python 3.11+.

## 4. Module contracts

### `config.py`
Frozen dataclass `LightingParams` holding every simulator constant, with provenance in a
comment on each field — `data`, `literature` (plus `[VERIFY]`) or `assumed`:

| field | value | provenance |
|---|---|---|
| `induction_mean` | 32.0 | literature, 28–35 d (Jiang 2020) **[VERIFY]** |
| `induction_sd` | 4.0 | assumed |
| `rest_min`, `rest_max` | 25.0, 45.0 | assumed |
| `gate_c` | 18.0 | literature, no flowering below 27/17 °C (Chu & Chang 2020, Sci. Hortic. 271:109479) **[VERIFY — most load-bearing assumption in the project]** |
| `lamp_watts`, `lamp_hours` | 15.0, 5.0 | literature (Wang et al. 2024) **[VERIFY]** |
| `forecast_temp_sd` | 1.0 | assumed |
| `anthesis_constant` | 20.0 | data, mean of the observed 19–21 d window |
| `rest_constant` | 35.0 | assumed, controller's working estimate |
| `n_plots`, `n_nights`, `max_cycles` | 200, 300, 10 | assumed |
| `temp_offset_c` | 0.0 | counterfactual shift |

Property `kwh_per_lit_night = lamp_watts * lamp_hours / 1000`. `SEED = 0`, `N_BOOTSTRAP = 4000`.

### `data.py`
- `load_phenology()` → rename columns to snake_case; add `group = treatment*10 + replication`.
- `load_fruit_quality()` → sheet 1.
- `group_series(df)` → one row per (group, day): mean length, mean diameter, count, modal stage. **80 rows.**
- `lag_samples(gs)` → for each group, from index 2 onward, a row with `day` (previous obs day),
  `next_day`, `gap`, `length_t`, `length_t1`, `delta`, `diameter_t`, `n_t`, `index`,
  `treatment`, `stage_t`, target `y` (next mean length) and `y_stage`. **62 rows.**
- `tracked_buds(df)` → keep only (group, branch, shoot, day) keys that occur exactly once.
  Non-unique keys mean bud identity is unreliable; this is why day 7 cannot pair with days 0–5.
- `early_pairs(df, inputs=(0,2,5), target=14)` → pivot to one row per bud with
  `L0,L2,L5,D0,D2,D5`, target `y`, plus `treatment`. **138 rows for target 14, 106 for target 19.**
- `stage_by_day(df)` → crosstab of day against stage.
- `anthesis_fraction(df, day=19, anthesis_stage=519)` → **0.374**.

### `weather.py`
- `load_weather()` → skip 14 rows, replace -999 with NaN, build a `date` column, rename to
  `t_mean, t_min, t_max, rh, srad, precip`.
- `night_temperature(offset_c=0.0)` → `t_min` as a float array; raise if any NaN.
- `gate_summary(t_min, gate_c)` → dict with n, mean, sd, min, max, nights below gate,
  fraction below, lag-1 autocorrelation.

### `growth.py`
- `fit_exponential(df, treatment, n_boot=600, seed=0)` → fit `ln(L) = intercept + rate*t`
  by `np.polyfit` on rows with `length > 0`. R² computed **on the original scale**, not the
  log scale. Bootstrap the rate by resampling the 9 groups with replacement, 600 draws,
  2.5/97.5 percentiles. Return a frozen dataclass with a `doubling_days` property and a
  `predict(day)` method.
- `fit_gompertz(df, treatment, asymptote_max=2000.0)` → `curve_fit` of
  `A*exp(-b*exp(-k*t))`, bounds `([250,0.5,0.01],[2000,50,1.0])`. Return a flag
  `asymptote_at_bound`, which **must be True for all three treatments** — buds have not
  saturated by day 21, so the asymptote is not identifiable.
- `fit_all(df)` → tidy DataFrame. `rates_overlap(fits)` → True when `max(lo) <= min(hi)`.

### `features.py`
Named feature sets so ablations are explicit, not ad hoc:
- `TASK1_FULL = [day, next_day, gap, length_t, length_t1, delta, diameter_t, n_t, index, treatment]`
- `TASK1_LATEST = [day, next_day, gap, length_t, diameter_t, n_t, treatment]` (no history)
- `TASK1_NO_CLOCK = [length_t, length_t1, delta, diameter_t, n_t, treatment]`
- `TASK2_FULL = [L0,L2,L5,D0,D2,D5,treatment]`, `TASK2_LATEST = [L5,D5,treatment]`
- `TASK3 = TASK1_FULL + [stage_t]`

### `models.py`
All estimators scikit-learn compatible, hyperparameters **fixed in advance, never tuned on
test folds**.

- `baselines`: `persistence` (next = current), `curve_lookup` (training-group mean length at
  `next_day`), `curve_ratio` (`length_t * mean_y[next_day] / mean_length_t[day]`, the
  reference model), `population_mean`, `stage_by_day_lookup` (modal training stage at `next_day`,
  falling back to `stage_t`).
- `regression_zoo()` → dict of Ridge(1.0), Lasso(0.05), ElasticNet(0.05, l1_ratio=0.5),
  KNN(5), SVR(C=100), GaussianProcess(RBF + WhiteKernel, normalize_y),
  RandomForest(300, min_samples_leaf=2), ExtraTrees(300, min_samples_leaf=2),
  GradientBoosting(200, depth 2, lr 0.05), HistGradientBoosting(depth 3, lr 0.05, 150 iters),
  XGBRegressor(200, depth 3, lr 0.05), MLP(32,16). **Scale features for every distance- or
  gradient-based model** (`make_pipeline(StandardScaler(), …)`), and wrap the MLP in
  `TransformedTargetRegressor(transformer=StandardScaler())` — without a scaled target it diverges.
- `CurveResidual(base, model, base_cols)` — a hybrid: fit `base` on `base_cols`, fit `model`
  on the residual, predict the sum. Implement as a proper `BaseEstimator, RegressorMixin`.
- Ensembles: `StackingRegressor` whose `cv` is **`GroupKFold` over the training groups**, never
  plain KFold — otherwise the meta-learner trains on in-fold base predictions and leaks.
  Also a `VotingRegressor(RF, ExtraTrees, XGB)`.
- Classifier zoo: LogisticRegression, KNN(3), SVC(10), RandomForest(300), ExtraTrees(300),
  GradientBoosting, MLP(32,16), plus soft Voting and Stacking of (RF, XGB, LogReg).
  XGBoost needs `LabelEncoder` on the BBCH codes.

### `evaluation.py`
- `leave_one_group_out(X, y, groups, make_model)` → out-of-fold predictions, one fold per group.
- `group_bootstrap_ci(y, pred, groups, n=4000, seed=0)` → compute MAE **within each group
  first**, then resample the 9 group means with replacement. Returns mean, lo, hi.
  Resampling rows instead of groups understates the interval; do it this way.
- `paired_group_bootstrap(y, pred_a, pred_b, groups, …)` → the same on the per-group MAE
  difference. A model only "beats" the reference when the whole interval is below zero.
- `summarize(preds_by_model, y, groups, reference)` → tidy DataFrame with MAE, CI, RMSE, R²,
  and the paired difference against the reference.
- `classification_metrics(y_true, y_pred)` → accuracy, macro-F1, confusion matrix, error count.

### `forecast.py` — the deployable piece
```python
class BudForecaster:
    """Time-to-anthesis from one caliper reading."""
    def fit(self, df) -> "BudForecaster": ...      # stores the empirical mean length by (treatment, day)
    def implied_day(self, treatment, length_mm) -> float: ...   # linear interpolation, clamped to [0, 21]
    def predict(self, treatment, length_mm) -> dict: ...
        # {implied_day, bbch_stage, days_to_anthesis, days_to_anthesis_lo, days_to_anthesis_hi}
```
Invert the **empirical curve**, not the exponential equation: the exponential overestimates
the last two days (it predicts ~495 mm at day 21 against ~315 observed), and the empirical
curve is also what wins the benchmark. Anthesis window is day 19 to 21, point estimate 20.

### `controller.py`
Six policies, each a function `(night_index, plot_state, night_temp, forecast_temp, params) -> bool`:

| policy | rule |
|---|---|
| `fixed_continuous` | lamps on every night |
| `fixed_40_20` | on when `night % 60 < 40` |
| `rule_based` | lamps off from the night after bud emergence is observed; restart at `emergence + 1 + 20 + 35`; no temperature gate |
| `adaptive_no_forecast` | as `rule_based`, plus skip nights whose **forecast** temperature is below the gate |
| `adaptive_forecast` | as `adaptive_no_forecast`, but the restart uses a per-plot anthesis forecast, `true_A + N(0, sigma)` |
| `oracle` | lights only nights that are both `ready` and at or above the gate; the upper bound |

### `simulator.py` — read this carefully, it is the subtle part

State machine per plot: `READY(0) → BUD(1) → REST(2) → READY`.

```
for each night n:
    ready = state == READY
    on    = policy decides
    progress = ready and on and (true_night_temp >= gate)      # true temp, not forecast
    lamp_nights += on;  wasted += on and not progress
    if progress: induction_count += 1
    if ready and induction_count >= required_induction:
        state = BUD; bud_age = 0; emergence_night = n; induction_count = 0; continue
    if state == BUD:
        bud_age += 1
        if bud_age >= A: cycles += 1; state = REST; rest_elapsed = 0; cycle_index += 1; continue
    if state == REST:
        rest_elapsed += 1
        if rest_elapsed >= rest_duration: state = READY
```

Non-negotiable details:
- **Common random numbers.** Pre-generate per-plot arrays of `required_induction`, `A`,
  `rest_duration` and the forecast noise `eps` for up to `max_cycles`, seeded on
  `(seed, plot)` only — never on the policy. Weather start offset seeds on `seed` only.
  Every policy must see identical weather and identical plants, or the comparison is noise.
- **Per-cycle draws:** `required_induction = max(5, N(induction_mean, induction_sd))`;
  `A = 19` with probability 0.374 (from the data) else 20 or 21 with equal probability;
  `rest_duration ~ U(rest_min, rest_max)`.
- **Staggered start:** every plot begins in REST with `rest_elapsed = U(0,1) * rest_duration`,
  so plots are not synchronised.
- **Weather:** each orchard starts at a random day in the 721-day record and wraps around it.
  Forecast temperature is `true + N(0, forecast_temp_sd)`.
- **Emergence is observed with one night of lag** (`emergence_night < n`), as in the field.
- Outputs per run: `lamp_nights_per_cycle` (the primary metric), `cycles_per_plot`,
  `wasted_fraction`, `kwh_per_cycle`, `fraction_nights_below_gate`.
- `run_policies(params, sigma, n_seeds)` → DataFrame with mean and 95% t-interval across seeds.
  State clearly in the README that these intervals describe **simulation variability only**,
  not real-world uncertainty: every orchard draws from the same two-year weather record.
- `site_counterfactual(offsets=(0,-1,-2,-3,-4,-5,-6))` → rerun across shifted weather.
  **Flag rows where `cycles_per_plot < 1.0` as not interpretable** — at −5 °C and below almost
  no cycle completes and lamp-nights-per-cycle explodes.

### `plots.py`
Six figures to `results/figures/`: growth curves (linear and log panels), a forest plot of the
benchmark, early-forecast observed-vs-predicted with residuals, the stage confusion matrix,
the site weather with the gate line plus the counterfactual curve, and the policy comparison
with the forecast-error sweep. Theme-neutral, readable in print, every axis labelled with units.

## 5. Scripts

Each writes CSV to `results/` and prints a short summary. `make all` runs them in order:
`run_growth.py`, `run_benchmark.py`, `run_ablations.py`, `run_simulation.py`, `make_figures.py`.

## 6. Tests — write these, they are the demo

`pytest` must pass. Minimum coverage:

- **`test_data.py`** — 3,012 rows; 9 groups; `group_series` gives 80 rows; `lag_samples` gives
  62; `early_pairs` gives 138 and 106; `anthesis_fraction == 0.374` to 3 dp; every sampling day
  maps to exactly one stage **except day 19**, which carries both 518 and 519.
- **`test_weather.py`** — 721 rows, no NaN, mean 21.82 ± 0.01, exactly 2 nights below 18 °C.
- **`test_growth.py`** — all three rates in [0.20, 0.21]; `rates_overlap()` is True;
  `asymptote_at_bound` is True for all three; doubling time in [3.3, 3.45].
- **`test_evaluation.py`** — leave-one-group-out never puts a group in both train and test;
  a perfect prediction gives MAE 0 with a zero-width interval; the group bootstrap is wider
  than a naive row bootstrap on the same data.
- **`test_controller.py`** — `oracle` never lights a night below the gate;
  `fixed_continuous` lights every night; `rule_based` stops lighting within 2 nights of emergence.
- **`test_simulator.py`** — same seed gives identical output (reproducibility); two policies run
  on the same seed see identical plant parameters (common random numbers); `oracle` has zero
  wasted lamp-nights; `oracle` has the lowest lamp-nights-per-cycle of all six policies.
- **`test_forecast.py`** — `implied_day` is monotonic in length; a day-14 mean length returns
  an implied day near 14; `days_to_anthesis` is 0 at day 21 and about 20 at day 0.

## 7. README

Cover: the question, the data with its licence and DOI, how to install and run, the findings
from section 8, and a **Limitations** section carrying these points verbatim — the lighting
study is a simulation; the gate is unverified and load-bearing; weather cannot be joined to
bud records; one site, 9 groups, 3 replicates; intervals are simulation variability only.

## 8. Acceptance criteria — the numbers your build must reproduce

**Growth model**

| treatment | rate /day | 95% CI | doubling d | R² |
|---|---|---|---|---|
| Jobo | 0.2073 | 0.1986–0.2134 | 3.34 | 0.921 |
| Erythrina | 0.2098 | 0.2013–0.2145 | 3.30 | 0.938 |
| Concrete | 0.2023 | 0.1947–0.2059 | 3.43 | 0.897 |

Intervals overlap. Gompertz asymptote pinned at the 2000 bound for all three.

**Benchmark, Task 1 (next length, n=62, MAE mm, leave-one-group-out)**

| model | MAE | note |
|---|---|---|
| Hybrid curve-ratio + XGB residual | 2.49 | best overall, CI of the difference includes 0 |
| ExtraTrees | 2.57 | |
| Voting (RF, ET, XGB) | 2.58 | |
| Stacking (RF, XGB, SVR, GP) | 2.71 | |
| **curve_ratio (no ML)** | **2.82** | reference |
| RandomForest | 3.11 | |
| curve_lookup | 3.26 | |
| Ridge / Lasso / ElasticNet | 14.1–15.5 | linear fails on exponential growth |
| persistence | 42.42 | |

**No paired difference against `curve_ratio` excludes zero.** That is the finding.

**Task 2** — day 14 (n=138): linear on early lengths 6.65 mm, R² 0.37; population mean 9.17.
Day 19 (n=106): ExtraTrees 20.85; population mean 25.22.

**Task 3** — five models and the stage-by-day lookup all reach **98.39%** (61/62), macro-F1
97.50%. Persistence 20.97%. The single error is at day 19.

**Ablations**

| | latest only | with history | difference (95% CI) |
|---|---|---|---|
| Task 1, RandomForest | 2.70 | 2.98 | +0.29 (+0.02, +0.64) |
| Task 2 day 14, Linear | 6.29 | 6.89 | +0.60 (+0.18, +1.15) |

History does not help, and twice measurably hurts.

| split scheme | Task 1 MAE | Task 2 MAE | Task 3 accuracy |
|---|---|---|---|
| random 9-fold | 3.53 | 7.25 | 98.39% |
| grouped LOGO | 2.99 | 6.97 | 98.39% |

The inflated accuracy is **not** a split artifact. It is structural.

**Weather** — 721 nights, mean minimum 21.82 °C (SD 1.23), range 17.30–25.07,
lag-1 autocorrelation 0.703, **2 nights below 18 °C (0.3%)**.

**Simulation under observed weather** (30 seeds, mean lamp-nights per cycle)

| policy | lamp-nights/cycle | cycles/plot |
|---|---|---|
| fixed_continuous | 99.4 | 3.02 |
| fixed_40_20 | 71.3 | 2.81 |
| rule_based | 45.3 | 3.00 |
| adaptive_no_forecast | 44.9 | 3.00 |
| adaptive_forecast (σ=0.5) | 44.6 | 3.00 |
| oracle | 38.0 | 3.02 |

Savings for adaptive_forecast: **55.2%** vs continuous, **37.5%** vs 40/20, **1.6%** vs
rule_based. Gap to oracle +17.2%.

**Forecast-error sweep** — σ from 0 to 10 days moves lamp-nights per cycle from 44.98 to
45.53, under 2%. Against the no-forecast controller (44.93) the difference is +0.05 nights at
σ=0 and +0.59 at σ=10. **The forecast contributes essentially nothing.**

**Site counterfactual** — gate benefit over rule_based: 1.5% at 21.8 °C, 3.9% at 20.8,
8.9% at 19.8, 16.5% at 18.8, 43.1% at 17.8. Rows below 17 °C are degenerate.

## 8a. Extension: imperfect readiness observation (`pitaya.evpi`), written before the run

Added 2026-12-02. The expected shape below was written before the sweep was run and must not be
edited to match its output; differences are reported in `VERIFICATION.md`.

**Design.** The readiness variant (`know=("STATE",)`) gets an imperfect observer. Each night,
each plot is seen as ready with probability `p_detect` if it is truly ready, and with probability
`p_false` if it is not (budding or resting). The controller lights a plot only if it is seen as
ready and the forecast night temperature passes the gate. Sweep `p_detect` over 1.0, 0.9, 0.8,
0.7, 0.6, 0.5, with `p_false` set to 0.0 and to 0.1. Use the primary 18 °C night gate, 30 seeds,
σ = 0.5, and the same plants, weather and forecasts as the existing decomposition. Observation
noise comes from its own random stream, one uniform draw per plot per night shared across every
setting, so plants, weather and forecasts stay common and the settings are coupled. Report the
share of total EVPI recovered (6.51 lamp-nights per cycle, from the night-gate decomposition), and
also cycles per plot, in `results/evpi_readiness_noise.csv`.

**Expected shape.**

1. `p_detect = 1.0, p_false = 0.0` reproduces the perfect-readiness row exactly: 101.8% of EVPI.
2. **Missed detections cost flowering, not lamp-nights.** With `p_false = 0`, every lit night
   still falls on a ready plot, so lamp-nights per completed cycle stay close to the induction
   requirement (about 32). The share recovered should fall only slowly as `p_detect` drops, and
   remain above roughly 75% at `p_detect = 0.5`. The decline comes from plots part-way through
   induction when the 300-night run ends, which carry lamp-nights but no cycle. Cycles per plot
   should fall clearly, because the ready phase stretches to about 32 / `p_detect` nights: from
   about 3.0 at `p_detect = 1.0` towards roughly 2.2 at `p_detect = 0.5`.
3. **False positives destroy the value.** A plot spends about 55 nights per cycle budding or
   resting. At `p_false = 0.1` it is lit on about 5.5 of those, close to the whole 6.5-lamp-night
   EVPI. The share recovered should fall to roughly 10–25% at `p_detect = 1.0`, and stay in that
   region, declining slightly, as `p_detect` falls.
4. Implication if the shape holds: a readiness signal is worth having only if it is highly
   specific. Sensitivity matters much less for lamp use, although it costs flowering cycles.

## 8b. Extension: steady-state accounting, written before the run

Added 2026-12-02. The expected shape below was written before any steady-state run and must not
be edited to match the output; differences are reported in `VERIFICATION.md`.

**Why.** Section 8's simulation values are lamp-nights per completed cycle over 300 nights,
about 3 cycles per plot. All plots start resting together, and plots still in induction or
budding at night 300 carry lamp-nights without a counted cycle. A diagnostic (8 seeds) showed
rule-based falling from 45.2 to 36.2 lamp-nights per cycle between 300 and 3,000 nights.

**Design.** 300 nights of warm-up that are simulated but not counted, then a 2,700-night
measured window (3,000 nights in all), `max_cycles = 60`, 30 seeds. Lamp-nights, wasted nights
and completed cycles are counted only inside the window. Plant parameters are drawn from one
random stream per quantity, so a plant's first cycles do not change when `max_cycles` or the
horizon changes. Everything else (weather windowing, forecasts, policies, gates, σ = 0.5) is
unchanged. The 300-night outputs stay as they are and remain the record against section 8.
Convergence check: a 1,200-night window (1,500 nights in all) must agree with the 2,700-night
window to within 0.3 lamp-nights per cycle for every policy.

**Expected shape.**

1. All lamp-nights per cycle fall relative to 300 nights; rule-based about 36, oracle about 33,
   continuous about 89.
2. Rule-based closes at least 92% of the continuous-to-oracle gap.
3. The forecast-driven controller saves under 1% over rule-based. The forecast-error sweep stays
   flat, within about 1 lamp-night per cycle from σ = 0 to σ = 10.
4. Night-gate counterfactual: the gate's saving still grows as the site cools and still costs
   cycles at the cold end; values shift but the shape holds.
5. Day/night 29/19 °C: the anthesis forecast still adds nothing.
6. EVPI, night gate: total about 3 lamp-nights per cycle; perfect readiness 95–100%, no longer
   above 100%; plant parameters under 15%.
7. Readiness noise: with `p_false = 0`, share recovered declines monotonically and stays above
   85% at `p_detect = 0.5`; with `p_false = 0.1`, share is negative at every `p_detect`.

## 9. Things that will go wrong if you are careless

1. Tuning hyperparameters on the test folds. Fix them in `models.py` and never touch them.
2. `StackingRegressor` with default `cv`. Pass `GroupKFold` over the training groups.
3. Bootstrapping rows instead of groups. The interval comes out far too narrow.
4. Seeding the simulator's plant parameters on the policy. Policies must share plants.
5. Letting the simulator use the *forecast* temperature to decide whether induction
   progresses. Only the gating decision sees the forecast; progress uses the true temperature.
6. An unscaled MLP target. It diverges and reports a nonsense MAE.
7. Treating `Days` as a calendar date and joining weather to it. It is days since emergence.
8. Reporting 98.39% as a result. It is a calendar lookup, and the point of the project is to
   say so.
