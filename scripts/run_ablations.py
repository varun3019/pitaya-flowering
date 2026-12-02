"""History ablation and split-scheme comparison."""
import _common  # noqa: F401
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import KFold

from pitaya import data, evaluation as ev, features as F, models as M
from pitaya.config import RESULTS, SEED

df = data.load_phenology()
ls = data.lag_samples(data.group_series(df))
g1, y1 = ls["group"].to_numpy(), ls["y"].to_numpy(float)
ep = data.early_pairs(df, target=14)
g2, y2 = ep["group"].to_numpy(), ep["y"].to_numpy(float)


def logo(frame, y, g, model):
    return ev.leave_one_group_out(frame, y, g, lambda: clone(model))


def random_kfold(frame, y, model, k=9):
    p = np.empty(len(y), dtype=np.asarray(y).dtype)
    for tr, te in KFold(k, shuffle=True, random_state=SEED).split(frame):
        p[te] = clone(model).fit(frame.iloc[tr], y[tr]).predict(frame.iloc[te])
    return p


mae = lambda y, p: float(np.mean(np.abs(np.asarray(y, float) - np.asarray(p, float))))  # noqa: E731


def gmae(y, p, g):
    """Mean of per-group MAEs: the quantity the paired group bootstrap is built on."""
    return float(pd.Series(np.abs(np.asarray(y, float) - np.asarray(p, float))).groupby(np.asarray(g)).mean().mean())

# ---------------------------------------------------------------- history ablation
rows = []
for task, frame, y, g, model, latest, hist in [
    ("Task 1, RandomForest", ls, y1, g1, M.rf(), F.TASK1_LATEST, F.TASK1_WITH_HISTORY),
    ("Task 2 day 14, Linear", ep, y2, g2, M.linear(), F.TASK2_LATEST, F.TASK2_FULL),
]:
    pl = logo(frame, y, g, M.Cols(model, latest))
    ph = logo(frame, y, g, M.Cols(model, hist))
    d, lo, hi = ev.paired_group_bootstrap(y, ph, pl, g)
    rows.append(dict(task=task, latest_only=gmae(y, pl, g), with_history=gmae(y, ph, g), diff=d, diff_lo=lo, diff_hi=hi,
                     history_hurts=bool(lo > 0), latest_only_pooled=mae(y, pl), with_history_pooled=mae(y, ph),
                     latest_cols=" ".join(latest), history_cols=" ".join(hist)))
hist_df = pd.DataFrame(rows)
hist_df.to_csv(RESULTS / "ablation_history.csv", index=False)
print("History ablation, mean of per-group MAE (diff = with_history - latest_only; >0 means history hurts)")
print(hist_df[["task", "latest_only", "with_history", "diff", "diff_lo", "diff_hi", "latest_only_pooled", "with_history_pooled"]].round(2).to_string(index=False))

# ---------------------------------------------------------------- split scheme
ys = ls["y_stage"].to_numpy()
t1m = M.Cols(M.rf(), F.TASK1_WITH_HISTORY)
t2m = M.Cols(M.rf(), F.TASK2_FULL)
t3m = M.Cols(RandomForestClassifier(n_estimators=300, random_state=SEED, n_jobs=1), F.TASK3)
split_rows = []
for scheme, run1, run2, run3 in [
    ("random 9-fold", lambda: random_kfold(ls, y1, t1m), lambda: random_kfold(ep, y2, t2m), lambda: random_kfold(ls, ys, t3m)),
    ("grouped LOGO", lambda: logo(ls, y1, g1, t1m), lambda: logo(ep, y2, g2, t2m), lambda: logo(ls, ys, g1, t3m)),
]:
    p1, p2, p3 = run1(), run2(), run3()
    split_rows.append(dict(scheme=scheme, task1_mae=mae(y1, p1), task2_mae=mae(y2, p2), task3_accuracy=float(np.mean(p3 == ys)),
                           task1_mae_group_mean=gmae(y1, p1, g1), task2_mae_group_mean=gmae(y2, p2, g2)))
split = pd.DataFrame(split_rows)
split["models"] = "RF on TASK1_WITH_HISTORY / RF on TASK2_FULL (day 14) / RF classifier on TASK3"
split.to_csv(RESULTS / "ablation_split.csv", index=False)
print("\nSplit scheme")
print(split.drop(columns="models").round(4).to_string(index=False))
