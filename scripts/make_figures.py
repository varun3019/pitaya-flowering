"""Render the six figures from the CSVs in results/."""
import _common  # noqa: F401
import pandas as pd

from pitaya import data, plots, weather
from pitaya.config import RESULTS, LightingParams

df = data.load_phenology()
paths = [
    plots.growth_curves(df, pd.read_csv(RESULTS / "growth_fits.csv")),
    plots.benchmark_forest(pd.read_csv(RESULTS / "benchmark_task1.csv")),
]
ep = data.early_pairs(df, target=14)
p14 = pd.read_csv(RESULTS / "predictions_task2_d14.csv")
paths.append(plots.early_forecast(ep, p14["Linear (L0, L2, L5)"].to_numpy(), "Linear on L0, L2, L5 (LOGO)", 14))
cm = pd.read_csv(RESULTS / "confusion_task3_lookup.csv", index_col=0)
paths.append(plots.stage_confusion(cm, "Task 3: stage_by_day_lookup (LOGO)"))
# Figures 5 and 6: steady-state results (the paper's primary numbers, `make steady`).
# The 300-night versions are kept as Supplementary note S1 figures.
w = weather.load_weather()
gate = LightingParams().gate_c
for tag, name5, name6, label in (("_steady", "fig5_site_weather.png", "fig6_policy_comparison.png", "steady state"),
                                 ("", "figS1a_site_weather_300n.png", "figS1b_policy_comparison_300n.png", "300 nights")):
    cf = RESULTS / f"simulation_counterfactual_summary{tag}.csv"
    if not cf.exists():
        print(f"skipped {label} figures: {cf.name} missing (run make steady)")
        continue
    paths.append(plots.site_weather(w, gate, pd.read_csv(cf), name=name5, accounting=label))
    paths.append(plots.policy_comparison(pd.read_csv(RESULTS / f"simulation_policies{tag}.csv"),
                                         pd.read_csv(RESULTS / f"simulation_sweep{tag}.csv"),
                                         name=name6, accounting=label))
for p in paths:
    print("wrote", p)
