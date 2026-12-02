# Acceptance criteria: specified versus reproduced

`BUILD_SPEC.md` section 8 lists acceptance values. This file compares each one with the
build's output in `results/`. No acceptance value and no test was changed to fit a result.

**How to read the status column**

- **match**: equal when rounded to the precision the spec states.
- **differs**: not equal at that precision. The size of the gap is shown, and no tolerance was
  applied.
- **not in spec**: the build reports a value, but section 8 gives none. Such rows have no
  "Specified" entry and are not acceptance checks.

**Score, counted by table row:** 41 match, 27 differ, 8 not in spec. Some rows bundle
several values (for example, rate, CI, doubling time and R²). Most of the differences are in the second decimal place and
come from random-number streams (forests, XGBoost, simulator draws). The largest are in the
site counterfactual.

**Pooled MAE vs per-group MAE.** Unless stated otherwise, MAE is pooled over all rows. The
ablation rows match the spec only as the mean of per-group MAEs, which is also the quantity
the paired group bootstrap uses. Both are in `ablation_history.csv` and `ablation_split.csv`.

## Data integrity

| Check | Specified | Reproduced | |
|---|---|---|---|
| Phenology rows | 3,012 | 3,012 | match |
| Groups (treatment × replication) | 9 | 9 | match |
| Group-day series | 80 | 80 | match |
| Task 1 lag samples | 62 | 62 | match |
| Task 2 pairs, day 14 / day 19 | 138 / 106 | 138 / 106 | match |
| P(BBCH 519 at day 19) | 0.374 | 0.374 | match |
| Every day maps to one stage except day 19 (518 + 519) | yes | yes | match |

## Weather (NASA POWER, 0.28 S / 76.89 W)

| Check | Specified | Reproduced | |
|---|---|---|---|
| Nights | 721 | 721 | match |
| Mean night minimum (°C) | 21.82 | 21.820 | match |
| SD (°C) | 1.23 | 1.229 | match |
| Range (°C) | 17.30 – 25.07 | 17.30 – 25.07 | match |
| Nights below 18 °C | 2 (0.3%) | 2 (0.28%) | match |
| Lag-1 autocorrelation | 0.703 | 0.703 | match |

## Growth model (`growth_fits.csv`)

| Treatment | Rate | 95% CI | Doubling (d) | R² | |
|---|---|---|---|---|---|
| Jobo, specified | 0.2073 | 0.1986 – 0.2134 | 3.34 | 0.921 | |
| Jobo, reproduced | 0.2073 | 0.1986 – 0.2134 | 3.34 | 0.921 | match |
| Erythrina, specified | 0.2098 | 0.2013 – 0.2145 | 3.30 | 0.938 | |
| Erythrina, reproduced | 0.2098 | 0.2013 – 0.2145 | 3.30 | 0.938 | match |
| Concrete, specified | 0.2023 | 0.1947 – 0.2059 | 3.43 | 0.897 | |
| Concrete, reproduced | 0.2023 | 0.1947 – 0.2059 | 3.43 | 0.897 | match |

The rate intervals overlap (match). The Gompertz asymptote sits at the 2,000 mm bound for all
three treatments (match).

## Task 1: next mean bud length (n = 62, MAE mm, leave-one-group-out)

