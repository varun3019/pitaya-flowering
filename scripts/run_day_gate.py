"""Day/night-gated simulator runs (not in BUILD_SPEC; added after the gate check).

The specified simulator gates induction on the night minimum at 18 C. The source threshold
(Chu & Chang 2020, Sci. Hortic. 271:109479) is a day/night pair, 29/19 C possible minimum and
emergence blocked below 27/17 C. These runs apply both halves of each pair, with everything
else unchanged, and a temperature shift in both directions (day and night together)."""
import _common
from dataclasses import replace

import pandas as pd

from pitaya import simulator as S


N_SEEDS = 30
SIGMA = 0.5
GATES = {
    "night 18": dict(gate_mode="night", gate_c=18.0),
    "day/night 29/19": dict(gate_mode="day_night", gate_c=19.0, day_gate_c=29.0),
    "day/night 27/17": dict(gate_mode="day_night", gate_c=17.0, day_gate_c=27.0),
}
OFFSETS = (3, 2, 1, 0, -1, -2)
POLICIES = ("fixed_continuous", "rule_based", "adaptive_no_forecast", "adaptive_forecast", "oracle")

frames = []
for label, kw in GATES.items():
    for off in OFFSETS:
        p = replace(_common.BASE, temp_offset_c=float(off), **kw)
        df = S.run_policies(p, sigma=SIGMA, n_seeds=N_SEEDS, policies=POLICIES, n_jobs=_common.N_JOBS)
        df["gate"] = label
        frames.append(df)
out = pd.concat(frames, ignore_index=True)
out.to_csv(_common.out_csv("simulation_day_gate"), index=False)

lnpc = out.pivot_table(index=["gate", "temp_offset_c"], columns="policy", values="lamp_nights_per_cycle")
cyc = out.pivot_table(index=["gate", "temp_offset_c"], columns="policy", values="cycles_per_plot")
blk = out.groupby(["gate", "temp_offset_c"])["fraction_nights_below_gate"].first()
s = pd.DataFrame({
    "nights_gate_closed_pct": 100 * blk,
    "cycles_continuous": cyc["fixed_continuous"],
    "cycles_rule_based": cyc["rule_based"],
    "cycles_adaptive_no_forecast": cyc["adaptive_no_forecast"],
    "lnpc_continuous": lnpc["fixed_continuous"],
    "lnpc_rule_based": lnpc["rule_based"],
    "lnpc_adaptive_no_forecast": lnpc["adaptive_no_forecast"],
    "lnpc_adaptive_forecast": lnpc["adaptive_forecast"],
    "lnpc_oracle": lnpc["oracle"],
    "gate_benefit_no_forecast_pct": 100 * (1 - lnpc["adaptive_no_forecast"] / lnpc["rule_based"]),
    "gate_benefit_forecast_pct": 100 * (1 - lnpc["adaptive_forecast"] / lnpc["rule_based"]),
    "cycle_loss_no_forecast_pct": 100 * (1 - cyc["adaptive_no_forecast"] / cyc["rule_based"]),
}).reset_index().sort_values(["gate", "temp_offset_c"], ascending=[True, False])
s["interpretable"] = cyc.min(axis=1).reindex(pd.MultiIndex.from_frame(s[["gate", "temp_offset_c"]])).to_numpy() >= _common.COUNTED_NIGHTS / 300.0
s.to_csv(_common.out_csv("simulation_day_gate_summary"), index=False)
print(f"Day/night gate ({N_SEEDS} seeds, sigma={SIGMA}); intervals in simulation_day_gate.csv")
print(s.round(2).to_string(index=False))
