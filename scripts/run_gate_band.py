"""Night-gate sensitivity band, 15-19 C (not in BUILD_SPEC).

Lower bound: the 15 C field threshold of Xiong et al. 2020 (BMC Genomics 21:329). Upper bound:
the night half of Chu & Chang's 29/19 C. Policies at the observed site, 30 seeds, sigma 0.5.
For a night-only gate, gate g at the observed site equals the 18 C gate at a site (18 - g) C
warmer (same forecast noise), so the site counterfactual already covers the band; this run
reports the policy table directly."""
import _common
from dataclasses import replace

import pandas as pd

from pitaya import simulator as S
from pitaya.config import GATE_BAND_C

N_SEEDS = 30
SIGMA = 0.5

frames = []
for g in GATE_BAND_C:
    df = S.run_policies(replace(_common.BASE, gate_c=g), sigma=SIGMA, n_seeds=N_SEEDS, n_jobs=_common.N_JOBS)
    df["gate_c"] = g
    frames.append(df)
out = pd.concat(frames, ignore_index=True)
out.to_csv(_common.out_csv("simulation_gate_band"), index=False)

w = out.pivot(index="gate_c", columns="policy", values="lamp_nights_per_cycle")
c = out.pivot(index="gate_c", columns="policy", values="cycles_per_plot")
s = pd.DataFrame({
    "nights_below_gate_pct": 100 * out.groupby("gate_c")["fraction_nights_below_gate"].first(),
    "continuous": w["fixed_continuous"], "rule_based": w["rule_based"],
    "adaptive_no_forecast": w["adaptive_no_forecast"], "adaptive_forecast": w["adaptive_forecast"],
    "oracle": w["oracle"],
    "rule_share_of_gap_pct": 100 * (w["fixed_continuous"] - w["rule_based"]) / (w["fixed_continuous"] - w["oracle"]),
    "adaptive_vs_rule_pct": 100 * (1 - w["adaptive_forecast"] / w["rule_based"]),
    "cycles_rule_based": c["rule_based"], "cycles_adaptive_forecast": c["adaptive_forecast"],
}).reset_index()
s.to_csv(_common.out_csv("simulation_gate_band_summary"), index=False)
print(f"Night-gate band ({N_SEEDS} seeds, sigma={SIGMA})")
print(s.round(2).to_string(index=False))