| Model | Specified | Reproduced | Paired diff vs curve_ratio (95% CI) | |
|---|---|---|---|---|
| Hybrid curve_ratio + XGB residual | 2.49 | 2.45 | −0.31 (−0.73, +0.10) | differs (−0.04) |
| ExtraTrees | 2.57 | 2.57 | −0.21 (−0.77, +0.34) | match |
| Voting (RF, ET, XGB) | 2.58 | 2.60 | −0.16 (−0.61, +0.29) | differs (+0.02) |
| Stacking (RF, XGB, SVR, GP) | 2.71 | 2.70 | −0.07 (−0.42, +0.28) | differs (−0.01) |
| **curve_ratio (reference, no ML)** | **2.82** | **2.82** | — | match |
| XGBoost | — | 2.93 | +0.20 (−0.32, +0.74) | not in spec |
| GradientBoosting | — | 3.05 | +0.29 (−0.11, +0.78) | not in spec |
| RandomForest | 3.11 | 3.09 | +0.31 (−0.25, +0.87) | differs (−0.02) |
| curve_lookup | 3.26 | 3.26 | +0.49 (−0.31, +1.37) | match |
| GaussianProcess | — | 4.94 | +2.26 (+0.47, +4.47) | not in spec |
| SVR | — | 7.30 | +4.55 (+3.19, +5.82) | not in spec |
| KNN | — | 9.46 | +6.55 (+4.43, +8.49) | not in spec |
| MLP | — | 11.29 | +8.29 (+5.87, +10.70) | not in spec |
| Lasso / Ridge / ElasticNet | 14.1 – 15.5 | 14.15 / 15.35 / 15.49 | all > +9.5 | match |
| HistGradientBoosting | — | 23.80 | +21.01 (+17.65, +24.44) | not in spec |
| persistence | 42.42 | 42.42 | +39.96 (+37.57, +42.29) | match |
| population_mean | — | 83.88 | +80.75 (+76.36, +85.10) | not in spec |

There are 18 models besides the reference, and **no paired interval lies entirely below zero**
(`beats_ref` is False for all 18 in `benchmark_task1.csv`). That is the spec's central claim,
and it holds. The opposite does not hold: ten models are significantly *worse* than
curve_ratio, with intervals entirely above zero. GaussianProcess, SVR, KNN, MLP, Lasso, Ridge,
ElasticNet, HistGradientBoosting, persistence and population_mean.

## Task 2: early bud forecasting (`benchmark_task2.csv`)

| Target | Model | Specified | Reproduced | R² | |
|---|---|---|---|---|---|
| Day 14 (n = 138) | Linear on L0, L2, L5 | 6.65, R² 0.37 | 6.65 | 0.37 | match |
| Day 14 | population_mean | 9.17 | 9.17 | −0.02 | match |
| Day 19 (n = 106) | ExtraTrees | 20.85 | 20.85 | 0.20 | match |
| Day 19 | population_mean | 25.22 | 25.22 | −0.01 | match |

Not in spec: at day 14, 14 of the 15 non-reference models beat the population mean (paired
interval entirely below zero). At day 19 only three do: GaussianProcess, linear on L0/L2/L5,
and SVR. ExtraTrees has the lowest day-19 MAE but is not among them; its interval is −6.89 to
+0.89. Predictive signal decays sharply with horizon.

## Task 3: next BBCH stage (n = 62, `benchmark_task3.csv`)

| Check | Specified | Reproduced | |
|---|---|---|---|
| Top accuracy | 98.39% (61/62) | 98.39% (61/62) | match |
| Macro-F1 at top accuracy | 97.50% | 97.50% | match |
| Models at 98.39%, besides the lookup | five | six: ExtraTrees, RandomForest, SVC, XGBoost, Stacking, Voting | differs |
| stage_by_day_lookup at 98.39% | yes | yes | match |
| Persistence accuracy | 20.97% | 20.97% | match |
| Single error at day 19 | yes | yes | match |

Not in spec: MLP 96.77% (2 errors); LogisticRegression, KNN and GradientBoosting 95.16%
(3 errors each, macro-F1 92.8–95.0%).

### Why: stage is a function of the sampling day

| Day | 0 | 2 | 5 | 7 | 10 | 12 | 14 | 16 | 19 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|
| BBCH 510 | 209 | | | | | | | | | |
| 511 | | 210 | | | | | | | | |
| 513 | | | 210 | | | | | | | |
| 514 | | | | 666 | | | | | | |
| 515 | | | | | 3 | 447 | 448 | | | |
| 517 | | | | | | | | 449 | | |
| 518 | | | | | | | | | 209 | |
| 519 | | | | | | | | | 125 | 36 |

