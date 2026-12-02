# pitaya-flowering

A forecasting benchmark and lighting-controller simulation for pitaya (*Hylocereus undatus*)
flower-bud development.

## The question

1. How accurately can bud development be forecast, measured without leakage?
2. How much forecast accuracy does a supplemental-lighting controller actually need?
3. Which component of an adaptive controller produces the saving?

Short answers: no model beats a growth-curve baseline; the 98.4% stage accuracy is a calendar
lookup; and almost all of the achievable lamp saving comes from one state-triggered rule
("turn the lamps off once a bud has emerged"), not from a forecast.

## Data

- **`data/raw/pitaya_phenology.xlsx`**: Vargas, Y. (2025), *Phenological and fruit quality
  evaluation of red pitahaya (Hylocereus undatus)*, Mendeley Data V1,
  DOI [10.17632/b5wjz4s77j.1](https://doi.org/10.17632/b5wjz4s77j.1), licence **CC BY 4.0**.
  Site: La Joya de los Sachas, Orellana, Ecuador. 3,012 bud measurements, 3 support treatments
  (jobo live stake, *Erythrina* live stake, concrete stake) × 3 replications = 9 groups.
  `Days` is days after bud emergence, **not** a calendar date.
- **`data/raw/nasa_power_daily.csv`**: NASA POWER daily, point 0.28 S / 76.89 W,
  2023-01-01 to 2024-12-21 (721 days). Used only as the simulator's forcing.

## Install and run

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # Windows; .venv/bin/pip elsewhere
.venv/Scripts/python -m pytest -q               # or: make test
make all                                        # growth, benchmark, ablations, simulation, figures
```

`make all` writes CSVs to `results/` and six figures to `results/figures/`.

| script | writes |
|---|---|
| `run_growth.py` | `growth_fits.csv`, `weather_summary.csv`, `group_series.csv`, `stage_by_day.csv`, `anthesis_fraction.csv` |
| `run_benchmark.py` | `benchmark_task{1,2,3}.csv`, `predictions_*.csv`, `confusion_task3_lookup.csv` |
| `run_ablations.py` | `ablation_history.csv`, `ablation_split.csv` |
| `run_simulation.py` | `simulation_policies.csv`, `simulation_savings.csv`, `simulation_sweep.csv`, `simulation_counterfactual*.csv` |
| `make_figures.py` | `figures/fig1`–`fig6` |

## Findings

All MAEs come from leave-one-group-out over the 9 treatment × replication groups. Intervals are
group-bootstrap intervals: MAE within each group first, then the 9 group values are resampled.

**Growth.** Bud length grows exponentially at about 0.20–0.21 per day (doubling every 3.3–3.4 d)
in all three treatments, and the bootstrap intervals overlap. Jobo 0.2073 (0.1986–0.2134),
*Erythrina* 0.2098 (0.2013–0.2145), concrete 0.2023 (0.1947–0.2059). The Gompertz asymptote
sits at the 2000 mm bound for every treatment: buds have not saturated by day 21, so the
asymptote cannot be identified.

**Task 1, next mean length (n = 62).** Best is the curve-ratio + XGBoost residual hybrid
(about 2.5 mm), then ExtraTrees, Voting and Stacking (2.6–2.7). The reference `curve_ratio`,
with no ML, scores 2.82 mm. Linear models land at 14–15.5 and persistence at 42.4. **No paired
difference against `curve_ratio` excludes zero.**

**Task 2, early forecast from days 0/2/5.** Day 14 (n = 138): linear on the early lengths scores
6.65 mm (R² 0.37) against 9.17 for the population mean. Day 19 (n = 106): ExtraTrees scores
20.85 against 25.22 for the population mean.

**Task 3, next BBCH stage.** Several classifiers reach 98.39% (61/62, macro-F1 97.5%), and so
does `stage_by_day_lookup`, which just returns the modal stage for the next sampling day.
Every sampling day maps to one stage except day 19 (518 and 519), and the single error falls
there. **This number is a calendar lookup, not a result.** Random and grouped splits give the
same accuracy, so the inflation is structural, not a split artifact.

**Ablations.** Adding history (previous length, last increment) does not help, and in both of
these tasks it measurably hurts. Task 1 RandomForest: 2.70 → 2.95 mm. Task 2 linear: 6.29 →
6.89 mm, difference +0.60 (+0.17, +1.14). These are means of per-group MAEs; see
`ablation_history.csv`.

**Weather.** Mean night minimum 21.82 °C (SD 1.23), range 17.30–25.07, lag-1 autocorrelation
0.703. Only 2 of 721 nights (0.3%) fall below the 18 °C gate.

**Simulation (30 seeds, observed weather).** Lamp-nights per completed cycle:
continuous ≈ 99.5, 40/20 ≈ 71.3, rule_based ≈ 45.3, adaptive_no_forecast ≈ 44.9,
adaptive_forecast (σ = 0.5 d) ≈ 44.5, oracle ≈ 38.1. Nearly all of the saving comes from the
rule_based step, "lamps off after emergence". Gating on temperature adds about 1%. Across the
forecast-error sweep (σ from 0 to 10 d), adaptive_forecast stays within about 1 lamp-night of
the no-forecast controller. **The forecast contributes essentially nothing.** The small σ > 0
advantage comes from rounding: positive noise delays the integer restart night by one, and
that is not forecast skill.

**Site counterfactual.** The temperature gate's lamp-night saving over rule_based grows as the
site cools. Both adaptive controllers are reported; they converge as the site cools, because
the gate, not the forecast, drives the saving:

| mean night min | adaptive_forecast | adaptive_no_forecast | cycles/plot, rule_based → no_forecast |
|---|---|---|---|
| 21.8 °C | 1.7% | 0.9% | 3.00 → 3.00 |
| 20.8 °C | 4.5% | 3.8% | 3.00 → 3.00 |
| 19.8 °C | 8.8% | 8.4% | 3.00 → 2.94 (−2%) |
| 18.8 °C | 18.7% | 18.4% | 2.53 → 2.15 (−15%) |
| 17.8 °C | 46.7% | 46.7% | 1.68 → 1.31 (−22%) |

**The cold-site saving costs flowering.** At 18.8 °C and below, the gate skips nights the
forecast calls cold but that are actually warm. Those nights would have counted toward
induction, so the gated controller completes 15–22% fewer cycles than rule_based.
Lamp-nights per cycle does not show this, so read the saving together with the cycle columns
in `simulation_counterfactual_summary.csv`. Below 17 °C fewer than one cycle per plot
completes, so those rows are flagged as not interpretable.

**Day/night gate, sensitivity analysis (not in BUILD_SPEC; `make daygate`).** The night gate
stays primary. The gate's source (Chu & Chang 2020) gives a sustained day/night regime: 29/19 °C
minimum, emergence blocked at 27/17 °C. At the site
99.0% of nights reach 19 °C but only 42.6% of days reach 29 °C. With both halves applied
(`gate_mode="day_night"`), at the observed site under 29/19 °C: rule_based 146.4 lamp-nights per
cycle and 1.62 cycles/plot; adaptive_no_forecast 69.8 and 1.26 (52% fewer lamp-nights, 22% fewer
cycles); adaptive_forecast 69.8 and 1.26. Under 27/17 °C the saving is 10% and the cycle loss 10%.
The forecast still adds nothing. See `simulation_day_gate_summary.csv`.

**Value of information (not in BUILD_SPEC; `make evpi`).** Total EVPI is 6.51 lamp-nights per
cycle (adaptive 44.55, oracle 38.04). Observing plot readiness recovers 6.63 (102%); knowing all
plant parameters (anthesis delay, induction requirement, rest length) recovers 0.71 (11%).
See `evpi_decomposition.csv` and `evpi_extra.csv`.

## Limitations

- **The lighting study is a simulation.** No lamp was switched; every saving above is a model output.
- **The gate is unverified and load-bearing.** The 18 °C induction gate (Chu & Chang 2020) is the most influential assumption in the project and is marked `[VERIFY]` in `config.py`.
- **Weather cannot be joined to bud records.** The phenology sheet has no calendar dates; weather is used only as simulator forcing, never as a predictor.
- **One site, 9 groups, 3 replicates.** Every interval rests on nine groups from one orchard.
- **Intervals are simulation variability only.** The simulation's 95% t-intervals describe Monte Carlo variability across seeds, not real-world uncertainty: every orchard draws from the same two-year weather record.
