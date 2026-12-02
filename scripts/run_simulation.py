"""Lighting-controller simulation: policy table, forecast-error sweep, site counterfactual.

`--steady` runs the same analyses with steady-state accounting and writes *_steady.csv."""
import _common
import pandas as pd

from pitaya import simulator as S

N_SEEDS = 30
SIGMA = 0.5
params = _common.BASE
J = _common.N_JOBS
out_csv = _common.out_csv

pol = S.run_policies(params, sigma=SIGMA, n_seeds=N_SEEDS, n_jobs=J)
pol.to_csv(out_csv("simulation_policies"), index=False)
t = pol.set_index("policy")["lamp_nights_per_cycle"]
af = t["adaptive_forecast"]
savings = pd.DataFrame(
    [
        dict(comparison="adaptive_forecast vs fixed_continuous", saving_pct=100 * (1 - af / t["fixed_continuous"])),
        dict(comparison="adaptive_forecast vs fixed_40_20", saving_pct=100 * (1 - af / t["fixed_40_20"])),
        dict(comparison="adaptive_forecast vs rule_based", saving_pct=100 * (1 - af / t["rule_based"])),
        dict(comparison="adaptive_forecast gap to oracle", saving_pct=100 * (af / t["oracle"] - 1)),
    ]
)
savings.to_csv(out_csv("simulation_savings"), index=False)
print(f"Policies ({N_SEEDS} seeds, sigma={SIGMA}, {_common.COUNTED_NIGHTS} counted nights); intervals = simulation variability only")
print(pol[["policy", "lamp_nights_per_cycle", "lamp_nights_per_cycle_lo", "lamp_nights_per_cycle_hi", "cycles_per_plot", "wasted_fraction"]].round(2).to_string(index=False))
print(savings.round(1).to_string(index=False))

sweep = S.forecast_sweep(params, n_seeds=N_SEEDS, n_jobs=J)
sweep["no_forecast_reference"] = t["adaptive_no_forecast"]
sweep["diff_vs_no_forecast"] = sweep["lamp_nights_per_cycle"] - t["adaptive_no_forecast"]
sweep.to_csv(out_csv("simulation_sweep"), index=False)
print("\nForecast-error sweep (adaptive_forecast)")
print(sweep[["sigma", "lamp_nights_per_cycle", "diff_vs_no_forecast"]].round(2).to_string(index=False))

cf = S.site_counterfactual(params, sigma=SIGMA, n_seeds=N_SEEDS, n_jobs=J)
summary = S.counterfactual_summary(cf, counted=_common.COUNTED_NIGHTS)
cf.to_csv(out_csv("simulation_counterfactual"), index=False)
summary.to_csv(out_csv("simulation_counterfactual_summary"), index=False)
print("\nSite counterfactual (gate benefit = lamp-night saving over rule_based; cycle loss = fewer cycles than rule_based)")
print(summary[["mean_t_min", "gate_benefit_pct", "gate_benefit_no_forecast_pct", "cycles_rule_based",
               "cycles_adaptive_no_forecast", "cycle_loss_no_forecast_pct", "interpretable"]].round(2).to_string(index=False))