Day 19 is the only sampling day with two stages, and it is the only day any model gets wrong.
The 98.39% measures the sampling protocol, not biological prediction.

## Ablations (`ablation_history.csv`, `ablation_split.csv`)

**History**, as the mean of per-group MAE, with the paired difference (history − latest):

| Row | Specified | Reproduced | |
|---|---|---|---|
| Task 1 RF, latest only | 2.70 | 2.70 | match |
| Task 1 RF, with history | 2.98 | 2.95 | differs (−0.03) |
| Task 1 RF, difference | +0.29 (+0.02, +0.64) | +0.25 (+0.03, +0.55) | differs |
| Task 2 day 14 Linear, latest only | 6.29 | 6.29 | match |
| Task 2 day 14 Linear, with history | 6.89 | 6.89 | match |
| Task 2 day 14 Linear, difference | +0.60 (+0.18, +1.15) | +0.60 (+0.17, +1.14) | differs (CI bounds by 0.01) |

Both history intervals lie entirely above zero, as the spec says: history measurably hurts. In
Task 1, "with history" is read as `TASK1_LATEST + [length_t1, delta]`. The spec does not
define it, and `TASK1_FULL` gives 3.09, which cannot produce 2.98. Pooled MAEs differ: 2.71 /
2.96 and 6.54 / 6.86.

**Split scheme.** RF on Task 1 (latest + history), RF on Task 2 day 14, and an RF classifier
on Task 3:

| Row | Specified | Reproduced, pooled | Reproduced, per-group mean | |
|---|---|---|---|---|
| Task 1, random 9-fold | 3.53 | 3.55 | 3.51 | differs (both by 0.02) |
| Task 1, grouped LOGO | 2.99 | 2.96 | 2.95 | differs |
| Task 2, random 9-fold | 7.25 | 7.25 | 7.13 | match (pooled) |
| Task 2, grouped LOGO | 6.97 | 7.14 | 7.01 | differs (+0.04 at best) |
| Task 3 accuracy, both schemes | 98.39% | 98.39% | — | match |

The spec does not name the models for this table; the choice above is an inference. Equal
Task 3 accuracy under both schemes reproduces the spec's point that the inflation is
structural, not a split artifact.

## Simulation (30 seeds, σ = 0.5 d, `simulation_policies.csv`)

| Policy | Lamp-nights/cycle, specified | Reproduced | Cycles/plot, specified | Reproduced | |
|---|---|---|---|---|---|
| fixed_continuous | 99.4 | 99.55 | 3.02 | 3.01 | differs (+0.15; −0.01) |
| fixed_40_20 | 71.3 | 71.31 | 2.81 | 2.81 | match |
| rule_based | 45.3 | 45.28 | 3.00 | 3.00 | match |
| adaptive_no_forecast | 44.9 | 44.88 | 3.00 | 3.00 | match |
| adaptive_forecast | 44.6 | 44.51 | 3.00 | 3.00 | differs (−0.09) |
| oracle | 38.0 | 38.10 | 3.02 | 3.01 | differs (+0.10; −0.01) |

| Saving (adaptive_forecast) | Specified | Reproduced | |
|---|---|---|---|
| vs fixed_continuous | 55.2% | 55.3% | differs (+0.1) |
| vs fixed_40_20 | 37.5% | 37.6% | differs (+0.1) |
| vs rule_based | 1.6% | 1.7% | differs (+0.1) |
| Gap to oracle | +17.2% | +16.8% | differs (−0.4) |

**Forecast-error sweep** (`simulation_sweep.csv`):

