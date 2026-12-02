"""Exponential + Gompertz growth fits and the weather summary."""
import _common  # noqa: F401
import pandas as pd

from pitaya import data, growth, weather
from pitaya.config import RESULTS, LightingParams

df = data.load_phenology()
fits = growth.fit_all(df)
fits["rates_overlap"] = growth.rates_overlap(fits)
fits.to_csv(RESULTS / "growth_fits.csv", index=False)

gs = data.group_series(df)
gs.to_csv(RESULTS / "group_series.csv", index=False)
data.stage_by_day(df).to_csv(RESULTS / "stage_by_day.csv")
pd.DataFrame([{"day": 19, "anthesis_stage": 519, "fraction": data.anthesis_fraction(df)}]).to_csv(
    RESULTS / "anthesis_fraction.csv", index=False
)

ws = weather.gate_summary(weather.night_temperature(), LightingParams().gate_c)
pd.DataFrame([ws]).to_csv(RESULTS / "weather_summary.csv", index=False)

print("Growth fits")
print(fits[["name", "rate", "rate_lo", "rate_hi", "doubling_days", "r2_exp", "gompertz_A", "asymptote_at_bound"]].round(4).to_string(index=False))
print("rates overlap:", growth.rates_overlap(fits))
print("weather:", {k: round(v, 3) if isinstance(v, float) else v for k, v in ws.items()})
