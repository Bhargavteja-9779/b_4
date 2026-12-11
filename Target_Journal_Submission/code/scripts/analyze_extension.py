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
    """Re-run check on the original panels (GBLUP/RKHS, seeds 0-4).

    The outer folds, the fitted predictors and the relatedness values must reproduce the stored original units exactly
    (same seeds).  The inner cross-fitting folds and the split-conformal partition are drawn with a random stream that
    includes the run tag ('main' vs 'ext'), so the *interval* procedures are re-randomised: their cell-level coverage
    and width are compared with the original run as a check of stability under re-randomisation.
    """
    raw = ROOT / "results" / "raw"
    worst_pred, worst_rho, n_cmp = 0.0, 0.0, 0
    for f in sorted((EXT / "raw").glob("ext__*.parquet")):
        if "__timing" in f.name or f.name.split("__")[1] not in OLD:
            continue
        o = raw / f.name.replace("ext__", "main__", 1)
        if not o.exists():
            continue
        a, b = pd.read_parquet(f, columns=["trait", "fold", "line_id", "yhat", "rho"]), pd.read_parquet(o, columns=["trait", "fold", "line_id", "yhat", "rho"])
        key = ["trait", "fold", "line_id"]
        a = a.assign(line_id=a.line_id.astype(str)).set_index(key).sort_index()
        b = b.assign(line_id=b.line_id.astype(str)).set_index(key).sort_index()
        if not a.index.equals(b.index):
            return {"error": f"index mismatch in {f.name}"}
        worst_pred = max(worst_pred, float(np.nanmax(np.abs(a["yhat"].values.astype(float) - b["yhat"].values.astype(float)))))
        worst_rho = max(worst_rho, float(np.nanmax(np.abs(a["rho"].values.astype(float) - b["rho"].values.astype(float)))))
        n_cmp += 1
    S0 = pd.read_csv(ROOT / "results" / "raw_results.csv")
    S0 = S0[(S0.tag == "main") & S0.model.isin(["gblup", "rkhs"]) & S0.dataset.isin(OLD)]
    k = ["dataset", "trait", "model", "protocol", "seed", "method"]
    M = S0.merge(S_ext[S_ext.tag == "ext"], on=k, suffixes=("_main", "_ext"))
    out = {"units_compared": n_cmp, "max_abs_diff_point_prediction": worst_pred, "max_abs_diff_relatedness": worst_rho,
           "n_method_cells_compared": int(len(M)), "by_method": {}}
    for m, g in M.groupby("method"):
        out["by_method"][m] = {"mean_abs_coverage_diff": float((g.coverage_main - g.coverage_ext).abs().mean()),
                               "max_abs_coverage_diff": float((g.coverage_main - g.coverage_ext).abs().max()),
                               "mean_rel_width_diff": float(((g.width_rel_main - g.width_rel_ext) / g.width_rel_main).abs().mean())}
    return out


