"""EVPI decomposition (not in BUILD_SPEC): which uncertain quantity is worth knowing.

Primary: the 18 C night gate. Sensitivity: the 29/19 C day/night gate, under two information
structures (see pitaya.evpi.EvpiSettings.day_info):
  oracle_only  as in evpi3.py; only the oracle and the readiness variant see the true day maximum
  forecast     as in Section 4.4; the adaptive and readiness controllers see a 1 C day forecast

`--steady` runs the same analyses with steady-state accounting and writes *_steady.csv."""
import _common
from dataclasses import replace

import pandas as pd

from pitaya import evpi as E

N_SEEDS = 30
SIGMA = 0.5
BASE, J, out_csv = _common.BASE, _common.N_JOBS, _common.out_csv


def report(label, table, totals):
    print(f"\n=== {label}")
    print(f"adaptive {totals['adaptive']:.2f}, oracle {totals['oracle']:.2f} lamp-nights/cycle; "
          f"EVPI {totals['evpi']:.2f} [{totals['evpi_lo']:.2f}, {totals['evpi_hi']:.2f}] "
          f"= {totals['evpi_pct_of_adaptive']:.1f}% of current use")
    print(table.round(3).to_string(index=False))


# primary: night gate
table, totals = E.decomposition(n_seeds=N_SEEDS, sigma=SIGMA, params=BASE, n_jobs=J)
table.to_csv(out_csv("evpi_decomposition"), index=False)
extra, _ = E.decomposition(n_seeds=N_SEEDS, sigma=SIGMA, variants=E.EXTRA_VARIANTS, params=BASE, n_jobs=J)
extra.to_csv(out_csv("evpi_extra"), index=False)
pd.DataFrame([totals]).to_csv(out_csv("evpi_totals"), index=False)
report("night 18 C (primary)", pd.concat([table, extra]), totals)

# imperfect readiness observation, night gate (expected shape: BUILD_SPEC.md sections 8a, 8b)
noise = E.readiness_noise_sweep(n_seeds=N_SEEDS, sigma=SIGMA, params=BASE, n_jobs=J)
noise.to_csv(out_csv("evpi_readiness_noise"), index=False)
print("\n=== readiness with imperfect observation (night 18 C)")
print(noise[["p_false", "p_detect", "npc", "gain", "pct_of_EVPI", "pct_lo", "pct_hi", "cycles"]].round(2).to_string(index=False))

# sensitivity: day/night 29/19 C
daynight = replace(BASE, gate_mode="day_night", gate_c=19.0, day_gate_c=29.0)
all_variants = E.VARIANTS + E.EXTRA_VARIANTS
tot_rows = []
for info, suffix in (("oracle_only", "daynight"), ("forecast", "daynight_forecast")):
    t, tot = E.decomposition(n_seeds=N_SEEDS, sigma=SIGMA, variants=all_variants, params=daynight,
                             settings=E.EvpiSettings(day_info=info), n_jobs=J)
    t.to_csv(out_csv(f"evpi_decomposition_{suffix}"), index=False)
    tot_rows.append(dict(gate="day/night 29/19", day_info=info, **tot))
    report(f"day/night 29/19 C, day_info={info}", t, tot)
pd.DataFrame(tot_rows).to_csv(out_csv("evpi_totals_daynight"), index=False)