| Row | Specified | Reproduced | |
|---|---|---|---|
| σ = 0 | 44.98 | 44.93 | differs (−0.05) |
| σ = 10 | 45.53 | 45.48 | differs (−0.05) |
| No-forecast reference | 44.93 | 44.88 | differs (−0.05) |
| Difference at σ = 0 | +0.05 | +0.05 | match |
| Difference at σ = 10 | +0.59 | +0.60 | differs (+0.01) |
| Change over σ 0 → 10 under 2% | yes | 1.2% | match |

Not in spec: σ = 0.5 (44.51) beats a perfect forecast (σ = 0, 44.93). Positive noise delays the
integer restart night by one, which saves lamp-nights. This is a rounding effect, not forecast
skill. The 1.7% saving over rule_based therefore mostly reflects it, not the forecast.

## Site counterfactual (`simulation_counterfactual_summary.csv`)

Gate benefit is the lamp-night saving over rule_based (30 seeds, ratio of pooled means):

| Mean t_min | Specified | adaptive_forecast | adaptive_no_forecast | 30-seed 95% CI (per-seed mean) | |
|---|---|---|---|---|---|
| 21.8 °C | 1.5% | 1.70% | 0.88% | ± 0.26 | differs |
| 20.8 °C | 3.9% | 4.54% | 3.82% | ± 0.75 | differs |
| 19.8 °C | 8.9% | 8.75% | 8.40% | ± 1.24 | differs |
| 18.8 °C | 16.5% | 18.66% | 18.36% | ± 3.5 | differs |
| 17.8 °C | 43.1% | 46.71% | 46.65% | ± 5.6 | differs |
| Rows below 17 °C degenerate | yes | flagged (< 1 cycle/plot) | flagged | — | match |

Neither policy reproduces all five spec values. The spec does not say which policy it used,
or how many seeds; the earlier claim here that it used "8 to 12 seeds" has no source and is
withdrawn. At 18.8 °C and 17.8 °C, the Monte Carlo interval at 30 seeds is ±3.5 and ±5.6
points, and 8-seed subsets range from 14.5 to 23.2% and from 33.2 to 53.0%. So the cold-end
gaps are within simulation noise. The estimator also matters there: averaging per-seed
percentages instead of pooling gives 17.6% and 42.0% (adaptive_forecast).

Not in spec: at 18.8 °C and 17.8 °C the gated controller completes 15% and 22% fewer cycles
than rule_based (2.53 → 2.15 and 1.68 → 1.31 cycles/plot). Read the saving together with the
cycle loss.

## The 18 °C gate

`gate_c = 18.0` cites Chu & Chang (2020), *Sci. Hortic.* 271:109479 (same species as the
data, *H. undatus*). The thresholds below are stated in the abstract and highlights, which is
enough to cite them. The full text was not read (publisher access refused); read it for the
treatment duration and the stage definitions.

- **Threshold value.** The abstract gives 29/19 °C (day/night) as the possible minimum for
  floral bud emergence and 32/22 °C as optimal; the highlights report that regimes below
  27/17 °C block emergence. The requirement is a day/night pair. 18 °C is a midpoint of the two
  night values, not a reported threshold, and the build ignores the day value.
- **Day and night halves at this site** (NASA POWER T2M_MIN / T2M_MAX, 721 days). Nights
  ≥ 19 °C: 714 (99.0%). Days ≥ 29 °C: 307 (42.6%). Both: 307 (42.6%). At 27/17 °C: nights 100%,
  days 80.2%. The mean daily maximum (28.77 °C) is 0.23 °C below the 29 °C day value.
- **Day/night sensitivity analysis** (not in spec; `scripts/run_day_gate.py`,
  `simulation_day_gate*.csv`). The night gate stays primary; the day/night pair is a
  sensitivity analysis because the source tested a sustained nine-week regime rather than a
  per-night rule, because the 29 °C value sits on the site's mean daily maximum (a ±1 °C shift
  moves the gate-closed share from 42% to 76%), and because the per-night 29/19 °C model gives
  about half the flowering cycles of the night model. At the observed site, 29/19 °C: gate
  closed on 59.6% of nights, rule_based 146.4 lamp-nights/cycle and 1.62 cycles/plot,
  adaptive_no_forecast 69.8 and 1.26, adaptive_forecast 69.8 and 1.26. 27/17 °C: closed 21.9%,
  rule_based 53.8 / 2.84, adaptive_no_forecast 48.4 / 2.57. The anthesis forecast adds nothing
  under all three gate settings. The default (`gate_mode="night"`) outputs are unchanged.
