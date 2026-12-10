"""Exploratory (post hoc) diagnostics: does the size of the prediction error depend on relatedness?

These analyses were NOT pre-specified.  They were added after the pre-specified analysis showed that the relatedness-scaled
interval (RM-CP) did not improve on plain group-wise cross-conformal calibration, to examine why.  They use only the stored
per-line main-experiment results; no model is refitted and nothing here feeds back into any reported pre-specified test.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from relcp.statistics.tests import bootstrap_ci

CELL = ["dataset", "trait", "model"]


def error_vs_relatedness(df: pd.DataFrame) -> pd.DataFrame:
    """Per (dataset, trait, model, seed): Spearman correlation between relatedness and absolute error (in trait SDs) and the
    ratio of mean absolute error in the least- to the most-related quintile.  Averaged over seeds afterwards."""
    d = df[(df.tag == "main") & (df.protocol == "group")]
    rows = []
    for k, g in d.groupby(CELL + ["seed"], sort=False):
        ae = (g["y"] - g["yhat"]).abs().values / float(g["sd_y"].iloc[0])
        rho = g["rho"].values.astype(float)
        sp = spearmanr(rho, ae).statistic
        q = pd.qcut(rho, 5, labels=False, duplicates="drop")
        m = np.array([ae[q == j].mean() for j in np.unique(q)])
        rows.append({**dict(zip(CELL + ["seed"], k)), "spearman_rho_abs_err": float(sp),
                     "abs_err_low_over_high_rho": float(m[0] / m[-1]), "mean_abs_err_by_quintile": m.tolist()})
    r = pd.DataFrame(rows)
    qs = np.vstack(r.pop("mean_abs_err_by_quintile").values)
    for j in range(qs.shape[1]):
        r[f"abs_err_q{j + 1}"] = qs[:, j]
    return r.groupby(CELL, as_index=False).mean(numeric_only=True).drop(columns="seed")


def summarise(cells: pd.DataFrame, SC: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Table by dataset and a JSON block (cells = output of error_vs_relatedness; SC = per-cell interval metrics)."""
    per_trait = cells.groupby(["dataset", "trait"], as_index=False).mean(numeric_only=True)
    rows = []
    for ds, g in list(per_trait.groupby("dataset")) + [("all", per_trait)]:
        mu, lo, hi = np.nan, np.nan, np.nan
        v = g["spearman_rho_abs_err"].values
        lo, hi = bootstrap_ci(v, np.median, B=5000, seed=0)
        rows.append({"dataset": ds, "n_trait_cells": len(g), "median_spearman": float(np.median(v)), "ci_lo": lo, "ci_hi": hi,
                     "min_spearman": float(v.min()), "max_spearman": float(v.max()),
                     "abs_err_low_over_high_rho": float(g["abs_err_low_over_high_rho"].mean())})
    tab = pd.DataFrame(rows)

    m = SC[(SC.tag == "main") & (SC.protocol == "group") & SC.method.isin(["grp_norm", "grp"])]
    w = m.pivot_table(index=CELL, columns="method", values=["bin_gap_mean", "iscore_rel", "width_rel"])
    diff = pd.DataFrame({"d_cond_gap": w["bin_gap_mean"]["grp_norm"] - w["bin_gap_mean"]["grp"],
                         "d_iscore": w["iscore_rel"]["grp_norm"] - w["iscore_rel"]["grp"],
                         "d_width": w["width_rel"]["grp_norm"] - w["width_rel"]["grp"]}).reset_index()
    j = cells.merge(diff, on=CELL)
    link = {}
    for c in ("d_cond_gap", "d_iscore", "d_width"):
        res = spearmanr(j["spearman_rho_abs_err"], j[c])
        link[c] = {"spearman": float(res.statistic), "p_unadjusted": float(res.pvalue), "n_cell_models": int(len(j))}
    out = {"note": "post hoc, exploratory; cell-model units are not independent",
           "median_spearman_rho_vs_abs_error_all_cells": float(tab.loc[tab.dataset == "all", "median_spearman"].iloc[0]),
           "share_cells_with_abs_spearman_below_01": float((per_trait["spearman_rho_abs_err"].abs() < 0.1).mean()),
           "abs_err_low_over_high_rho_all": float(per_trait["abs_err_low_over_high_rho"].mean()),
           "strength_vs_rmcp_minus_group_cc": link}
    return tab, out


def severity_vs_coverage(PMc: pd.DataFrame, SC: pd.DataFrame, nominal: float = 0.90) -> tuple[pd.DataFrame, dict]:
    """Per trait cell: accuracy lost under group shift (Pearson r random CV minus leave-groups-out, models averaged) against
    the coverage deficit of each interval procedure (group protocol)."""
    pm = PMc[PMc.tag == "main"]
    a = pm[pm.protocol == "random"].groupby(["dataset", "trait"]).pearson_r.mean()
    b = pm[pm.protocol == "group"].groupby(["dataset", "trait"]).pearson_r.mean()
    d = (a - b).rename("delta_r")
    sc = SC[(SC.tag == "main") & (SC.protocol == "group") & SC.method.isin(["cv_rand", "grp", "gauss", "split", "pev", "grp_norm"])]
    cov = sc.groupby(["dataset", "trait", "method"]).coverage.mean().unstack() - nominal
    out = pd.concat([d, cov], axis=1).reset_index()
    res = {}
    for m in cov.columns:
        s = out[["delta_r", m]].dropna()
        r = spearmanr(s.delta_r, s[m])
        res[m] = {"spearman_delta_r_vs_coverage_minus_nominal": float(r.statistic), "p_unadjusted": float(r.pvalue), "n_cells": int(len(s)),
                  "min_coverage_minus_nominal": float(s[m].min()), "max_coverage_minus_nominal": float(s[m].max()),
                  "median_coverage_minus_nominal": float(s[m].median())}
    return out, {"note": "post hoc, exploratory; 14 trait cells, not independent", **res}


def cluster_alignment(cfg: dict) -> dict:
    """How well do SoyNAM genotype clusters (the 'cluster' shift scenario) coincide with the real families?"""
    from relcp.data.loaders import cluster_groups, load_dataset
    ds = load_dataset("soynam", cfg)
    k = cfg["generalization"]["cluster_k"]
    cl = cluster_groups(ds.X, k)
    t = pd.crosstab(np.asarray(ds.groups), cl)
    share = t.max(axis=1) / t.sum(axis=1)
    frac = t.div(t.sum(axis=1), axis=0)
    return {"n_families": int(t.shape[0]), "n_clusters": int(t.shape[1]),
            "median_share_of_family_in_modal_cluster": float(share.median()), "max_share_of_family_in_modal_cluster": float(share.max()),
            "families_with_90pct_in_one_cluster": int((share >= 0.9).sum()),
            "mean_clusters_per_family_ge5pct": float((frac >= 0.05).sum(axis=1).mean())}
