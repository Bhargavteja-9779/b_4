#!/usr/bin/env python
"""Claim-evidence map: each headline claim of the manuscript is paired with the machine-generated value that supports it.
Writes REVIEW/claim_evidence_map.md (values are read from results/ and tables/ at build time)."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
M = json.load(open(ROOT / "results" / "metrics.json"))
S = json.load(open(ROOT / "results" / "statistics.json"))["tests"]
T3 = pd.read_csv(ROOT / "tables" / "table3_intervals_group_shift.csv").set_index("key")
T3B = pd.read_csv(ROOT / "tables" / "table3b_intervals_random_control.csv").set_index("key")
D = M["derived"]
X = json.load(open(ROOT / "results" / "extension" / "metrics_extension.json"))
XS = {x["name"].split(" ")[0] if x["family"] != "W" else x["name"]: x for x in json.load(open(ROOT / "results" / "extension" / "statistics_extension.json"))["tests"]}
OV = pd.read_csv(ROOT / "tables" / "ext_table_overall.csv")
OVG = OV[(OV.protocol == "group") & (OV.cells == "all")].set_index("method")
PC = pd.read_csv(ROOT / "tables" / "ext_table_panel_coverage.csv").set_index("panel")
DG = pd.read_csv(ROOT / "tables" / "ext_table_wcp_diagnostics.csv")
SS = X["simulation_summary"]
SI = X["shift_index"]
CVR = pd.read_csv(ROOT / "tables" / "ext_table_cvplus.csv")
CVA = CVR[CVR.dataset == "[all cells]"].set_index("method")


def t(fam, sub, field):
    h = [x for x in S if x["family"] == fam and sub in x["name"]]
    assert len(h) == 1, (fam, sub, len(h))
    return h[0][field]


rows = [
    ("Leave-groups-out validation lowers predictive ability for all four predictors", "Abstract; 3.1; Fig. 3",
     "statistics.json H1 (4 tests)", f"largest Holm p = {max(x['p_holm'] for x in S if x['family'] == 'H1_accuracy_loss_under_shift'):.4f}; mean r drop {D['accuracy_drop_mean_r']:.3f}", "SUPPORTED"),
    ("Random-fold intervals under-cover under group shift", "Abstract; 3.2; Table 2",
     "table3_intervals_group_shift.csv", f"cv_rand {T3.loc['cv_rand','coverage']:.3f}, split {T3.loc['split','coverage']:.3f}, gauss {T3.loc['gauss','coverage']:.3f}, pev {T3.loc['pev','coverage']:.3f} (nominal 0.90)", "SUPPORTED (PEV only for GBLUP after Holm)"),
    ("Same intervals are close to nominal under random validation", "3.2", "table3b_intervals_random_control.csv",
     f"cv_rand {T3B.loc['cv_rand','coverage']:.3f}, gauss {T3B.loc['gauss','coverage']:.3f}, pev {T3B.loc['pev','coverage']:.3f}", "SUPPORTED"),
    ("Group-wise cross-conformal restores marginal coverage", "Abstract; 3.3", "table3_intervals_group_shift.csv",
     f"grp {T3.loc['grp','coverage']:.3f}, |gap| {T3.loc['grp','abs_cov_gap']:.3f}; width +{D['width_increase_pct_grp_vs_cv_rand']:.0f}% vs cv_rand", "SUPPORTED (empirical; no finite-sample guarantee claimed)"),
    ("Group-wise calibration is conservative without shift", "3.3", "table3b_intervals_random_control.csv", f"grp {T3B.loc['grp','coverage']:.3f}", "SUPPORTED"),
    ("RM-CP does not improve on group-wise calibration", "Abstract; 3.4",
     "statistics.json ablation", f"|gap| RM-CP {T3.loc['grp_norm','abs_cov_gap']:.3f} vs grp {T3.loc['grp','abs_cov_gap']:.3f}; Holm p (gap) = {t('ablation','Group cross-conformal: gap','p_holm'):.4f}, (interval score) = {t('ablation','Group cross-conformal: iscore_rel','p_holm'):.4f}", "SUPPORTED (RM-CP worse on two metrics)"),
    ("Pre-specified H3 (RM-CP beats baselines on |gap|) is not supported after Holm", "3.4", "statistics.json H3 (14 tests)",
     f"min Holm p = {min(x['p_holm'] for x in S if x['family'] == 'H3_marginal_validity'):.3f}", "NEGATIVE RESULT REPORTED"),
    ("Absolute error is unrelated to relatedness (exploratory)", "Abstract; 3.7; Fig. 8", "metrics.json exploratory_relatedness",
     f"median Spearman {M['exploratory_relatedness']['median_spearman_rho_vs_abs_error_all_cells']:.3f}; low/high quintile ratio {M['exploratory_relatedness']['abs_err_low_over_high_rho_all']:.3f}", "SUPPORTED (post hoc, labelled)"),
    ("Under-coverage of random-fold intervals grows with accuracy lost under shift (exploratory)", "3.7; Fig. 9", "metrics.json exploratory_severity",
     f"Spearman {M['exploratory_severity']['cv_rand']['spearman_delta_r_vs_coverage_minus_nominal']:.2f} over 14 cells (not independent)", "SUPPORTED (post hoc, labelled)"),
    ("Group-wise coverage stays near nominal over robustness scenarios except label noise", "3.6; Fig. 7", "metrics.json derived.robustness_coverage_deviation.grp",
     f"deviation {D['robustness_coverage_deviation']['grp']['min_dev_excl_noise']:+.3f} to {D['robustness_coverage_deviation']['grp']['max_dev_excl_noise']:+.3f} excluding noise", "SUPPORTED"),
    ("Coverage within groups remains uneven even for group-wise calibration", "3.8; Fig. 10", "metrics.json error_analysis",
     f"share of groups below 0.80: cv_rand {M['error_analysis']['cv_rand']['share_groups_below_80']:.2f}, grp {M['error_analysis']['grp']['share_groups_below_80']:.2f}", "SUPPORTED"),
    ("Lower-bound ranking does not change selection", "3.9; Supp. S9", "statistics.json selection (10 tests)",
     f"min Holm p = {min(x['p_holm'] for x in S if x['family'] == 'selection'):.2f}", "SUPPORTED (no effect)"),
]

rows += [
    ("The under-coverage of random-fold intervals replicates on four further panels (N1)", "Abstract; 3.10; Table 4", "statistics_extension.json N1",
     f"median cell coverage {XS['N1']['median']:.3f}; Holm p = {XS['N1']['p_holm']:.4f} (13 cells)", "SUPPORTED (confirmatory, protocol time-stamped)"),
    ("Group-wise calibration has a smaller coverage gap than random-fold on the new panels (N2)", "Abstract; 3.10", "statistics_extension.json N2",
     f"median paired difference {XS['N2']['median_diff']:.3f}; Holm p = {XS['N2']['p_holm']:.4f}", "SUPPORTED"),
    ("RM-CP is not better than plain group-wise calibration on the new panels (N3)", "3.10", "statistics_extension.json N3",
     f"median paired difference {XS['N3']['median_diff']:.4f}; Holm p = {XS['N3']['p_holm']:.3f}", "DIRECTION AS BEFORE, NOT SIGNIFICANT"),
    ("Group-wise calibration is within 0.03 of nominal in every one of the 27 cells", "Abstract; 3.10; Table 5", "ext_table_overall.csv",
     f"grp {int(OVG.loc['grp','n_within_0.03'])} of {int(OVG.loc['grp','n_cells'])}; cv_rand {int(OVG.loc['cv_rand','n_within_0.03'])}; coverage {OVG.loc['grp','coverage']:.3f} vs {OVG.loc['cv_rand','coverage']:.3f}", "SUPPORTED"),
    ("Covariate-shift weighted CP did not match group-wise calibration (W)", "Abstract; 3.11; Table 5; Fig. 11", "statistics_extension.json W (3 tests); ext_table_overall.csv",
     f"largest Holm p = {max(x['p_holm'] for x in XS.values() if x['family']=='W'):.1e}; coverage wcp_rand {OVG.loc['wcp_rand','coverage']:.3f}, wcp_grp {OVG.loc['wcp_grp','coverage']:.3f}, wcp_rho {OVG.loc['wcp_rho','coverage']:.3f}; width wcp_grp {OVG.loc['wcp_grp','width_rel']:.2f} vs grp {OVG.loc['grp','width_rel']:.2f}", "SUPPORTED (for this weight model; see limitations)"),
    ("The weights are extreme under group shift (small effective sample size, many candidates at +infinity)", "3.11; Supp. S15", "ext_table_wcp_diagnostics.csv",
     "ESS share (group protocol) " + ", ".join(f"{r.dataset} {r.ess_frac_mean:.2f}" for r in DG[DG.protocol == 'group'].itertuples()), "SUPPORTED"),
    ("Group-wise calibration was near nominal in all simulated scenarios with exchangeable groups", "Abstract; 3.13; Table 6; Fig. 12", "simulation_results.csv",
     f"{SS['grp_cov_min_exch']:.3f} to {SS['grp_cov_max_exch']:.3f} over {SS['n_exchangeable_scenarios']} scenarios, {SS['n_rep']} replicates each; MC se at most {SS['grp_se_max']:.3f}", "SUPPORTED (additive, weak-predictor simulation)"),
    ("One simulated violation of group exchangeability lowered coverage only slightly", "3.13", "simulation_results.csv",
     f"grp {SS['grp_cov_novel']:.3f}, cv_rand {SS['cv_rand_cov_novel']:.3f}", "SUPPORTED (single, moderate violation)"),
    ("The shift index tracks the coverage deficit of random-fold calibration on the new cells (S1, S2)", "Abstract; 3.14; Fig. 13", "statistics_extension.json S1, S2",
     f"Spearman {XS['S1']['spearman']:.3f}; MAE fit {XS['S2']['mae_fit']:.3f} vs constant {XS['S2']['mae_constant']:.3f}; Holm p {XS['S1']['p_holm']:.1e}, {XS['S2']['p_holm']:.4f}", "SUPPORTED (agreement partly built in; index derived post hoc)"),
    ("Using the shift index to decide when to calibrate by groups does not beat always doing so", "3.14", "metrics_extension.json shift_index.decision_rule",
     f"mean |gap| at R>1.05: {SI['decision_rule']['thr_105']['mean_abs_gap']:.4f}; always grp {SI['decision_rule']['thr_105']['mean_abs_gap_always_group_cc']:.4f}; never {SI['decision_rule']['thr_105']['mean_abs_gap_always_cv_rand']:.4f}", "SUPPORTED (descriptive)"),
    ("Group CV+ (a K-fold analogue of the hierarchical jackknife+) gives almost the same coverage and width as group cross-conformal", "3.12; Supp. S25-S26", "ext_table_cvplus.csv; metrics_extension.json cvplus_real, cvplus_simulation_summary",
     f"real data ({X['cvplus_real']['n_cells']} cells, seeds 0-2): grp_cvp {CVA.loc['grp_cvp','coverage']:.3f} vs grp {CVA.loc['grp','coverage']:.3f}; width ratio median {X['cvplus_real']['median_width_ratio_grpcvp_over_grp']:.3f}; max cell difference {X['cvplus_real']['max_abs_cov_diff_grpcvp_vs_grp']:.3f}; simulation max coverage difference {X['cvplus_simulation_summary']['max_abs_cov_diff_grpcvp_vs_grp']:.4f}", "SUPPORTED (descriptive; no finite-sample guarantee claimed for either)"),
    ("Strongly regularised weights (C = 0.01) lowered the over-coverage of weighted CP; the other settings did not", "3.11; Supp. S24; Limitations", "metrics_extension.json wcp_sensitivity (12 original cells, GBLUP)",
     "; ".join(f"{r['setting']} {r['method']} {r['coverage']:.3f}" for r in X["wcp_sensitivity"] if r["method"] in ("wcp_rand",)), "SUPPORTED (two of six settings were added after the frozen setting over-covered: post hoc, disclosed as A3)"),
    ("The confirmatory results do not depend on any single new panel", "3.10; Supp. S27", "metrics_extension.json leave_one_panel_out",
     f"largest unadjusted p N1 {X['leave_one_panel_out']['max_p_N1']:.4f}, N2 {X['leave_one_panel_out']['max_p_N2']:.4f}; grp smaller gap in {X['leave_one_panel_out']['panels_with_smaller_gap_grp']} of {X['leave_one_panel_out']['n_new_panels']} new panels", "SUPPORTED (unadjusted p-values of a robustness check)"),
    ("The second run of the original panels reproduces point predictions exactly; randomised interval procedures differ at the Monte-Carlo level", "2.12; README", "metrics_extension.json determinism",
     f"{X['determinism']['units_compared']} units; max point-prediction difference {X['determinism']['max_abs_diff_point_prediction']}; mean |coverage diff| grp {X['determinism']['by_method']['grp']['mean_abs_coverage_diff']:.4f}, cv_rand {X['determinism']['by_method']['cv_rand']['mean_abs_coverage_diff']:.4f} (max {X['determinism']['by_method']['cv_rand']['max_abs_coverage_diff']:.3f})", "SUPPORTED (disclosed deviation from the expectation E3)"),
]
out = ["# Claim–evidence map (generated by `manuscript/build_claim_audit.py`)", "",
       "Every row pairs a headline claim with the machine-generated value that supports it; values are read from `results/` and `tables/` when this file is built.", "",
       "| Claim | Where | Source | Value | Verdict |", "|---|---|---|---|---|"]
out += [f"| {a} | {b} | `{c}` | {d} | {e} |" for a, b, c, d, e in rows]
(ROOT / "REVIEW" / "claim_evidence_map.md").write_text("\n".join(out) + "\n")
print("wrote", ROOT / "REVIEW" / "claim_evidence_map.md")