- **Night-gate band 15–19 °C** (not in spec; `scripts/run_gate_band.py`,
  `simulation_gate_band*.csv`). 15 °C is the field threshold of Xiong et al. 2020 (*BMC
  Genomics* 21:329, *H. polyrhizus*, Hainan). Rule-based closes 88.4 / 88.4 / 88.4 / 88.3 /
  88.0% of the continuous-to-oracle gap at 15 / 16 / 17 / 18 / 19 °C; adaptive_forecast saves
  0.83 / 0.84 / 0.92 / 1.70 / 4.54% over rule_based; 3.00 cycles/plot throughout. The default
  gate stays 18 °C and its outputs are unchanged.
- **Stage.** The paper attributes induction to the long-day photoperiod and the temperature
  requirement to bud development and emergence. The simulator applies the gate to induction
  progress instead.
- **Regime.** The paper's regimes are constant day/night growth-chamber temperatures. The
  simulator compares one night's minimum with the threshold.
- **Sensitivity at this site.** Nights below 17 / 18 / 19 / 20 °C: 0 / 2 / 7 / 52 of 721.
  Moving the gate by 1 °C is equivalent to moving the site by 1 °C, so every counterfactual row
  shifts by one temperature step.

## EVPI decomposition (not in spec; `scripts/run_evpi.py`)

Ported from the exploratory script `src/pitaya/evpi2.py` into `src/pitaya/evpi.py`.
`results/evpi_decomposition.csv` equals the script's `evpi_decomposition.csv` exactly (maximum
absolute difference 0.0; checked by `tests/test_evpi.py`).

| Check | Requested | Reproduced | |
|---|---|---|---|
| Total EVPI (lamp-nights/cycle) | 6.51 | 6.51 (6.46, 6.57) | match |
| Readiness observed: gain | 6.63 (102%) | 6.63 (101.8%) | match |
| Readiness vs oracle, lamp-nights/cycle | within 1% | 37.92 vs 38.04 (−0.3%) | match |
| "All four biological parameters": gain | 0.71 (11%) | 0.71 (10.8%) is the A + REST row | wording differs |

The 0.71 row in the original CSV knows A and REST only. R and W were never run in the original
table; `results/evpi_extra.csv` adds them. Knowing R gains exactly 0.00, because emergence
already reveals that induction is complete one night later, so A + R + REST also gives 0.71.
Adding W (all four uncertain parameters) gives 0.55 (8.5%). W is weather, not a biological
parameter, so the manuscript says "all plant parameters (A, R, REST): 0.71 (11%)".

**Day/night gate** (`params.gate_mode="day_night"`, 29/19 °C; `evpi_decomposition_daynight*.csv`).

| Check | Requested (evpi3.py, 20 seeds) | Reproduced, 20 seeds | 30 seeds (in results/) | |
|---|---|---|---|---|
| Total EVPI | 95.4 (69.7% of use) | 95.39 (69.7%) | 94.81 (69.6%) | match at 20 seeds |
| Readiness share | 100.0% | 100.02% | 99.91% | match |
| All plant parameters | 2.1% | 2.05% (A + REST row) | 2.34% | match |

These use evpi3.py's information structure: only the oracle and the readiness variant see the
true daily maximum; the adaptive baseline does not see the day temperature at all, so it is
not the adaptive controller of Table 6 (136.3 lamp-nights/cycle here, against 69.8 there).
With `day_info="forecast"` (adaptive and readiness controllers see a 1 °C day forecast, as in
Table 6): adaptive 63.85, oracle 41.50, EVPI 22.35 (35.0% of use); readiness 34.3%, exact
temperature 74.5%, all plant parameters 6.7%. The requested Results statement, that the EVPI
decomposition "holds under both specifications and is the study's most gate-robust finding",
is therefore not supported and was not written; the manuscript reports both structures.