def shift_index_table(tm: pd.DataFrame, CELL: pd.DataFrame) -> pd.DataFrame:
    t = tm[(tm.tag == "ext") & (tm.protocol == "group") & (tm.dataset != "maize_gg")].copy()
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
    E = SC[(SC.tag == "ext") & (SC.dataset != "maize_gg")]
    CELL = E.groupby(["dataset", "trait", "protocol", "method"], as_index=False).mean(numeric_only=True)   # predictors averaged
    CELL["gap"] = (CELL["coverage"] - NOM).abs()
    metrics: dict = {"n_records": int(len(df)), "n_cells_new": int(CELL[CELL.dataset.isin(NEW)][["dataset", "trait"]].drop_duplicates().shape[0]),
                     "n_cells_original": int(CELL[CELL.dataset.isin(OLD)][["dataset", "trait"]].drop_duplicates().shape[0])}
    metrics["determinism"] = determinism_check(S)
    print("determinism:", metrics["determinism"])

    ap = EXT / "audit" / "leakage_audit_extension.json"
    if ap.exists():
        a = json.loads(ap.read_text())
        t1 = pd.DataFrame([{"dataset": k, "lines": v["n_lines"], "markers": v["n_markers_after_qc"], "groups": v["n_groups"],
                            "group_kind": v["group_kind"], "group_size_min_med_max": "/".join(f"{x:g}" for x in v["group_sizes_min_median_max"]),
                            "traits": len(v["traits"]), "rel_within": v["mean_relationship_within_groups"],
                            "rel_between": v["mean_relationship_between_groups"],
                            "excluded_by_hygiene": (v.get("hygiene") or {}).get("n_excluded", 0)} for k, v in a.items()])
        md(t1, TABLES / "ext_table_datasets")
    # ---- point accuracy of the new panels (Pearson r within outer folds, averaged) -----------------------------------
    d0 = df[(df.tag == "ext") & (df.dataset != "maize_gg")]
    rr = (d0.groupby(["dataset", "trait", "model", "seed", "protocol", "fold"])
          .apply(lambda g: np.corrcoef(g["y"], g["yhat"])[0, 1] if g["y"].std() > 0 and g["yhat"].std() > 0 else np.nan, include_groups=False)
          .rename("r").reset_index())
    rc = rr.groupby(["dataset", "trait", "protocol"], as_index=False).r.mean()
    acc = rc.groupby(["dataset", "protocol"]).r.mean().unstack()
    acc["loss"] = acc["random"] - acc["group"]
    acc = acc.reset_index()
    md(acc, TABLES / "ext_table_accuracy")
    metrics["accuracy_by_panel"] = acc.to_dict(orient="records")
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
    # compact tables for the manuscript (group protocol)
    PLAB = {"wheat": "Wheat", "rice": "Rice", "soynam": "SoyNAM", "apple": "Apple", "pine": "Loblolly pine",
            "rdp1": "Rice diversity panel", "maize": "Maize"}
    pc = PAN[PAN.protocol == "group"].pivot_table(index="dataset", columns="method", values="coverage")[KEY]
    pc.insert(0, "n_cells", PAN[(PAN.protocol == "group") & (PAN.method == "grp")].set_index("dataset")["n_cells"])
    allc = CELL[(CELL.protocol == "group") & CELL.dataset.isin(NEW + OLD)].groupby("method").coverage.mean()
    pc = pc.reindex(OLD + NEW)
    pc.insert(0, "panel", [PLAB[d] for d in pc.index])
    pc.loc["all"] = ["All panels", int(pc["n_cells"].sum())] + [float(allc[m]) for m in KEY]
    md(pc.reset_index(drop=True), TABLES / "ext_table_panel_coverage")
    mm = OVR[(OVR.protocol == "group") & (OVR.cells == "all") & OVR.method.isin(KEY)].copy()
    mm["key"] = mm["method"]
    mm["method"] = mm["method"].map(LABEL)
    mm = mm.set_index("key").loc[KEY].reset_index()
    md(mm, TABLES / "ext_table_ext_main")

    # ---- weighted-conformal diagnostics ---------------------------------------------------------------------------
    T = tm[(tm.tag == "ext") & (tm.dataset != "maize_gg")].copy()
    T["ess_frac"] = T["diag_ess_pc"] / T["n_train"]
    DG = T.groupby(["dataset", "protocol"], as_index=False).agg(
        ess_frac_mean=("ess_frac", "mean"), ess_frac_min=("ess_frac", "min"), capped_wcp_rand=("diag_cap_wcp_rand", "mean"),
        capped_wcp_grp=("diag_cap_wcp_grp", "mean"), capped_wcp_rho=("diag_cap_wcp_rho", "mean"),
        folds_all_capped=("diag_cap_wcp_rand", lambda s: float((s >= 0.999).mean())))
    md(DG, TABLES / "ext_table_wcp_diagnostics")

    # ---- sensitivity: maize with the four published genetic groups (Amendment A2) ---------------------------------------
    GG = SC[(SC.tag == "ext") & (SC.dataset.isin(["maize", "maize_gg"]))]
    GG = GG.groupby(["dataset", "protocol", "method"], as_index=False).mean(numeric_only=True)
    GG = GG[GG.method.isin(KEY)]
    GG["abs_gap"] = (GG["coverage"] - NOM).abs()
    md(GG[["dataset", "protocol", "method", "coverage", "abs_gap", "width_rel", "iscore_rel"]], TABLES / "ext_table_maize_groups")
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
    # leave-one-panel-out check of the confirmatory tests N1 and N2 (cells within a panel share lines, so panels are the real replicates)
    lopo = []
    for ds in NEW:
        sel = [i for i in Gc.index if i[0] != ds]
        r1 = wilcoxon_one_sample(Gc.loc[sel, "cv_rand"].values, NOM, "less")
        r2 = wilcoxon_paired(Gg.loc[sel, "grp"].values, Gg.loc[sel, "cv_rand"].values, "less")
        lopo.append({"left_out": ds, "n_cells": len(sel), "N1_median_coverage": float(np.median(Gc.loc[sel, "cv_rand"])), "N1_p": r1["p"],
                     "N2_median_diff": r2["median_diff"], "N2_p": r2["p"]})
    pan = pd.DataFrame({"deficit_cv_rand": (Gc["cv_rand"] - NOM).groupby(level=0).mean(), "gap_cv_rand": Gg["cv_rand"].groupby(level=0).mean(),
                        "gap_grp": Gg["grp"].groupby(level=0).mean()})
    metrics["leave_one_panel_out"] = {"rows": lopo, "max_p_N1": float(max(r["N1_p"] for r in lopo)), "max_p_N2": float(max(r["N2_p"] for r in lopo)),
                                      "panels_with_smaller_gap_grp": int((pan["gap_grp"] < pan["gap_cv_rand"]).sum()), "n_new_panels": int(len(pan))}
    md(pd.DataFrame(lopo), TABLES / "ext_table_leave_one_panel_out")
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
        "R_min_new": float(new_si["R"].min()), "R_max_new": float(new_si["R"].max()),
        "R_min_original": float(old_si["R"].min()), "R_max_original": float(old_si["R"].max()),
        "deficit_min_new": float(new_si["deficit_cv_rand"].min()), "deficit_max_new": float(new_si["deficit_cv_rand"].max()),
        "n_R_le_105": int((SI["R"] <= 1.05).sum()), "mean_cov_cv_rand_R_le_105": float(SI.loc[SI["R"] <= 1.05, "cov_cv_rand"].mean()),
        "n_R_gt_120": int((SI["R"] > 1.20).sum()), "mean_cov_cv_rand_R_gt_120": float(SI.loc[SI["R"] > 1.20, "cov_cv_rand"].mean()),
        "max_gap_grp_R_gt_120": float(SI.loc[SI["R"] > 1.20, "gap_grp"].abs().max()),
        "max_cov_cv_rand_R_gt_120": float(SI.loc[SI["R"] > 1.20, "cov_cv_rand"].max()),
        "threshold_rule": None}
    # decision rule (descriptive): use cv_rand when R is small, group CC otherwise
    rule = {}
    for thr in (1.05, 1.10, 1.20):
        use_g = SI["R"] > thr
        cov = np.where(use_g, SI["cov_grp"], SI["cov_cv_rand"])
        rule[f"thr_{round(thr*100):d}"] = {"share_group_cc": float(use_g.mean()), "mean_abs_gap": float(np.abs(cov - NOM).mean()),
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

    # ---- group CV+ comparator (Amendment A4; descriptive, no test), real data -------------------------------------------
    cv = SC[(SC.tag == "cvp") & (SC.protocol == "group") & (SC.dataset != "maize_gg")]
    cvp_cell = None
    if len(cv):
        cvp_cell = cv.groupby(["dataset", "trait", "method"], as_index=False).mean(numeric_only=True)
        cvp_cell["abs_gap"] = (cvp_cell["coverage"] - NOM).abs()
        rows = []
        for ds, g in cvp_cell.groupby("dataset"):
            for m in ("cv_rand", "rand_cvp", "grp", "grp_cvp"):
                x = g[g.method == m]
                if len(x):
                    rows.append({"dataset": ds, "method": m, "n_cells": len(x), "coverage": x.coverage.mean(), "abs_gap": x.abs_gap.mean(),
                                 "width_rel": x.width_rel.mean(), "iscore_rel": x.iscore_rel.mean()})
        for label, dss in (("all", NEW + OLD), ("new", NEW), ("original", OLD)):
            g = cvp_cell[cvp_cell.dataset.isin(dss)]
            for m in ("cv_rand", "rand_cvp", "grp", "grp_cvp"):
                x = g[g.method == m]
                if len(x):
                    rows.append({"dataset": f"[{label} cells]", "method": m, "n_cells": len(x), "coverage": x.coverage.mean(),
                                 "abs_gap": x.abs_gap.mean(), "width_rel": x.width_rel.mean(), "iscore_rel": x.iscore_rel.mean()})
        CV = pd.DataFrame(rows)
        md(CV, TABLES / "ext_table_cvplus")
        pv = cvp_cell.pivot_table(index=["dataset", "trait"], columns="method", values=["coverage", "width_rel"])
        metrics["cvplus_real"] = {
            "table": CV.to_dict(orient="records"),
            "n_cells": int(len(pv)),
            "median_cov_diff_grpcvp_minus_grp": float(np.median(pv[("coverage", "grp_cvp")] - pv[("coverage", "grp")])),
            "max_abs_cov_diff_grpcvp_vs_grp": float(np.abs(pv[("coverage", "grp_cvp")] - pv[("coverage", "grp")]).max()),
            "median_width_ratio_grpcvp_over_grp": float(np.median(pv[("width_rel", "grp_cvp")] / pv[("width_rel", "grp")])),
            "seeds": sorted(int(s) for s in cv["seed"].unique()) if "seed" in cv else None}
    cp = EXT / "simulation_cvp.csv"
    if cp.exists():
        sc_ = pd.read_csv(cp)
        g = sc_.groupby(["scenario", "method"]).agg(coverage=("coverage", "mean"), width_rel=("width_rel", "mean"),
                                                    n_rep=("rep", "nunique")).reset_index()
        md(g, TABLES / "ext_table_simulation_cvplus")
        metrics["cvplus_simulation"] = g.to_dict(orient="records")
        pv_ = g.pivot_table(index="scenario", columns="method", values="coverage")
        pw_ = g.pivot_table(index="scenario", columns="method", values="width_rel")
        metrics["cvplus_simulation_summary"] = {
            "max_abs_cov_diff_grpcvp_vs_grp": float((pv_["grp_cvp"] - pv_["grp"]).abs().max()),
            "max_abs_cov_diff_randcvp_vs_cvrand": float((pv_["rand_cvp"] - pv_["cv_rand"]).abs().max()),
            "max_width_ratio_grpcvp_over_grp": float((pw_["grp_cvp"] / pw_["grp"]).max())}

    # ---- simulation ---------------------------------------------------------------------------------------------------
    sp = EXT / "simulation_results.csv"
    if sp.exists():
        sim = pd.read_csv(sp)
        g = sim.groupby(["scenario", "method"]).agg(coverage=("coverage", "mean"), se=("coverage", lambda s: s.std(ddof=1) / np.sqrt(len(s))),
                                                    width_rel=("width_rel", "mean"), group_cov_min=("group_cov_min", "mean"),
                                                    r=("pearson_r", "mean"), R=("shift_index", "mean"), n_rep=("rep", "nunique")).reset_index()
        md(g, TABLES / "ext_table_simulation")
        metrics["simulation"] = g.to_dict(orient="records")
        SLAB = [("pop_F002", "Subpopulations, F = 0.02"), ("pop_F010", "Subpopulations, F = 0.10"), ("pop_F025", "Subpopulations, F = 0.25"),
                ("fam_F010", "F2 families"), ("het_corr07", "Group-specific effects, correlation 0.7"),
                ("het_corr04", "Group-specific effects, correlation 0.4"), ("few_groups", "Only eight groups"),
                ("novel_F025", "Test groups more diverged"), ("control_random", "Random lines (control)")]
        pv = g.pivot_table(index="scenario", columns="method", values="coverage")
        pw = g.pivot_table(index="scenario", columns="method", values="width_rel")
        ex = g[g.method == "grp"].set_index("scenario")
        cs = pd.DataFrame({"scenario": [lab for _, lab in SLAB], "r": [ex.loc[k, "r"] for k, _ in SLAB], "R": [ex.loc[k, "R"] for k, _ in SLAB]})
        for m in KEY:
            cs[m] = [pv.loc[k, m] for k, _ in SLAB]
        cs["width_grp"] = [pw.loc[k, "grp"] for k, _ in SLAB]
        cs["width_wcp_rand"] = [pw.loc[k, "wcp_rand"] for k, _ in SLAB]
        md(cs, TABLES / "ext_table_sim_compact")
        exch = [k for k, _ in SLAB if k not in ("novel_F025", "control_random")]
        gg = g[g.method == "grp"].set_index("scenario")
        cc = g[g.method == "cv_rand"].set_index("scenario")
        metrics["simulation_summary"] = {
            "n_exchangeable_scenarios": len(exch),
            "grp_cov_min_exch": float(gg.loc[exch, "coverage"].min()), "grp_cov_max_exch": float(gg.loc[exch, "coverage"].max()),
            "grp_cov_mean_exch": float(gg.loc[exch, "coverage"].mean()),
            "grp_se_max": float(gg["se"].max()), "cv_rand_cov_min": float(cc["coverage"].min()),
            "grp_cov_novel": float(gg.loc["novel_F025", "coverage"]), "cv_rand_cov_novel": float(cc.loc["novel_F025", "coverage"]),
            "grp_cov_control": float(gg.loc["control_random", "coverage"]),
            "n_rep": int(g["n_rep"].max()),
            "rmcp_vs_grp_max_abs_diff": float((g[g.method == "grp_norm"].set_index("scenario")["coverage"] - gg["coverage"]).abs().max()),
            "wcp_rand_cov_min_distinct": float(g[(g.method == "wcp_rand") & ~g.scenario.isin(["pop_F002", "control_random"])]["coverage"].min()),
            "wcp_rand_cov_max_distinct": float(g[(g.method == "wcp_rand") & ~g.scenario.isin(["pop_F002", "control_random"])]["coverage"].max()),
            "spearman_R_vs_cv_rand_deficit_scenarios": float(stats.spearmanr(
                [gg.loc[k, "R"] for k in cc.index], [cc.loc[k, "coverage"] for k in cc.index]).statistic),
            "spearman_R_vs_cv_rand_coverage_replicates": float(stats.spearmanr(sim[sim.method == "cv_rand"]["shift_index"], sim[sim.method == "cv_rand"]["coverage"]).statistic),
            "n_replicates": int(len(sim[sim.method == "cv_rand"]))}
        vp = EXT / "simulation_wcp_variants.csv"
        if vp.exists():
            v = pd.read_csv(vp)
            gv = v.groupby(["variant", "scenario", "method"]).agg(coverage=("coverage", "mean"), width_rel=("width_rel", "mean"),
                                                                 n_rep=("rep", "nunique")).reset_index()
            fr = sim[sim.method.isin(["wcp_rand", "wcp_grp", "wcp_rho"])].groupby(["scenario", "method"]).agg(
                coverage=("coverage", "mean"), width_rel=("width_rel", "mean"), n_rep=("rep", "nunique")).reset_index()
            fr["variant"] = "frozen"
            gv = pd.concat([fr, gv])
            md(gv[["variant", "scenario", "method", "n_rep", "coverage", "width_rel"]], TABLES / "ext_table_simulation_wcp_variants")
            metrics["simulation_wcp_variants"] = gv.to_dict(orient="records")

    (EXT / "metrics_extension.json").write_text(json.dumps(metrics, indent=1, default=float))
    (EXT / "statistics_extension.json").write_text(json.dumps(out, indent=1, default=float))
    rows = []
    for tt in out["tests"]:
        if "spearman" in tt:
            stat, kind = tt["spearman"], "Spearman correlation"
        elif "median_diff" in tt:
            stat, kind = tt["median_diff"], "median paired difference"
        else:
            stat, kind = tt["median"], "median cell coverage"
        rows.append({"family": tt["family"], "test": tt["name"], "n": tt.get("n_pairs", tt.get("n")), "statistic": stat, "statistic_type": kind,
                     "rank_biserial": tt.get("rank_biserial", float("nan")), "p": tt["p"], "p_holm": tt["p_holm"]})
    md(pd.DataFrame(rows).fillna(""), TABLES / "ext_table_statistics", floatfmt=".4f")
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
