"""Interval and point-prediction metrics computed from the per-line result tables."""
from __future__ import annotations

import numpy as np
import pandas as pd

N_BINS = 5


def methods_in(df: pd.DataFrame) -> list[str]:
    return sorted({c[3:] for c in df.columns if c.startswith("lo_") and df[c].notna().any()})


def _cell_metrics(g: pd.DataFrame, methods: list[str], alpha: float) -> list[dict]:
    y = g["y"].values
    sd = float(g["sd_y"].iloc[0])
    rho = g["rho"].values
    try:
        b = pd.qcut(rho, N_BINS, labels=False, duplicates="drop")
    except ValueError:
        b = np.zeros(len(rho), dtype=int)
    rows = []
    for m in methods:
        lo, hi = g[f"lo_{m}"].values.astype(float), g[f"hi_{m}"].values.astype(float)
        if np.isnan(lo).all():
            continue
        cov = (y >= lo) & (y <= hi)
        w = hi - lo
        score = w + (2 / alpha) * np.maximum(lo - y, 0) + (2 / alpha) * np.maximum(y - hi, 0)
        bc = np.array([cov[b == k].mean() for k in np.unique(b)])
        rows.append({"method": m, "coverage": cov.mean(), "width_rel": np.mean(w) / sd, "iscore_rel": np.mean(score) / sd,
                     "bin_gap_mean": np.mean(np.abs(bc - (1 - alpha))), "bin_gap_max": np.max(np.abs(bc - (1 - alpha))),
                     "cov_low_rho": bc[0], "cov_high_rho": bc[-1], **{f"cov_bin{k + 1}": v for k, v in enumerate(bc)},
                     "n": len(y)})
    return rows


def summarize(df: pd.DataFrame, alpha: float | None = None, keys=("dataset", "trait", "model", "protocol", "seed",
                                                                   "tag")) -> pd.DataFrame:
    """One row per (cell, method).  Relatedness bins are quintiles of rho within each (cell)."""
    alpha = float(df["alpha"].iloc[0]) if alpha is None else alpha
    ms = methods_in(df)
    out = []
    for k, g in df.groupby(list(keys), sort=False):
        base = dict(zip(keys, k if isinstance(k, tuple) else (k,)))
        for r in _cell_metrics(g, ms, alpha):
            out.append({**base, **r})
    return pd.DataFrame(out)


def point_metrics(df: pd.DataFrame, keys=("dataset", "trait", "model", "protocol", "seed", "tag")) -> pd.DataFrame:
    rows = []
    for k, g in df.groupby(list(keys), sort=False):
        y, p = g["y"].values, g["yhat"].values.astype(float)
        sd = float(g["sd_y"].iloc[0])
        r = np.corrcoef(y, p)[0, 1] if np.std(p) > 0 else 0.0
        rows.append({**dict(zip(keys, k)), "pearson_r": r, "rmse_rel": float(np.sqrt(np.mean((y - p) ** 2)) / sd),
                     "r2": 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2), "rho_mean": float(g["rho"].mean())})
    return pd.DataFrame(rows)


def per_fold_coverage(df: pd.DataFrame, method: str) -> pd.DataFrame:
    d = df.copy()
    d["covered"] = (d["y"] >= d[f"lo_{method}"]) & (d["y"] <= d[f"hi_{method}"])
    return d.groupby(["dataset", "trait", "model", "protocol", "seed", "tag", "group"], as_index=False).agg(
        coverage=("covered", "mean"), n=("covered", "size"), rho=("rho", "mean"))