### Imperfect readiness observation (`BUILD_SPEC.md` section 8a, `evpi_readiness_noise.csv`)

The expected shape was written into the spec before the run. Night gate, 30 seeds, 300 nights,
share of total EVPI (6.51 lamp-nights/cycle):

| p_detect | p_false = 0.0 | cycles/plot | p_false = 0.1 |
|---|---|---|---|
| 1.0 | 101.8% | 3.02 | 8.5% |
| 0.9 | 137.8% | 3.00 | 46.1% |
| 0.8 | 160.0% | 2.95 | 70.7% |
| 0.7 | 132.4% | 2.73 | 43.5% |
| 0.6 | 47.8% | 2.28 | −46.5% |
| 0.5 | 46.5% | 2.03 | −51.4% |

| Expected | Observed | |
|---|---|---|
| (1) p_detect 1, p_false 0 reproduces 101.8% | 101.8% | match |
| (2) p_false 0: slow decline, above ~75% at 0.5; cycles fall towards ~2.2 | non-monotone: rises to 160% at 0.8, falls to 46.5% at 0.5; cycles fall to 2.03 | differs (cycles match in direction) |
| (3) p_false 0.1: ~10–25% at p_detect 1, roughly flat | 8.5% at 1.0, non-monotone, negative below 0.7 | differs |

**Cause: the 300-night horizon.** Lamp-nights per cycle counts cycles at anthesis, so a plot
part-way through induction or budding when the run ends has used lamp-nights without a counted
cycle. Missed detections shift when plots enter their last cycle and swing that end-of-run
remainder, producing shares far above 100%. A diagnostic run (8 seeds, not in `results/`) at
longer horizons removes the swings:

| Horizon (nights) | Total EVPI | p_false 0: p_detect 1.0 / 0.8 / 0.6 / 0.5 | p_false 0.1: 1.0 / 0.8 / 0.6 / 0.5 |
|---|---|---|---|
| 300 | 6.51 | 102 / 160 / 48 / 47% | 9 / 71 / −47 / −51% |
| 1,500 | 3.93 | 99 / 92 / 89 / 87% | −43 / −50 / −54 / −56% |
| 3,000 | 3.00 | 99 / 97 / 95 / 93% | −86 / −87 / −90 / −92% |

At long horizons shape (2) holds (a slow, monotone decline, about 93% at p_detect 0.5) and
shape (3) is worse than expected: a 10% false-positive rate wastes more lamp-nights than the
whole EVPI, so the noisy readiness controller does worse than the adaptive controller. Two
consequences for earlier results: the 101.8% readiness share is a horizon effect (about 99% at
long horizons), and the total EVPI of 6.51 lamp-nights per cycle is about half truncation, about
3.0 at steady state.

## Steady-state accounting (`BUILD_SPEC.md` section 8b, `results/*_steady.csv`)

The expected shape was written into the spec before any steady-state run. `make steady` runs
`run_simulation.py`, `run_day_gate.py`, `run_gate_band.py` and `run_evpi.py` with `--steady`:
3,000 nights, 300 warm-up nights not counted, `max_cycles = 60`, per-quantity plant draws,
30 seeds. Without `--steady` every script writes its original 300-night file unchanged.

