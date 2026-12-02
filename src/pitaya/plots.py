"""Six print-friendly figures. Theme-neutral: white background, dark ink, one accent."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .config import FIGURES, TREATMENT_NAMES  # noqa: E402

INK = "#222222"
MUTED = "#8a8a8a"
ACCENT = "#1f5fa8"
WARN = "#b5452b"
TREAT_COLORS = {1: "#1f5fa8", 2: "#c07a12", 3: "#4a8a3c"}

plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 10, "axes.titlesize": 11,
    "axes.grid": True, "grid.color": "#e3e3e3", "grid.linewidth": 0.6, "legend.frameon": False,
})


def _save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / name
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def growth_curves(df: pd.DataFrame, fits: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    days = np.linspace(0, 21, 200)
    for _, f in fits.iterrows():
        tr = int(f["treatment"])
        sub = df[df["treatment"] == tr].groupby("day")["length"].agg(["mean", "sem"])
        c = TREAT_COLORS[tr]
        for ax in axes:
            ax.errorbar(sub.index, sub["mean"], yerr=1.96 * sub["sem"], fmt="o", ms=4, color=c, capsize=2,
                        label=f"{TREATMENT_NAMES[tr]} observed")
            ax.plot(days, np.exp(f["intercept"] + f["rate"] * days), color=c, lw=1.2, ls="--",
                    label=f"{TREATMENT_NAMES[tr]} exp. fit (r={f['rate']:.3f}/d)")
    axes[0].set(title="Bud length, linear scale", xlabel="Days after bud emergence (d)", ylabel="Mean bud length (mm)")
    axes[1].set(title="Bud length, log scale", xlabel="Days after bud emergence (d)", ylabel="Mean bud length (mm, log)", yscale="log")
    axes[0].legend(fontsize=7, ncol=1)
    return _save(fig, "fig1_growth_curves.png")


def benchmark_forest(t1: pd.DataFrame):
    t = t1.sort_values("mae", ascending=False)
    t = t[t["mae"] < 20]  # linear models and persistence are off-scale; listed in the CSV
    fig, ax = plt.subplots(figsize=(7, 0.35 * len(t) + 1.2))
    y = np.arange(len(t))
    ref = t["is_reference"].to_numpy()
    colors = np.where(ref, WARN, ACCENT)
    ax.errorbar(t["mae_group_mean"], y, xerr=[t["mae_group_mean"] - t["mae_lo"], t["mae_hi"] - t["mae_group_mean"]],
                fmt="none", ecolor=MUTED, capsize=2)
    ax.scatter(t["mae_group_mean"], y, c=colors, zorder=3, s=25)
    ax.axvline(float(t.loc[t["is_reference"], "mae_group_mean"].iloc[0]), color=WARN, lw=0.8, ls=":")
    ax.set_yticks(y, t["model"])
    ax.set(xlabel="MAE, next mean bud length (mm); 95% group-bootstrap CI",
           title="Task 1, leave-one-group-out\n(red: curve_ratio reference)")
    return _save(fig, "fig2_benchmark_forest.png")


def early_forecast(ep: pd.DataFrame, pred: np.ndarray, label: str, target: int):
    y = ep["y"].to_numpy(float)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    lim = [min(y.min(), pred.min()) * 0.95, max(y.max(), pred.max()) * 1.05]
    axes[0].scatter(y, pred, s=12, color=ACCENT, alpha=0.7)
    axes[0].plot(lim, lim, color=MUTED, lw=1)
    axes[0].set(xlim=lim, ylim=lim, xlabel=f"Observed length at day {target} (mm)",
                ylabel=f"Predicted length at day {target} (mm)", title=f"Early forecast: {label}")
    axes[1].scatter(pred, y - pred, s=12, color=ACCENT, alpha=0.7)
    axes[1].axhline(0, color=MUTED, lw=1)
    axes[1].set(xlabel=f"Predicted length at day {target} (mm)", ylabel="Residual, observed − predicted (mm)",
                title="Residuals")
    return _save(fig, "fig3_early_forecast.png")


def stage_confusion(cm: pd.DataFrame, title: str):
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    m = cm.to_numpy()
    ax.imshow(m, cmap="Greys")
    ax.grid(False)
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            if m[i, j]:
                ax.text(j, i, int(m[i, j]), ha="center", va="center", color="white" if m[i, j] > m.max() / 2 else INK)
    ax.set_xticks(range(len(cm.columns)), cm.columns)
    ax.set_yticks(range(len(cm.index)), cm.index)
    ax.set(xlabel="Predicted BBCH stage (code)", ylabel="Observed BBCH stage (code)", title=title)
    return _save(fig, "fig4_stage_confusion.png")


def site_weather(w: pd.DataFrame, gate_c: float, cf_summary: pd.DataFrame,
                 name: str = "fig5_site_weather.png", accounting: str = ""):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1.6, 1]})
    axes[0].plot(w["date"], w["t_min"], color=ACCENT, lw=0.7)
    axes[0].axhline(gate_c, color=WARN, lw=1, ls="--", label=f"Night gate {gate_c:.0f} °C (primary; band 15–19 °C)")
    axes[0].set(xlabel="Date", ylabel="Night minimum temperature (°C)", title="Site weather, NASA POWER 0.28 S / 76.89 W")
    axes[0].legend(fontsize=8)
    s = cf_summary.sort_values("mean_t_min")
    ok = s["interpretable"].to_numpy()
    axes[1].plot(s["mean_t_min"][ok], s["gate_benefit_pct"][ok], "o-", color=ACCENT,
                 label="adaptive_forecast (σ=0.5 d)")
    if "gate_benefit_no_forecast_pct" in s:
        axes[1].plot(s["mean_t_min"][ok], s["gate_benefit_no_forecast_pct"][ok], "s--", color=TREAT_COLORS[2],
                     ms=4, label="adaptive_no_forecast")
    if "cycle_loss_no_forecast_pct" in s:
        axes[1].plot(s["mean_t_min"][ok], -s["cycle_loss_no_forecast_pct"][ok], "^:", color=WARN, ms=4,
                     label="cycles vs rule_based, no_forecast (%)")
        axes[1].axhline(0, color=MUTED, lw=0.8)
    axes[1].set(xlabel="Mean night minimum temperature (°C)",
                ylabel="Change vs rule_based (%)",
                title="Site counterfactual" + (f", {accounting}" if accounting else "")
                + "\n(rows < 1 cycle/plot per 300 nights omitted)")
    axes[1].legend(fontsize=8)
    return _save(fig, name)


def policy_comparison(pol: pd.DataFrame, sweep: pd.DataFrame,
                      name: str = "fig6_policy_comparison.png", accounting: str = ""):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    p = pol.sort_values("lamp_nights_per_cycle")
    x = np.arange(len(p))
    axes[0].bar(x, p["lamp_nights_per_cycle"], color=[WARN if n == "oracle" else ACCENT for n in p["policy"]])
    axes[0].errorbar(x, p["lamp_nights_per_cycle"], yerr=[p["lamp_nights_per_cycle"] - p["lamp_nights_per_cycle_lo"],
                     p["lamp_nights_per_cycle_hi"] - p["lamp_nights_per_cycle"]], fmt="none", ecolor=INK, capsize=3)
    axes[0].set_xticks(x, p["policy"], rotation=30, ha="right")
    suffix = f", {accounting}" if accounting else ""
    axes[0].set(ylabel="Lamp-nights per completed cycle (nights)",
                title=f"Policy comparison{suffix}\n(95% CI: simulation only)")
    axes[1].errorbar(sweep["sigma"], sweep["lamp_nights_per_cycle"],
                     yerr=[sweep["lamp_nights_per_cycle"] - sweep["lamp_nights_per_cycle_lo"],
                           sweep["lamp_nights_per_cycle_hi"] - sweep["lamp_nights_per_cycle"]],
                     fmt="o-", color=ACCENT, capsize=2, label="adaptive_forecast")
    axes[1].axhline(float(sweep["no_forecast_reference"].iloc[0]), color=WARN, ls="--", lw=1, label="adaptive_no_forecast")
    axes[1].set(xlabel="Anthesis forecast error σ (days)", ylabel="Lamp-nights per completed cycle (nights)",
                title=f"Forecast-error sweep{suffix}")
    axes[1].legend(fontsize=8)
    return _save(fig, name)
