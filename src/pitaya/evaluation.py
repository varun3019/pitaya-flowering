"""Leave-one-group-out evaluation and group-level bootstrap intervals."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_squared_error, r2_score

from .config import N_BOOTSTRAP, SEED
from .models import _fit


def leave_one_group_out(X, y, groups, make_model, return_folds=False):
    """Out-of-fold predictions, one fold per group. `make_model()` returns a fresh
    unfitted estimator; estimators whose fit takes `groups` receive the training groups."""
    groups = np.asarray(groups)
    y = np.asarray(y)
    pred = np.empty_like(y, dtype=float) if y.dtype.kind in "fiu" else np.empty(len(y), dtype=object)
    folds = []
    for g in np.unique(groups):
        test = groups == g
        train = ~test
        assert not set(groups[train]) & set(groups[test])
        Xtr = X[train] if not hasattr(X, "iloc") else X.iloc[np.flatnonzero(train)]
        Xte = X[test] if not hasattr(X, "iloc") else X.iloc[np.flatnonzero(test)]
        m = make_model()
        _fit(m, Xtr, y[train], groups=groups[train])
        pred[test] = m.predict(Xte)
        folds.append((np.flatnonzero(train), np.flatnonzero(test)))
    return (pred, folds) if return_folds else pred


def _per_group_mae(y, pred, groups):
    df = pd.DataFrame({"e": np.abs(np.asarray(y, float) - np.asarray(pred, float)), "g": np.asarray(groups)})
    return df.groupby("g")["e"].mean().to_numpy()


def _boot_means(values, n, seed):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), size=(n, len(values)))
    return values[idx].mean(axis=1)


def group_bootstrap_ci(y, pred, groups, n=N_BOOTSTRAP, seed=SEED):
    """MAE within each group first, then resample the group MAEs with replacement."""
    per = _per_group_mae(y, pred, groups)
    boots = _boot_means(per, n, seed)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(per.mean()), float(lo), float(hi)


def row_bootstrap_ci(y, pred, n=N_BOOTSTRAP, seed=SEED):
    """Naive row bootstrap, for comparison only. Understates the interval."""
    e = np.abs(np.asarray(y, float) - np.asarray(pred, float))
    boots = _boot_means(e, n, seed)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(e.mean()), float(lo), float(hi)


def paired_group_bootstrap(y, pred_a, pred_b, groups, n=N_BOOTSTRAP, seed=SEED):
    """Bootstrap of per-group MAE(a) - MAE(b). `a` beats `b` only when hi < 0."""
    d = _per_group_mae(y, pred_a, groups) - _per_group_mae(y, pred_b, groups)
    boots = _boot_means(d, n, seed)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(d.mean()), float(lo), float(hi)


def summarize(preds_by_model: dict, y, groups, reference: str, n=N_BOOTSTRAP, seed=SEED) -> pd.DataFrame:
    y = np.asarray(y, float)
    ref = preds_by_model[reference]
    rows = []
    for name, p in preds_by_model.items():
        p = np.asarray(p, float)
        mae_g, lo, hi = group_bootstrap_ci(y, p, groups, n, seed)
        d, dlo, dhi = paired_group_bootstrap(y, p, ref, groups, n, seed)
        rows.append(
            dict(
                model=name,
                mae=float(np.mean(np.abs(y - p))),
                mae_group_mean=mae_g,
                mae_lo=lo,
                mae_hi=hi,
                rmse=float(np.sqrt(mean_squared_error(y, p))),
                r2=float(r2_score(y, p)),
                diff_vs_ref=d,
                diff_lo=dlo,
                diff_hi=dhi,
                beats_ref=bool(dhi < 0),
                is_reference=name == reference,
            )
        )
    return pd.DataFrame(rows).sort_values("mae").reset_index(drop=True)


def classification_metrics(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    labels = np.unique(np.concatenate([y_true, y_pred]))
    return dict(
        accuracy=float(accuracy_score(y_true, y_pred)),
        macro_f1=float(f1_score(y_true, y_pred, average="macro", labels=np.unique(y_true), zero_division=0)),
        confusion=confusion_matrix(y_true, y_pred, labels=labels),
        labels=labels,
        n_errors=int((y_true != y_pred).sum()),
    )
