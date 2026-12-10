#!/usr/bin/env python
"""Analysis stage: metrics, statistics, tables and figures - every manuscript number originates here.

Outputs (full mode): results/raw_results.csv, results/metrics.json, results/statistics.json, tables/*.csv|md,
figures/*.png|pdf.  Nothing is typed by hand: manuscript tables/numbers are read from these files.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.evaluation.metrics import methods_in, per_fold_coverage, point_metrics, summarize  # noqa: E402
from relcp.statistics.tests import (bootstrap_ci, cluster_bootstrap_coverage, holm,  # noqa: E402
                                    wilcoxon_one_sample, wilcoxon_paired)
from relcp.utils.config import load_config  # noqa: E402
from relcp.utils.paths import get_paths  # noqa: E402

LABEL = {
    "gauss": "Gaussian plug-in", "pev": "Model-based PEV", "split": "Split conformal (random)",
    "cv_rand": "Cross-conformal (random)", "rand_norm": "Random cross-fit + scale",
    "grp": "Group cross-conformal", "grp_norm": "RM-CP (relatedness-scaled)", "grp_norm_naive": "RM-CP, in-sample scale",
    "grp_mond": "Group + Mondrian bins",
}
BASELINES = ["gauss", "pev", "split", "cv_rand"]
ABLATION = ["grp_norm_naive", "grp", "grp_mond", "rand_norm", "cv_rand"]
MODELS = ["gblup", "rkhs", "lgbm", "mlp"]
ALPHA_NOM = 0.90


# --------------------------------------------------------------------------------------------------------------
def load_raw(raw: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    files = sorted(p for p in raw.glob("*.parquet") if "__timing" not in p.name)
    tfiles = sorted(raw.glob("*__timing.parquet"))
    df = pd.concat([pd.read_parquet(p) for p in files], ignore_index=True)
    tm = pd.concat([pd.read_parquet(p) for p in tfiles], ignore_index=True)
    for c in ("dataset", "trait", "model", "protocol", "tag", "group", "line_id"):
        df[c] = df[c].astype(str)
    return df, tm


def cell_means(S: pd.DataFrame, extra=()) -> pd.DataFrame:
    """Average the seeds: one row per (dataset, trait, model, protocol, tag, method)."""
    keys = ["dataset", "trait", "model", "protocol", "tag", "method", *extra]
    num = S.select_dtypes("number").columns.difference(["seed"])
    return S.groupby(keys, as_index=False)[list(num)].mean()


def md(df: pd.DataFrame, path: Path, floatfmt=".3f") -> None:
    path.with_suffix(".csv").write_text(df.to_csv(index=False))
    path.with_suffix(".md").write_text(df.to_markdown(index=False, floatfmt=floatfmt))


def ci_str(x, B=5000) -> tuple[float, float, float]:
    lo, hi = bootstrap_ci(x, B=B)
    return float(np.mean(x)), lo, hi


# --------------------------------------------------------------------------------------------------------------
def selection_metrics(df: pd.DataFrame, frac: float = 0.10) -> pd.DataFrame:
    """Decision-level evaluation: realised value of the top-`frac` lines of each held-out fold when ranking by the
    point prediction versus a lower prediction bound (RM-CP, Mondrian, PEV)."""
    rows = []
    mean_sd = df.groupby(["dataset", "trait"])["y"].agg(["mean", "std", "median"])
    scorers = {"point": "yhat", "rmcp_lower": "lo_grp_norm", "mondrian_lower": "lo_grp_mond", "pev_lower": "lo_pev",
               "cvrand_lower": "lo_cv_rand"}
    for k, g in df.groupby(["dataset", "trait", "model", "protocol", "seed", "tag", "fold"], sort=False):
        ds, tr = k[0], k[1]
        mu, sd, med = mean_sd.loc[(ds, tr)]
        z = (g["y"].values - mu) / sd
        n = len(g)
        kk = max(1, int(round(frac * n)))
        for name, col in scorers.items():
            if col not in g or g[col].isna().all():
                continue
            top = np.argsort(-g[col].values.astype(float))[:kk]
            rows.append({"dataset": ds, "trait": tr, "model": k[2], "protocol": k[3], "seed": k[4], "tag": k[5], "fold": k[6],
                         "scorer": name, "mean_z": z[top].mean(), "bad_rate": float(np.mean(g["y"].values[top] < med))})
    return pd.DataFrame(rows)


def efficiency_table(tm: pd.DataFrame) -> pd.DataFrame:
    t = tm[tm.tag == "main"].copy()
    for c in ("crossfit_random", "crossfit_group", "split", "intervals"):
        if c not in t:
            t[c] = 0.0
    t = t.fillna(0.0)
    t["cost_point_only"] = t["fit_outer"]
    t["cost_split"] = t["fit_outer"] + t["split"]
    t["cost_cvrand"] = t["fit_outer"] + t["crossfit_random"]
    t["cost_rmcp"] = t["fit_outer"] + t["crossfit_group"] + t["intervals"]
    g = t.groupby(["dataset", "model", "protocol"], as_index=False)[
        ["n_train", "fit_outer", "crossfit_random", "crossfit_group", "intervals", "split", "cost_point_only", "cost_split",
         "cost_cvrand", "cost_rmcp"]].mean()
    g["rmcp_over_point_x"] = g["cost_rmcp"] / g["cost_point_only"]
    g["rmcp_over_cvrand_x"] = g["cost_rmcp"] / g["cost_cvrand"]
    return g


# --------------------------------------------------------------------------------------------------------------
def main(mode: str = "full") -> None:
    cfg = load_config(mode)
    P = get_paths(mode)
    proposed = cfg["uq"]["proposed"]
    df, tm = load_raw(P["raw"])
    print(f"loaded {len(df):,} per-line records from {df.groupby(['dataset','model','protocol','seed','tag']).ngroups} units")

    S = summarize(df)
    PM = point_metrics(df)
    S.to_csv(P["results"] / "raw_results.csv", index=False)
    PM.to_csv(P["results"] / "point_metrics.csv", index=False)
    SC = cell_means(S)
    PMc = PM.groupby(["dataset", "trait", "model", "protocol", "tag"], as_index=False).mean(numeric_only=True)

    metrics: dict = {"n_records": int(len(df)), "proposed": proposed, "alpha": cfg["study"]["alpha"],
                     "n_trait_cells": int(SC[SC.tag == "main"][["dataset", "trait"]].drop_duplicates().shape[0]),
                     "n_datasets": int(SC[SC.tag == "main"]["dataset"].nunique())}
    stats_out: dict = {"tests": [], "notes": {
        "unit": "one (dataset, trait) cell per model, seeds averaged (seeds are repeated measurements, not independent)",
        "multiplicity": "Holm-Bonferroni within each hypothesis family",
        "caveat": "cells from the same dataset share lines and population structure; p-values describe consistency across "
                  "traits/datasets studied here and do not support inference to arbitrary populations"}}

    def add_test(fam, name, res, rationale, assumptions, unit, extra=None):
        stats_out["tests"].append({"family": fam, "name": name, "rationale": rationale, "assumptions": assumptions,
                                   "unit": unit, **res, **(extra or {})})

    main_g = SC[(SC.tag == "main") & (SC.protocol == "group")]
    main_r = SC[(SC.tag == "main") & (SC.protocol == "random")]
    for c in (main_g, main_r):
        c = c.assign(gap=(c.coverage - ALPHA_NOM).abs())

    # ---------------- table 2: point accuracy (H1) -------------------------------------------------------
    pm = PMc[PMc.tag == "main"]
    t2 = pm.groupby(["dataset", "model", "protocol"], as_index=False)[["pearson_r", "rmse_rel", "rho_mean"]].mean()
    t2w = t2.pivot_table(index=["dataset", "model"], columns="protocol", values=["pearson_r", "rmse_rel", "rho_mean"]).round(4)
    t2w.columns = [f"{a}_{b}" for a, b in t2w.columns]
    t2w = t2w.reset_index()
    md(t2w, P["tables"] / "table2_point_accuracy")
    h1 = []
    for m in MODELS:
        a = pm[(pm.model == m) & (pm.protocol == "random")].set_index(["dataset", "trait"])["pearson_r"]
        b = pm[(pm.model == m) & (pm.protocol == "group")].set_index(["dataset", "trait"])["pearson_r"]
        j = a.index.intersection(b.index)
        if len(j):
            res = wilcoxon_paired(a.loc[j].values, b.loc[j].values, alternative="greater")
            h1.append((m, res))
    adj = holm([r["p"] for _, r in h1])
    for (m, res), p in zip(h1, adj):
        add_test("H1_accuracy_loss_under_shift", f"{m}: Pearson r random-CV vs leave-group-out", res,
                 "paired comparison of predictive ability on the same trait cells under the two protocols",
                 "paired differences symmetric about the median under H0; cells treated as exchangeable", "dataset x trait",
                 {"p_holm": p, "alternative": "random > group"})
    metrics["accuracy"] = {"mean_r_random": float(pm[pm.protocol == "random"].pearson_r.mean()),
                           "mean_r_group": float(pm[pm.protocol == "group"].pearson_r.mean()),
                           "by_model": {m: {"r_random": float(pm[(pm.model == m) & (pm.protocol == "random")].pearson_r.mean()),
                                            "r_group": float(pm[(pm.model == m) & (pm.protocol == "group")].pearson_r.mean())}
                                        for m in MODELS if (pm.model == m).any()}}

    # ---------------- table 3: interval validity (main, group protocol + random control) -------------------
    def method_table(sc: pd.DataFrame) -> pd.DataFrame:
        rows = []
        for m in [x for x in LABEL if x in set(sc.method)]:
            s = sc[sc.method == m]
            # average over models within a trait cell first: unit = (dataset, trait)
            per_trait = s.groupby(["dataset", "trait"]).mean(numeric_only=True)
            row = {"method": LABEL[m], "key": m, "n_cells": len(per_trait)}
            for col, name in (("coverage", "coverage"), ("bin_gap_mean", "cond_gap_mean"), ("cov_low_rho", "cov_lowest_rho_quintile"),
                              ("width_rel", "width_rel"), ("iscore_rel", "interval_score_rel")):
                mu, lo, hi = ci_str(per_trait[col].values)
                row[name] = mu
                row[name + "_lo"], row[name + "_hi"] = lo, hi
            row["abs_cov_gap"] = float((per_trait.coverage - ALPHA_NOM).abs().mean())
            rows.append(row)
        return pd.DataFrame(rows)

    t3g, t3r = method_table(main_g), method_table(main_r)
    md(t3g, P["tables"] / "table3_intervals_group_shift")
    md(t3r, P["tables"] / "table3b_intervals_random_control")
    by_model = (main_g.groupby(["model", "method"], as_index=False)[["coverage", "bin_gap_mean", "cov_low_rho", "width_rel",
                                                                     "iscore_rel"]].mean())
    by_model["method"] = by_model["method"].map(LABEL)
    md(by_model, P["tables"] / "tableS1_intervals_group_by_model")
    by_ds = (main_g.groupby(["dataset", "method"], as_index=False)[["coverage", "bin_gap_mean", "cov_low_rho", "width_rel"]].mean())
    by_ds["method"] = by_ds["method"].map(LABEL)
    md(by_ds, P["tables"] / "tableS2_intervals_group_by_dataset")
    metrics["intervals_group"] = {r["key"]: {k: float(r[k]) for k in ("coverage", "cond_gap_mean", "cov_lowest_rho_quintile",
                                                                       "width_rel", "interval_score_rel", "abs_cov_gap")}
                                  for _, r in t3g.iterrows()}
    metrics["intervals_random_control"] = {r["key"]: {k: float(r[k]) for k in ("coverage", "cond_gap_mean", "width_rel")}
                                           for _, r in t3r.iterrows()}

    # ---------------- hypothesis tests H2-H5 ------------------------------------------------------------
    def vec(sc, method, model, col):
        s = sc[(sc.method == method) & (sc.model == model)].set_index(["dataset", "trait"])[col]
        return s

    fam = []
    for m in BASELINES:  # H2: under-coverage of baselines under shift
        for mod in MODELS:
            v = vec(main_g, m, mod, "coverage")
            if len(v) >= 6:
                fam.append((m, mod, wilcoxon_one_sample(v.values, ALPHA_NOM, "less")))
    adj = holm([r["p"] for *_, r in fam])
    for (m, mod, r), p in zip(fam, adj):
        add_test("H2_baseline_undercoverage_under_shift", f"{LABEL[m]} / {mod}: coverage < 0.90", r,
                 "one-sided one-sample Wilcoxon on (coverage - 0.90) across trait cells", "symmetric distribution of cell "
                 "coverage about its median", "dataset x trait", {"p_holm": p, "alternative": "coverage < 0.90"})
    metrics["undercoverage_cells"] = {m: float((main_g[main_g.method == m].coverage < 0.88).mean()) for m in BASELINES + [proposed, "grp", "grp_mond"]
                                      if (main_g.method == m).any()}

    for fam_id, col, desc in (("H3_marginal_validity", "gap", "|coverage - 0.90|"),
                              ("H4_conditional_validity", "bin_gap_mean", "mean |coverage - 0.90| over relatedness quintiles"),
                              ("H5_width_cost", "width_rel", "mean interval width / SD(y)")):
        fam, rows = [], []
        for ref in (BASELINES if fam_id != "H5_width_cost" else ["cv_rand", "grp", "split"]):
            for mod in MODELS:
                a = main_g.assign(gap=(main_g.coverage - ALPHA_NOM).abs())
                va, vb = vec(a, proposed, mod, col), vec(a, ref, mod, col)
                j = va.index.intersection(vb.index)
                if len(j) >= 6:
                    alt = "less" if fam_id != "H5_width_cost" else "two-sided"
                    fam.append((ref, mod, wilcoxon_paired(va.loc[j].values, vb.loc[j].values, alternative=alt), alt))
        adj = holm([r["p"] for *_, r, _ in fam])
        for (ref, mod, r, alt), p in zip(fam, adj):
            add_test(fam_id, f"RM-CP vs {LABEL[ref]} / {mod}: {desc}", r,
                     f"paired Wilcoxon signed-rank on {desc} across trait cells (proposed - comparator)",
                     "symmetric paired differences; cells exchangeable", "dataset x trait",
                     {"p_holm": p, "alternative": alt})

    # ---------------- ablation -------------------------------------------------------------------------
    ab_rows, ab_tests = [], []
    gg = main_g.assign(gap=(main_g.coverage - ALPHA_NOM).abs())
    per_trait = gg.groupby(["method", "dataset", "trait"], as_index=False).mean(numeric_only=True)
    for m in [proposed] + ABLATION:
        s = per_trait[per_trait.method == m]
        if s.empty:
            continue
        ab_rows.append({"variant": LABEL[m], "key": m, "coverage": s.coverage.mean(), "abs_cov_gap": s.gap.mean(),
                        "cond_gap_mean": s.bin_gap_mean.mean(), "cov_lowest_rho_quintile": s.cov_low_rho.mean(),
                        "width_rel": s.width_rel.mean(), "interval_score_rel": s.iscore_rel.mean()})
        if m != proposed:
            for col in ("gap", "bin_gap_mean", "iscore_rel"):
                va = per_trait[per_trait.method == proposed].set_index(["dataset", "trait"])[col]
                vb = s.set_index(["dataset", "trait"])[col]
                j = va.index.intersection(vb.index)
                ab_tests.append((m, col, wilcoxon_paired(va.loc[j].values, vb.loc[j].values)))
    md(pd.DataFrame(ab_rows), P["tables"] / "table5_ablation")
    adj = holm([r["p"] for *_, r in ab_tests])
    for (m, col, r), p in zip(ab_tests, adj):
        add_test("ablation", f"RM-CP vs {LABEL[m]}: {col}", r, "paired Wilcoxon across trait cells (models averaged within cell)",
                 "symmetric paired differences", "dataset x trait", {"p_holm": p, "alternative": "two-sided"})
    metrics["ablation"] = {r["key"]: {k: float(v) for k, v in r.items() if k not in ("variant", "key")} for r in ab_rows}

    # ---------------- robustness / sensitivity / generalisation -----------------------------------------------
    keym = ["cv_rand", "grp", proposed, "grp_mond", "pev"]
    rob_tags = sorted(t for t in SC.tag.unique() if t.startswith("rob_") or t.startswith("gen_"))
    if rob_tags:
        sub = SC[SC.tag.isin(rob_tags + ["main"]) & (SC.method.isin(keym))]
        ref_cells = SC[(SC.tag == "main") & SC.method.isin(keym) & (SC.protocol == "group")]
        rows = []
        for tag in rob_tags:
            t = SC[(SC.tag == tag) & SC.method.isin(keym)]
            if t.empty:
                continue
            # matched reference: same dataset/trait/model cells present in the scenario, from the main runs
            keycells = t[["dataset", "trait", "model"]].drop_duplicates()
            r_ = ref_cells.merge(keycells, on=["dataset", "trait", "model"])
            for m in keym:
                a, b = t[t.method == m], r_[r_.method == m]
                if a.empty:
                    continue
                rows.append({"scenario": tag, "method": LABEL[m], "key": m, "n_cells": len(a), "coverage": a.coverage.mean(),
                             "cond_gap_mean": a.bin_gap_mean.mean(), "cov_lowest_rho_quintile": a.cov_low_rho.mean(),
                             "width_rel": a.width_rel.mean(), "main_coverage_matched": b.coverage.mean() if len(b) else np.nan,
                             "main_cond_gap_matched": b.bin_gap_mean.mean() if len(b) else np.nan,
                             "main_width_matched": b.width_rel.mean() if len(b) else np.nan})
        rob = pd.DataFrame(rows)
        md(rob, P["tables"] / "table6_robustness_generalization")
        metrics["robustness"] = rob.round(4).to_dict("records")

    # ---------------- decision-level selection ------------------------------------------------------------
    sel = selection_metrics(df[(df.tag == "main") & (df.protocol == "group")])
    if not sel.empty:
        sel_c = sel.groupby(["dataset", "trait", "model", "scorer"], as_index=False)[["mean_z", "bad_rate"]].mean()
        t9 = sel_c.groupby(["model", "scorer"], as_index=False)[["mean_z", "bad_rate"]].mean()
        md(t9, P["tables"] / "table9_selection")
        fam, rows = [], []
        for sc_ in ("rmcp_lower", "mondrian_lower", "pev_lower"):
            for mod in MODELS:
                a = sel_c[(sel_c.scorer == sc_) & (sel_c.model == mod)].set_index(["dataset", "trait"])["mean_z"]
                b = sel_c[(sel_c.scorer == "point") & (sel_c.model == mod)].set_index(["dataset", "trait"])["mean_z"]
                j = a.index.intersection(b.index)
                if len(j) >= 6:
                    fam.append((sc_, mod, wilcoxon_paired(a.loc[j].values, b.loc[j].values)))
        adj = holm([r["p"] for *_, r in fam])
        for (sc_, mod, r), p in zip(fam, adj):
            add_test("selection", f"top-10% mean z: {sc_} ranking vs point-prediction ranking / {mod}", r,
                     "paired Wilcoxon on realised standardised phenotype of selected lines across trait cells",
                     "symmetric paired differences", "dataset x trait", {"p_holm": p, "alternative": "two-sided"})
        metrics["selection"] = t9.round(4).to_dict("records")

    # ---------------- efficiency ---------------------------------------------------------------------------
    eff = efficiency_table(tm)
    md(eff, P["tables"] / "table7_efficiency", floatfmt=".2f")
    metrics["efficiency_peak_rss_mb"] = float(tm["peak_rss_mb"].max())

    # ---------------- error analysis ---------------------------------------------------------------------
    main_df = df[(df.tag == "main") & (df.protocol == "group")]
    pf = []
    for m in ("cv_rand", "grp", proposed, "grp_mond", "pev"):
        if f"lo_{m}" in main_df and main_df[f"lo_{m}"].notna().any():
            d = per_fold_coverage(main_df.dropna(subset=[f"lo_{m}"]), m)
            d["method"] = m
            pf.append(d)
    pf = pd.concat(pf, ignore_index=True)
    pg = pf.groupby(["method", "dataset", "trait", "model", "group"], as_index=False).agg(coverage=("coverage", "mean"),
                                                                                           rho=("rho", "mean"), n=("n", "mean"))
    pg.to_csv(P["results"] / "per_group_coverage.csv", index=False)
    from scipy.stats import spearmanr
    corr = {}
    for m in pg.method.unique():
        s = pg[pg.method == m]
        corr[m] = {"spearman_rho_vs_group_coverage": float(spearmanr(s.rho, s.coverage).statistic),
                   "share_groups_below_80": float((s.coverage < 0.80).mean()), "share_groups_below_70": float((s.coverage < 0.70).mean()),
                   "min_group_coverage": float(s.coverage.min())}
    metrics["error_analysis"] = corr
    worst = pg[pg.method == "cv_rand"].sort_values("coverage").head(12)
    md(worst.round(3), P["tables"] / "tableS3_worst_groups_cvrand")
    worst_p = pg[pg.method == "grp"].sort_values("coverage").head(12)
    md(worst_p.round(3), P["tables"] / "tableS4_worst_groups_group_cc")

    # group-bootstrap CI of pooled coverage for headline methods (per dataset)
    boot = []
    for ds in main_df.dataset.unique():
        for m in ("cv_rand", "split", "gauss", proposed, "grp", "grp_mond"):
            d = main_df[(main_df.dataset == ds)].dropna(subset=[f"lo_{m}"])
            if d.empty:
                continue
            cov = ((d.y >= d[f"lo_{m}"]) & (d.y <= d[f"hi_{m}"])).values
            c, lo, hi = cluster_bootstrap_coverage(cov, (d.trait + "|" + d.group).values, B=1000)
            boot.append({"dataset": ds, "method": LABEL[m], "coverage": c, "ci_lo": lo, "ci_hi": hi})
    md(pd.DataFrame(boot), P["tables"] / "tableS5_coverage_group_bootstrap")

    # ---------------- exploratory (post hoc): does error size depend on relatedness? ----------------------------
    from relcp.evaluation.exploratory import error_vs_relatedness, summarise
    expl_cells = error_vs_relatedness(df)
    expl_cells.to_csv(P["results"] / "exploratory_error_vs_relatedness.csv", index=False)
    expl_tab, expl_json = summarise(expl_cells, SC)
    md(expl_tab.round(4), P["tables"] / "tableS6_relatedness_error_dependence")
    metrics["exploratory_relatedness"] = expl_json
    from relcp.evaluation.exploratory import cluster_alignment, severity_vs_coverage
    sev_tab, sev_json = severity_vs_coverage(PMc, SC)
    sev_tab.to_csv(P["results"] / "exploratory_severity_vs_coverage.csv", index=False)
    metrics["exploratory_severity"] = sev_json
    try:
        metrics["exploratory_soynam_cluster_alignment"] = cluster_alignment(cfg)
    except Exception as e:  # never hide the main results
        print("cluster alignment skipped:", e)

    # ---------------- dataset table + save ------------------------------------------------------------------
    audit_p = P["audit"] / "leakage_audit.json"
    if audit_p.exists():
        a = json.loads(audit_p.read_text())
        t1 = pd.DataFrame([{"dataset": k, "lines": v["n_lines"], "markers": v["n_markers_after_qc"], "groups": v["n_groups"],
                            "group_kind": v["group_kind"], "group_size_min_med_max": "/".join(f"{x:g}" for x in v["group_sizes_min_median_max"]),
                            "traits": len(v["traits"]), "rel_within": v["mean_relationship_within_groups"],
                            "rel_between": v["mean_relationship_between_groups"],
                            "excluded_by_hygiene": (v.get("hygiene") or {}).get("n_excluded", 0)} for k, v in a.items()])
        md(t1, P["tables"] / "table1_datasets")

    # ---------------- development experiment (mouse panel): difficulty-function families + the unscaled group reference -------
    dev_p = P["results"] / "development" / "dev_normalizer_selection.json"
    if dev_p.exists():
        dv = json.loads(dev_p.read_text())
        rows = [{"variant": f"RM-CP, {d['kind']} difficulty function", "protocol": d["protocol"], "coverage": d["coverage"],
                 "bin_gap_mean": d["bin_gap_mean"], "width_rel": d["width_rel"], "validity": d["validity"]} for d in dv["detail"]]
        rows += [{"variant": "Group cross-conformal (no scaling), reference", "protocol": d["protocol"], "coverage": d["coverage"],
                  "bin_gap_mean": d["bin_gap_mean"], "width_rel": d["width_rel"],
                  "validity": 0.5 * abs(d["coverage"] - 0.9) + 0.5 * d["bin_gap_mean"]} for d in dv["reference_unnormalised_grp"]]
        md(pd.DataFrame(rows), P["tables"] / "tableS8_dev_difficulty_function")

    # ---------------- derived quantities quoted in the manuscript (so that every number comes from a result file) ----
    ig = metrics["intervals_group"]
    ir = metrics["intervals_random_control"]
    drv = {"accuracy_drop_mean_r": metrics["accuracy"]["mean_r_random"] - metrics["accuracy"]["mean_r_group"]}
    for ref in ("cv_rand", "gauss", "split", "pev"):
        if ref in ig and "grp" in ig:
            drv[f"cov_gain_grp_minus_{ref}"] = ig["grp"]["coverage"] - ig[ref]["coverage"]
            drv[f"width_increase_pct_grp_vs_{ref}"] = 100 * (ig["grp"]["width_rel"] / ig[ref]["width_rel"] - 1)
    if "grp" in ig and proposed in ig:
        drv["width_increase_pct_rmcp_vs_grp"] = 100 * (ig[proposed]["width_rel"] / ig["grp"]["width_rel"] - 1)
        drv["cond_gap_ratio_rmcp_over_grp"] = ig[proposed]["cond_gap_mean"] / ig["grp"]["cond_gap_mean"]
    for ref in ("cv_rand", "grp"):
        if ref in ir and ref in ig:
            drv[f"cov_shift_minus_random_{ref}"] = ig[ref]["coverage"] - ir[ref]["coverage"]
    # robustness summaries (coverage minus the scenario's own nominal level)
    if rob_tags:
        nominal = lambda tag: 0.95 if tag == "rob_alpha0.05" else (0.80 if tag == "rob_alpha0.2" else 0.90)
        rs = {}
        for m in ("cv_rand", "grp", proposed, "grp_mond"):
            x = rob[(rob.key == m) & rob.scenario.str.startswith("rob_")].copy()
            if x.empty:
                continue
            x["dev"] = x.coverage - x.scenario.map(nominal)
            xs = x.groupby("scenario").dev.mean()
            xn = xs[~xs.index.str.contains("noise")]
            rs[m] = {"n_scenarios": int(len(xs)), "min_dev": float(xs.min()), "max_dev": float(xs.max()),
                     "min_dev_excl_noise": float(xn.min()), "max_dev_excl_noise": float(xn.max()),
                     "n_below_m02": int((xs < -0.02).sum()), "n_above_p02": int((xs > 0.02).sum()),
                     "median_dev": float(xs.median())}
        drv["robustness_coverage_deviation"] = rs
    gsub = PMc[(PMc.dataset == "soynam") & PMc.model.isin(cfg["generalization"]["models"]) & PMc.trait.isin(cfg["robustness"]["soynam_traits"])]
    drv["soynam_pearson_r"] = {"random_cv": float(gsub[(gsub.tag == "main") & (gsub.protocol == "random")].pearson_r.mean()),
                               "families": float(gsub[(gsub.tag == "main") & (gsub.protocol == "group")].pearson_r.mean()),
                               "genotype_clusters": float(gsub[gsub.tag == "gen_cluster"].pearson_r.mean()),
                               "half_split": float(gsub[gsub.tag == "gen_half"].pearson_r.mean())}
    e = eff[eff.protocol == "group"]
    drv["efficiency"] = {"median_rmcp_over_cvrand": float(e.rmcp_over_cvrand_x.median()), "min_rmcp_over_cvrand": float(e.rmcp_over_cvrand_x.min()),
                         "max_rmcp_over_cvrand": float(e.rmcp_over_cvrand_x.max()),
                         "median_rmcp_over_point": float(e.rmcp_over_point_x.median()), "min_rmcp_over_point": float(e.rmcp_over_point_x.min()),
                         "max_rmcp_over_point": float(e.rmcp_over_point_x.max())}
    tmg = tm[(tm.protocol == "group") & (tm.tag == "main")]
    if "rho_test_q50" in tmg:
        drv["rho_median_group_protocol"] = {ds: {"test": float(g.rho_test_q50.mean()), "cal_group_folds": float(g.rho_cal_grp_q50.mean()),
                                                  "cal_random_folds": float(g.rho_cal_rand_q50.mean())}
                                            for ds, g in tmg.groupby("dataset")}
    metrics["derived"] = drv

    (P["results"] / "metrics.json").write_text(json.dumps(metrics, indent=1, default=float))
    (P["results"] / "statistics.json").write_text(json.dumps(stats_out, indent=1, default=float))
    allt = pd.DataFrame(stats_out["tests"])
    allt["ci_lo"] = allt["ci"].apply(lambda c: c[0] if isinstance(c, (list, tuple)) else np.nan)
    allt["ci_hi"] = allt["ci"].apply(lambda c: c[1] if isinstance(c, (list, tuple)) else np.nan)
    keep = [c for c in ("family", "name", "alternative", "n_pairs", "n", "median_diff", "median", "ci_lo", "ci_hi", "rank_biserial", "p", "p_holm") if c in allt]
    md(allt[keep].round(5), P["tables"] / "tableS7_all_tests", floatfmt=".4f")

    try:
        from relcp.visualization import figures
        figures.make_all(df, SC, PMc, sel if not sel.empty else None, eff, pg, cfg, P, LABEL, expl_cells, sev_tab)
    except Exception as e:  # figures must never hide the numeric results
        import traceback
        traceback.print_exc()
        print("FIGURE GENERATION FAILED:", e)
    print("analysis finished ->", P["results"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "full")
