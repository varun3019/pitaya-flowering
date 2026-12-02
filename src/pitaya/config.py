"""Paths, seeds and simulator constants."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
PHENOLOGY_XLSX = DATA_RAW / "pitaya_phenology.xlsx"
WEATHER_CSV = DATA_RAW / "nasa_power_daily.csv"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"

SEED = 0
N_BOOTSTRAP = 4000

TREATMENT_NAMES = {1: "Jobo", 2: "Erythrina", 3: "Concrete"}
ANTHESIS_STAGE = 519


GATE_BAND_C = (15.0, 16.0, 17.0, 18.0, 19.0)  # night-gate sensitivity band (C)


@dataclass(frozen=True)
class LightingParams:
    # literature, 28-35 d of night-break lighting to induce buds (Jiang 2020) [VERIFY]
    induction_mean: float = 32.0
    # assumed
    induction_sd: float = 4.0
    # assumed, post-anthesis rest before the plant can be re-induced
    rest_min: float = 25.0
    # assumed
    rest_max: float = 45.0
    # literature, no flowering below 27/17 C (Chu & Chang 2020, Sci. Hortic. 271:109479)
    # [VERIFY - most load-bearing assumption in the project]
    gate_c: float = 18.0
    # "night": gate on the night minimum only (the specified model).
    # "day_night": the night minimum must reach gate_c AND the same calendar day's maximum
    # must reach day_gate_c. The source threshold is a day/night pair: 29/19 C possible
    # minimum, emergence blocked below 27/17 C (Chu & Chang 2020, abstract and highlights).
    # Sensitivity band for the night gate: 15 C is the field threshold of Xiong et al. 2020
    # (BMC Genomics 21:329; H. polyrhizus, Hainan: flowering under supplementary light when the
    # minimum air temperature is >= 15 C); 19 C is the night half of Chu & Chang's 29/19 C.
    # See GATE_BAND_C below; gate_c stays 18 C for every primary result.
    gate_mode: str = "night"
    # literature, day half of the pair; used only when gate_mode == "day_night"
    day_gate_c: float = 29.0
    # literature (Wang et al. 2024) [VERIFY]
    lamp_watts: float = 15.0
    # literature (Wang et al. 2024) [VERIFY]
    lamp_hours: float = 5.0
    # assumed, SD of the night-temperature forecast error (C)
    forecast_temp_sd: float = 1.0
    # data, mean of the observed 19-21 d emergence-to-anthesis window
    anthesis_constant: float = 20.0
    # assumed, controller's working estimate of rest duration (nights)
    rest_constant: float = 35.0
    # assumed
    n_plots: int = 200
    # assumed
    n_nights: int = 300
    # assumed
    max_cycles: int = 10
    # counterfactual shift applied to observed night temperature (C)
    temp_offset_c: float = 0.0
    # nights simulated but not counted at the start of a run (0 = count every night, the
    # specified 300-night accounting). See STEADY below and BUILD_SPEC section 8b.
    burn_in: int = 0
    # "sequential": one stream per plot, quantities drawn in turn (the specified scheme; the
    # draws depend on max_cycles). "per_quantity": one stream per (plot, quantity), so a plot's
    # first cycles do not change with max_cycles or the horizon.
    plant_draws: str = "sequential"
    # Initial phase. 0 (specified): each plot starts at a uniform point of its first rest.
    # > 0: each plot's remaining first rest is uniform on [0, phase_spread_nights], so with a
    # value near the mean cycle length (~87 nights) plots start spread over a whole cycle and
    # the orchard is close to its long-run (stationary) mix of phases from the outset.
    phase_spread_nights: float = 0.0

    @property
    def kwh_per_lit_night(self) -> float:
        return self.lamp_watts * self.lamp_hours / 1000.0


# Steady-state accounting (BUILD_SPEC section 8b): 300 warm-up nights, 2,700 measured nights.
STEADY = dict(n_nights=3000, burn_in=300, max_cycles=60, plant_draws="per_quantity",
              phase_spread_nights=90.0)
STEADY_SEEDS = 30