**Deviation from the pre-written design.** The spec's convergence check (1,200- vs 2,700-night
windows within 0.3 lamp-nights per cycle) failed with warm-up alone: differences up to 0.51
(continuous), 0.48 (adaptive_forecast), and total EVPI 3.30 vs 2.61. Cause: every plot starts
in its first rest within 45 nights of the others, and with a cycle-length SD of about 7 nights
on an ~87-night cycle, 300 warm-up nights do not desynchronise them. After seeing this, I added
`phase_spread_nights = 90` (remaining first rest uniform on 0–90 nights, about one cycle). With
it, all six policies and the EVPI total agree within 0.1 across 1,200-, 2,700- and 5,400-night
windows (largest difference 0.09, fixed_40_20). This addition was not in the pre-written design.

| Expected (section 8b) | Observed | |
|---|---|---|
| (1) rule ~36, oracle ~33, continuous ~89 | 35.30, 32.48, 87.99 | match |
| (2) rule closes ≥ 92% of the gap | 94.9% | match |
| (3) adaptive saving < 1%; sweep within ~1 lamp-night from σ 0 to 10 | 0.76%; sweep +1.88 at σ = 10 (+1.07 at 7.5; ≤ 0.25 up to σ = 3) | first part matches; sweep differs |
| (4) counterfactual shape holds | saving 0.8 / 1.5 / 5.4 / 20.6 / 48.2%, cycle loss 0.3 / 1.2 / 3.9 / 9.9 / 11.8% | match |
| (5) day/night 29/19: forecast adds nothing | 42.87 vs 43.00 (0.3%) | match |
| (6) EVPI ~3; readiness 95–100%; plant parameters < 15% | 2.53; 98.5%; **98.5%** | EVPI and readiness match; plant parameters differ sharply |
| (7) noise, p_false 0: monotone decline, > 85% at 0.5; p_false 0.1 negative | 98.5 / 98.2 / 98.8 / 100.3 / 100.4 / 93.8%; −117 to −124% | > 85% and negative match; not monotone (within ~2 points until 0.5) |

**The miss in (6) reverses a manuscript claim.** In steady state, knowing A + REST (and so
all plant parameters, since R is worth exactly 0) gives exactly the readiness variant's result
(32.525 lamp-nights per cycle, 30.596 cycles per plot in both): with emergence observed,
emergence + A + REST is the night a plot is ready again, so both variants light the same nights.
REST alone recovers 90.7%. The 300-night result (readiness 101.8%, plant parameters 10.8%) came
from the first cycle, before any emergence is seen, which dominates a 300-night run. The same
identity holds under the day/night gate with day forecasts (both 8.46%); under the
`oracle_only` structure readiness is 100.0% and plant parameters 5.9%, because only the
readiness variant sees the true daily maximum.

Other steady-state values used in the manuscript: adaptive_forecast saves 60.2% vs continuous,
48.8% vs 40/20, 0.76% vs rule_based, 7.86% above the oracle; rule_based completes 2.5% fewer
cycles than continuous (29.90 vs 30.68 per 2,700 nights). Gate band 15–19 °C: rule share
95.1 / 95.1 / 95.1 / 94.9 / 94.5%. Day/night 29/19: gate closed 57.0%, continuous 18.0 cycles
per plot (vs 30.7 night gate). EVPI day/night 29/19: oracle_only 64.1 (66.3% of use),
readiness 100.0%; forecast 10.3 (24.0%), readiness 8.5%, temperature 88.3%.

## Specification gaps

- **HistGradientBoosting `min_samples_leaf`.** `BUILD_SPEC.md` gives depth 3, learning rate
  0.05 and 150 iterations but leaves `min_samples_leaf` unspecified, so the build uses
  scikit-learn's default of 20 on about 55 training rows per fold. The Task 1 value (23.80 mm,
  `benchmark_task1.csv`) reflects that unspecified setting and is not interpreted as a result
  about the method. It is omitted from the manuscript.

## Notes

- **A hybrid outside the spec beats the reference.** During development, a curve_ratio +
  ExtraTrees residual hybrid scored a paired interval against curve_ratio of −0.29 to −0.01,
  which excludes zero. It is not part of the specified model set and is not in the build. The
  "no model beats curve_ratio" result holds for the specified set, not for every model one
  could try.
