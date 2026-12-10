#!/usr/bin/env python
"""Analysis of the extension study: tables, statistics and figures (every number in the extension text originates here).

Inputs : results/extension/raw (ext__* units, wcps* sensitivity units), results/extension/simulation_results.csv,
         results/raw (original units, for the determinism check).
Outputs: tables/ext_*.csv|md, results/extension/{raw_results_extension.csv, metrics_extension.json,
         statistics_extension.json}, figures/figE*.png|pdf.
Design: supplementary/extension_preregistration.md (families N, W, S; Holm within family).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import cell_means, load_raw, md  # noqa: E402
from relcp.evaluation.metrics import summarize  # noqa: E402
from relcp.statistics.tests import bootstrap_ci, holm, wilcoxon_one_sample, wilcoxon_paired  # noqa: E402
from relcp.utils.config import SUBMISSION_ROOT  # noqa: E402

ROOT = SUBMISSION_ROOT
EXT = ROOT / "results" / "extension"
TABLES, FIGS = ROOT / "tables", ROOT / "figures"
NEW, OLD = ["apple", "pine", "rdp1", "maize"], ["wheat", "rice", "soynam"]
NOM = 0.90
LABEL = {"gauss": "Gaussian plug-in", "pev": "Model-based PEV", "split": "Split conformal (random)",
         "cv_rand": "Cross-conformal (random)", "rand_norm": "Random cross-fit + scale", "grp": "Group cross-conformal",
         "grp_norm": "RM-CP (relatedness-scaled)", "grp_norm_naive": "RM-CP, in-sample scale", "grp_mond": "Group + Mondrian bins",
         "wcp_rand": "Weighted CP (random scores)", "wcp_grp": "Weighted CP (group scores)", "wcp_rho": "Weighted CP (relatedness)"}
KEY = ["cv_rand", "grp", "grp_norm", "wcp_rand", "wcp_grp", "wcp_rho"]


# --------------------------------------------------------------------------------------------------------------
def determinism_check(S_ext: pd.DataFrame) -> dict:
    """The unweighted procedures of the extension runs on the original panels must reproduce the stored original units."""
    raw = ROOT / "results" / "raw"
    worst, n_cmp, per = 0.0, 0, {}
    meths = ["gauss", "pev", "split", "cv_rand", "grp", "grp_norm", "grp_norm_naive", "grp_mond", "rand_norm"]
    for f in sorted((EXT / "raw").glob("ext__*.parquet")):
        if "__timing" in f.name or f.name.split("__")[1] not in OLD:
            continue
        o = raw / f.name.replace("ext__", "main__", 1)
        if not o.exists():
            continue
        a, b = pd.read_parquet(f), pd.read_parquet(o)
        key = ["trait", "fold", "line_id"]
        a = a.assign(line_id=a.line_id.astype(str)).set_index(key).sort_index()
        b = b.assign(line_id=b.line_id.astype(str)).set_index(key).sort_index()
        if not a.index.equals(b.index):
            per[f.name] = "index mismatch"
            continue
        d = 0.0
        for m in meths:
            for pre in ("lo_", "hi_"):
                c = pre + m
                if c in a and c in b and a[c].notna().any():
                    d = max(d, float(np.nanmax(np.abs(a[c].values.astype(float) - b[c].values.astype(float)))))
        d = max(d, float(np.nanmax(np.abs(a["yhat"].values.astype(float) - b["yhat"].values.astype(float)))))
        worst = max(worst, d)
        n_cmp += 1
    return {"units_compared": n_cmp, "max_abs_difference_interval_or_prediction": worst, "mismatches": per}


def shift_index_table(tm: pd.DataFrame, CELL: pd.DataFrame) -> pd.DataFrame:
    t = tm[(tm.tag == "ext") & (tm.protocol == "group")].copy()
    t["R"] = t["diag_q_group"] / t["diag_q_rand"]
    R = t.groupby(["dataset", "trait"], as_index=False)["R"].mean()
    c = CELL[(CELL.protocol == "group") & (CELL.method == "cv_rand")][["dataset", "trait", "coverage"]].rename(
        columns={"coverage": "cov_cv_rand"})
    g = CELL[(CELL.protocol == "group") & (CELL.method == "grp")][["dataset", "trait", "coverage"]].rename(
        columns={"coverage": "cov_grp"})
    T = R.merge(c).merge(g)
    T["deficit_cv_rand"] = T["cov_cv_rand"] - NOM
    T["gap_grp"] = T["cov_grp"] - NOM
    T["log_R"] = np.log(T["R"])
    T["panel_set"] = np.where(T["dataset"].isin(NEW), "new", "original")
    return T


# --------------------------------------------------------------------------------------------------------------
def main() -> None:
    TABLES.mkdir(exist_ok=True)
    FIGS.mkdir(exist_ok=True)
    df, tm = load_raw(EXT / "raw")
    print(f"loaded {len(df):,} per-line records")
    S = summarize(df)
    S.to_csv(EXT / "raw_results_extension.csv", index=False)
    SC = cell_means(S)                                    # seeds averaged
    E = SC[SC.tag == "ext"]
    CELL = E.groupby(["dataset", "trait", "protocol", "method"], as_index=False).mean(numeric_only=True)   # predictors averaged
    CELL["gap"] = (CELL["coverage"] - NOM).abs()
    metrics: dict = {"n_records": int(len(df)), "n_cells_new": int(CELL[CELL.dataset.isin(NEW)][["dataset", "trait"]].drop_duplicates().shape[0]),
                     "n_cells_original": int(CELL[CELL.dataset.isin(OLD)][["dataset", "trait"]].drop_duplicates().shape[0])}
    metrics["determinism"] = determinism_check(S)
    print("determinism:", metrics["determinism"])

    # ---- descriptive table: per panel, group protocol and random protocol --------------------------------------
    rows = []
    for proto in ("group", "random"):
        for ds, g in CELL[CELL.protocol == proto].groupby("dataset"):
            for m in KEY:
                x = g[g.method == m]
                rows.append({"protocol": proto, "dataset": ds, "method": m, "n_cells": len(x), "coverage": x.coverage.mean(),
                             "abs_gap": x.gap.mean(), "width_rel": x.width_rel.mean(), "iscore_rel": x.iscore_rel.mean(),
                             "min_cell_coverage": x.coverage.min(), "max_cell_coverage": x.coverage.max()})
    PAN = pd.DataFrame(rows)
    md(PAN, TABLES / "ext_table_panels")
    # ---- overall (all 27 cells and the 13 new cells) ----------------------------------------------------------------
    rows = []
    for proto in ("group", "random"):
        for label, dss in (("all", NEW + OLD), ("new", NEW), ("original", OLD)):
            g = CELL[(CELL.protocol == proto) & CELL.dataset.isin(dss)]
            for m in KEY + ["gauss", "pev", "split", "grp_mond", "rand_norm"]:
                x = g[g.method == m]
                if len(x):
                    lo, hi = bootstrap_ci(x.coverage.values - NOM)
                    rows.append({"protocol": proto, "cells": label, "method": m, "n_cells": len(x), "coverage": x.coverage.mean(),
                                 "cov_minus_nominal_ci_lo": lo, "cov_minus_nominal_ci_hi": hi, "abs_gap": x.gap.mean(),
                                 "width_rel": x.width_rel.mean(), "iscore_rel": x.iscore_rel.mean(),
                                 "n_within_0.03": int((x.gap <= 0.03).sum())})
    OVR = pd.DataFrame(rows)
    md(OVR, TABLES / "ext_table_overall")
    metrics["overall"] = OVR.to_dict(orient="records")

    # ---- weighted-conformal diagnostics ---------------------------------------------------------------------------
    T = tm[tm.tag == "ext"].copy()
    T["ess_frac"] = T["diag_ess_pc"] / T["n_train"]
    DG = T.groupby(["dataset", "protocol"], as_index=False).agg(
        ess_frac_mean=("ess_frac", "mean"), ess_frac_min=("ess_frac", "min"), capped_wcp_rand=("diag_cap_wcp_rand", "mean"),
        capped_wcp_grp=("diag_cap_wcp_grp", "mean"), capped_wcp_rho=("diag_cap_wcp_rho", "mean"),
        folds_all_capped=("diag_cap_wcp_rand", lambda s: float((s >= 0.999).mean())))
    md(DG, TABLES / "ext_table_wcp_diagnostics")

    # ---- statistics ---------------------------------------------------------------------------------------------------
    out: dict = {"tests": [], "notes": {"unit": "trait cell (dataset x trait), predictors GBLUP and RKHS averaged, seeds averaged",
                                        "multiplicity": "Holm within family (N: 3 tests, W: 3, S: 2)",
                                        "design": "supplementary/extension_preregistration.md"}}

    def piv(proto, dss, col):
        d = CELL[(CELL.protocol == proto) & CELL.dataset.isin(dss)].pivot_table(index=["dataset", "trait"], columns="method", values=col)
        return d

    Gc, Gg = piv("group", NEW, "coverage"), piv("group", NEW, "gap")
    fam = []
    r = wilcoxon_one_sample(Gc["cv_rand"].values, NOM, "less")
    r["effect_median_cov_minus_nominal"] = float(np.median(Gc["cv_rand"] - NOM))
    fam.append(("N", "N1 cv_rand coverage < 0.90 (new cells)", r))
    r = wilcoxon_paired(Gg["grp"].values, Gg["cv_rand"].values, "less")
    fam.append(("N", "N2 |gap| group CC < |gap| cv_rand (new cells)", r))
    r = wilcoxon_paired(Gg["grp"].values, Gg["grp_norm"].values, "less")      # H0: RM-CP not better; reject if grp smaller? see note
    r["note"] = "alternative 'less' = group CC has the smaller |gap|; RM-CP better would be a positive median difference"
    fam.append(("N", "N3 |gap| group CC vs RM-CP (new cells)", r))
    Ga = piv("group", NEW + OLD, "gap")
    for m in ("wcp_rand", "wcp_grp", "wcp_rho"):
        fam.append(("W", f"W group CC vs {m} (all cells)", wilcoxon_paired(Ga["grp"].values, Ga[m].values, "two-sided")))
    SI = shift_index_table(tm, CELL)
    new_si, old_si = SI[SI.panel_set == "new"], SI[SI.panel_set == "original"]
    rs = stats.spearmanr(new_si["log_R"], new_si["deficit_cv_rand"], alternative="less")
    fam.append(("S", "S1 Spearman(log R, cv_rand deficit) < 0 (new cells)",
                {"n": int(len(new_si)), "spearman": float(rs.statistic), "p": float(rs.pvalue)}))
    b1, b0 = np.polyfit(old_si["log_R"], old_si["deficit_cv_rand"], 1)
    pred = b0 + b1 * new_si["log_R"].values
    e_fit = np.abs(new_si["deficit_cv_rand"].values - pred)
    e_const = np.abs(new_si["deficit_cv_rand"].values - old_si["deficit_cv_rand"].mean())
    r = wilcoxon_paired(e_const, e_fit, "greater")
    r.update(mae_fit=float(e_fit.mean()), mae_constant=float(e_const.mean()), slope=float(b1), intercept=float(b0))
    fam.append(("S", "S2 shift-index fit beats constant deficit on new cells", r))
    for f in ("N", "W", "S"):
        items = [x for x in fam if x[0] == f]
        adj = holm([i[2].get("p", np.nan) for i in items])
        for (fa, nm, res), a in zip(items, adj):
            out["tests"].append({"family": fa, "name": nm, **res, "p_holm": a})
    SI.to_csv(EXT / "shift_index_cells.csv", index=False)
    md(SI.round(4), TABLES / "ext_table_shift_index")
    metrics["shift_index"] = {
        "spearman_original": float(stats.spearmanr(old_si["log_R"], old_si["deficit_cv_rand"]).statistic),
        "spearman_all": float(stats.spearmanr(SI["log_R"], SI["deficit_cv_rand"]).statistic),
        "n_cells": int(len(SI)), "slope_original_fit": float(b1), "intercept_original_fit": float(b0),
        "spearman_group_cc_gap_vs_logR_all": float(stats.spearmanr(SI["log_R"], SI["gap_grp"]).statistic),
        "threshold_rule": None}
    # decision rule (descriptive): use cv_rand when R is small, group CC otherwise
    rule = {}
    for thr in (1.05, 1.10, 1.20):
        use_g = SI["R"] > thr
        cov = np.where(use_g, SI["cov_grp"], SI["cov_cv_rand"])
        rule[str(thr)] = {"share_group_cc": float(use_g.mean()), "mean_abs_gap": float(np.abs(cov - NOM).mean()),
                          "mean_abs_gap_always_group_cc": float(np.abs(SI["cov_grp"] - NOM).mean()),
                          "mean_abs_gap_always_cv_rand": float(np.abs(SI["cov_cv_rand"] - NOM).mean())}
    metrics["shift_index"]["decision_rule"] = rule

    # ---- shares of cells within tolerance, per method (group protocol) ------------------------------------------------
    # ---- WCP sensitivity (original panels, GBLUP, seeds 0-1; frozen setting taken from the main extension run) ------------
    sens = SC[SC.tag.str.startswith("wcps") & (SC.protocol == "group")]
    if len(sens):
        base = SC[(SC.tag == "ext") & (SC.protocol == "group") & (SC.model == "gblup") & SC.method.isin(["wcp_rand", "wcp_grp", "wcp_rho", "grp", "cv_rand"])]
        keep = sens[["dataset", "trait"]].drop_duplicates()
        base = base.merge(keep)
        base = base.assign(tag="wcps_frozen")
        labels = {"wcps0": "5 coordinates, C=1", "wcps1": "20 coordinates, C=1", "wcps2": "10 coordinates, C=0.1",
                  "wcps3": "10 coordinates, C=10", "wcps4": "10 coordinates, C=0.01", "wcps5": "probabilities clipped to [0.1, 0.9]", "wcps_frozen": "10 coordinates, C=1 (frozen)"}
        A = pd.concat([sens, base])
        A = A[A.method.isin(["cv_rand", "grp", "wcp_rand", "wcp_grp", "wcp_rho"])]
        g = A.groupby(["tag", "method"], as_index=False).agg(coverage=("coverage", "mean"), width_rel=("width_rel", "mean"),
                                                            n_cells=("trait", "size"))
        g["setting"] = g["tag"].map(labels)
        g["abs_gap"] = (g["coverage"] - NOM).abs()
        md(g[["setting", "method", "n_cells", "coverage", "abs_gap", "width_rel"]].sort_values(["method", "setting"]),
           TABLES / "ext_table_wcp_sensitivity")
        metrics["wcp_sensitivity"] = g.to_dict(orient="records")

    # ---- simulation ---------------------------------------------------------------------------------------------------
    sp = EXT / "simulation_results.csv"
    if sp.exists():
        sim = pd.read_csv(sp)
        g = sim.groupby(["scenario", "method"]).agg(coverage=("coverage", "mean"), se=("coverage", lambda s: s.std(ddof=1) / np.sqrt(len(s))),
                                                    width_rel=("width_rel", "mean"), group_cov_min=("group_cov_min", "mean"),
                                                    r=("pearson_r", "mean"), R=("shift_index", "mean"), n_rep=("rep", "nunique")).reset_index()
        md(g, TABLES / "ext_table_simulation")
        metrics["simulation"] = g.to_dict(orient="records")

    (EXT / "metrics_extension.json").write_text(json.dumps(metrics, indent=1, default=float))
    (EXT / "statistics_extension.json").write_text(json.dumps(out, indent=1, default=float))
    md(pd.DataFrame([{k: v for k, v in t.items() if k in ("family", "name", "n", "n_pairs", "median_diff", "median", "spearman",
                                                           "p", "p_holm", "rank_biserial", "mae_fit", "mae_constant")}
                     for t in out["tests"]]), TABLES / "ext_table_statistics", floatfmt=".4f")
    try:
        from relcp.visualization import figures_ext
        figures_ext.make_all(CELL, SI, sim if sp.exists() else None, DG)
    except Exception as e:  # figures must never hide the numeric results
        import traceback
        traceback.print_exc()
        print("figure generation failed:", e)
    print("extension analysis finished")


if __name__ == "__main__":
    main()
