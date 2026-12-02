"""Loading and reshaping the Vargas (2025) phenology workbook."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ANTHESIS_STAGE, PHENOLOGY_XLSX

_RENAME = {
    "State": "state",
    "Phenology": "phenology",
    "Days": "day",
    "Treatment": "treatment",
    "Replication": "replication",
    "Description": "description",
    "Branch Number": "branch",
    "Number of Shoots": "shoot",
    "Diameter": "diameter",
    "Length": "length",
}


def load_phenology(path=PHENOLOGY_XLSX) -> pd.DataFrame:
    """Sheet 0. `day` is days after bud emergence, not a calendar date."""
    df = pd.read_excel(path, sheet_name=0).rename(columns=_RENAME)
    df["group"] = df["treatment"] * 10 + df["replication"]
    return df


def load_fruit_quality(path=PHENOLOGY_XLSX) -> pd.DataFrame:
    """Sheet 1, harvest fruit quality. Loaded, not modelled."""
    return pd.read_excel(path, sheet_name=1)


def _mode(s: pd.Series):
    return s.mode().iloc[0]


def group_series(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (group, day): mean length, mean diameter, count, modal stage."""
    gs = (
        df.groupby(["group", "day"])
        .agg(
            treatment=("treatment", "first"),
            length=("length", "mean"),
            diameter=("diameter", "mean"),
            n=("length", "size"),
            stage=("state", _mode),
        )
        .reset_index()
        .sort_values(["group", "day"])
        .reset_index(drop=True)
    )
    return gs


def lag_samples(gs: pd.DataFrame) -> pd.DataFrame:
    """One-step-ahead samples. For observation i >= 2 of each group, the current
    observation is i-1 (`day`, `length_t`), its predecessor i-2 (`length_t1`), and
    the target is the mean length at i (`next_day`)."""
    rows = []
    for g, sub in gs.groupby("group", sort=True):
        sub = sub.sort_values("day").reset_index(drop=True)
        for i in range(2, len(sub)):
            cur, prev, nxt = sub.iloc[i - 1], sub.iloc[i - 2], sub.iloc[i]
            rows.append(
                dict(
                    group=g,
                    day=cur["day"],
                    next_day=nxt["day"],
                    gap=nxt["day"] - cur["day"],
                    length_t=cur["length"],
                    length_t1=prev["length"],
                    delta=cur["length"] - prev["length"],
                    diameter_t=cur["diameter"],
                    n_t=cur["n"],
                    index=i - 1,
                    treatment=cur["treatment"],
                    stage_t=cur["stage"],
                    y=nxt["length"],
                    y_stage=nxt["stage"],
                )
            )
    out = pd.DataFrame(rows)
    int_cols = ["group", "day", "next_day", "gap", "n_t", "index", "treatment", "stage_t", "y_stage"]
    out[int_cols] = out[int_cols].astype(int)
    return out


_KEY = ["group", "branch", "shoot", "day"]


def tracked_buds(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only (group, branch, shoot, day) keys that occur exactly once.
    Duplicated keys mean bud identity is unreliable on that day."""
    counts = df.groupby(_KEY)["length"].transform("size")
    return df[counts == 1].copy()


def early_pairs(df: pd.DataFrame, inputs=(0, 2, 5), target=14) -> pd.DataFrame:
    """One row per tracked bud with early lengths/diameters and the target length."""
    tb = tracked_buds(df)
    days = list(inputs) + [target]
    tb = tb[tb["day"].isin(days)]
    bud = ["group", "branch", "shoot"]
    L = tb.pivot(index=bud, columns="day", values="length")
    D = tb.pivot(index=bud, columns="day", values="diameter")
    out = pd.DataFrame(index=L.index)
    for d in inputs:
        out[f"L{d}"] = L.get(d)
    for d in inputs:
        out[f"D{d}"] = D.get(d)
    out["y"] = L.get(target)
    out = out.dropna().reset_index()
    out["treatment"] = out["group"] // 10
    return out


def stage_by_day(df: pd.DataFrame) -> pd.DataFrame:
    return pd.crosstab(df["day"], df["state"])


def anthesis_fraction(df: pd.DataFrame, day: int = 19, anthesis_stage: int = ANTHESIS_STAGE) -> float:
    sub = df[df["day"] == day]
    return float(np.mean(sub["state"] == anthesis_stage))
