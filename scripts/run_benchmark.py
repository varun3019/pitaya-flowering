"""Tasks 1-3 under leave-one-group-out."""
import _common  # noqa: F401
import numpy as np
import pandas as pd
from sklearn.base import clone

from pitaya import data, evaluation as ev, features as F, models as M
from pitaya.config import RESULTS


def logo(frame, y, groups, model):
    return ev.leave_one_group_out(frame, y, groups, lambda: clone(model))


df = data.load_phenology()
ls = data.lag_samples(data.group_series(df))
g = ls["group"].to_numpy()

# ---------------------------------------------------------------- Task 1: next mean length
y = ls["y"].to_numpy(float)
models = {**M.baselines()}
models.update({k: M.Cols(v, F.TASK1_FULL) for k, v in M.regression_zoo().items()})
models.update({k: M.Cols(v, F.TASK1_FULL) for k, v in M.ensembles().items()})
models.update(M.hybrids(F.TASK1_FULL))
preds1 = {k: logo(ls, y, g, m) for k, m in models.items()}
t1 = ev.summarize(preds1, y, g, reference="curve_ratio")
t1.insert(1, "n", len(y))
t1.to_csv(RESULTS / "benchmark_task1.csv", index=False)
pd.DataFrame({"group": g, "day": ls["day"], "next_day": ls["next_day"], "y": y, **preds1}).to_csv(
    RESULTS / "predictions_task1.csv", index=False
)
print(f"Task 1 (n={len(y)}), reference curve_ratio")
print(t1[["model", "mae", "mae_lo", "mae_hi", "diff_vs_ref", "diff_lo", "diff_hi", "beats_ref"]].round(2).to_string(index=False))
print("any model beats curve_ratio:", bool(t1["beats_ref"].any()))

# ---------------------------------------------------------------- Task 2: early forecast
t2_frames = []
for target in (14, 19):
    ep = data.early_pairs(df, target=target)
    y2, g2 = ep["y"].to_numpy(float), ep["group"].to_numpy()
    m2 = {
        "population_mean": M.PopulationMean(),
        "Linear (L0, L2, L5)": M.Cols(M.linear(), F.TASK2_LENGTHS),
        "Linear (full)": M.Cols(M.linear(), F.TASK2_FULL),
    }
    m2.update({k: M.Cols(v, F.TASK2_FULL) for k, v in M.regression_zoo().items()})
    m2["Voting (RF, ET, XGB)"] = M.Cols(M.ensembles()["Voting (RF, ET, XGB)"], F.TASK2_FULL)
    p2 = {k: logo(ep, y2, g2, m) for k, m in m2.items()}
    s = ev.summarize(p2, y2, g2, reference="population_mean")
    s.insert(0, "target_day", target)
    s.insert(2, "n", len(y2))
    t2_frames.append(s)
    pd.DataFrame({"group": g2, "y": y2, **p2}).to_csv(RESULTS / f"predictions_task2_d{target}.csv", index=False)
    print(f"\nTask 2, day {target} (n={len(y2)})")
    print(s[["model", "mae", "r2", "mae_lo", "mae_hi"]].round(2).head(8).to_string(index=False))
pd.concat(t2_frames).to_csv(RESULTS / "benchmark_task2.csv", index=False)

# ---------------------------------------------------------------- Task 3: next stage
ys = ls["y_stage"].to_numpy()
cls = {**M.stage_baselines(), **M.classifier_zoo()}
rows, preds3 = [], {}
for k, m in cls.items():
    p = ev.leave_one_group_out(ls, ys, g, lambda m=m: M.Cols(clone(m), F.TASK3))
    preds3[k] = p
    r = ev.classification_metrics(ys, p)
    wrong = ls.loc[p != ys, "next_day"].tolist()
    rows.append(dict(model=k, n=len(ys), accuracy=r["accuracy"], macro_f1=r["macro_f1"], n_errors=r["n_errors"],
                     error_next_days=";".join(map(str, wrong))))
t3 = pd.DataFrame(rows).sort_values("accuracy", ascending=False)
t3.to_csv(RESULTS / "benchmark_task3.csv", index=False)
cm = ev.classification_metrics(ys, preds3["stage_by_day_lookup"])
pd.DataFrame(cm["confusion"], index=cm["labels"], columns=cm["labels"]).to_csv(RESULTS / "confusion_task3_lookup.csv")
pd.DataFrame({"group": g, "next_day": ls["next_day"], "y_stage": ys, **preds3}).to_csv(RESULTS / "predictions_task3.csv", index=False)
print(f"\nTask 3 (n={len(ys)})")
print(t3.round(4).to_string(index=False))
print("NOTE: the top accuracy equals stage_by_day_lookup - a calendar lookup, not a result.")
