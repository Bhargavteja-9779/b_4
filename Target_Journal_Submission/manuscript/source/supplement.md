# Supplementary Material: Group-wise cross-conformal calibration restores interval coverage for genomic prediction of unseen groups of crop lines, whereas relatedness scaling and covariate-shift weighting do not

This file accompanies the main manuscript. Every number in the tables is generated from the machine-written result files by code/scripts/analyze.py; the tables are the same CSV files that are stored in the tables folder of the submission package. Procedures are named as in the main text: group CC is group-wise cross-conformal prediction, RM-CP is the relatedness-scaled variant, and the variants in Tables S6 and S7 are described in Section 2.7 of the main text. Coverage is the empirical share of held-out phenotypes inside the interval (nominal 0.90 unless stated), relative width is the mean interval width divided by the trait standard deviation, and the conditional gap is the mean absolute deviation of coverage from the nominal level over five relatedness quintiles of the candidates.

## Supplementary data description

<<FIGURE|figS1_trait_distributions.png|180|Distributions of the standardised phenotypes of the trait cells analysed in (A) wheat, (B) rice and (C) SoyNAM (histograms of the standardised phenotype of the lines with a record, for one outer-fold assignment).>>

Figure S1 shows that the traits are close to symmetric; SoyNAM line effects have a few outliers in the tails, these were not removed.

## Predictive ability and interval validity

Table S1 gives predictive ability, relatedness and relative error by panel and predictor under both protocols, which underlies Section 3.1 of the main text. Table S2 repeats the interval comparison of the main text under random validation (the exchangeable control). Tables S3 and S4 break the leave-groups-out interval results down by predictor and by panel, and Table S5 gives coverage by panel with intervals from a bootstrap that resamples held-out groups.

<<TABLE|table2_point_accuracy|dataset:Panel:,model:Predictor:,pearson_r_random:r (random):.3f,pearson_r_group:r (groups):.3f,rho_mean_random:Mean ρ (random):.3f,rho_mean_group:Mean ρ (groups):.3f,rmse_rel_random:Relative RMSE (random):.3f,rmse_rel_group:Relative RMSE (groups):.3f|Point accuracy by panel and predictor under random five-fold cross-validation and leave-groups-out validation. r, Pearson correlation between prediction and phenotype; ρ, mean relatedness of the test lines to the training set; relative RMSE, root-mean-square error divided by the trait standard deviation. Values are means over trait cells and seeds.>>

<<TABLE|table3b_intervals_random_control|method:Procedure:,coverage:Coverage:.3f,abs_cov_gap:Absolute coverage gap:.3f,cond_gap_mean:Conditional gap:.3f,cov_lowest_rho_quintile:Coverage in least-related quintile:.3f,width_rel:Relative width:.2f,interval_score_rel:Interval score:.2f|Prediction-interval procedures under random five-fold cross-validation (exchangeable control; nominal coverage 0.90). Values are means over {{m:n_trait_cells|d}} trait cells.>>

<<TABLE|tableS1_intervals_group_by_model|model:Predictor:,method:Procedure:,coverage:Coverage:.3f,bin_gap_mean:Conditional gap:.3f,cov_low_rho:Coverage in least-related quintile:.3f,width_rel:Relative width:.2f,iscore_rel:Interval score:.2f|Interval validity under leave-groups-out validation by predictor (means over trait cells and seeds). Model-based PEV is defined for the two kernel models only.>>

<<TABLE|tableS2_intervals_group_by_dataset|dataset:Panel:,method:Procedure:,coverage:Coverage:.3f,bin_gap_mean:Conditional gap:.3f,cov_low_rho:Coverage in least-related quintile:.3f,width_rel:Relative width:.2f|Interval validity under leave-groups-out validation by panel (means over trait cells, predictors and seeds).>>

<<TABLE|tableS5_coverage_group_bootstrap|dataset:Panel:,method:Procedure:,coverage:Coverage:.3f,ci_lo:Lower 95% limit:.3f,ci_hi:Upper 95% limit:.3f|Coverage under leave-groups-out validation by panel with 95% percentile intervals from a bootstrap that resamples held-out groups (families in SoyNAM, clusters in wheat and rice).>>

<<FIGURE|fig11_relatedness_matching.png|180|Relatedness of the test lines and of the calibration lines to the models that predicted them (median and 10–90% range, means over folds, seeds and trait cells). (A) Leave-groups-out validation; (B) random cross-validation. Calibration lines are those of random-fold cross-conformal prediction and of group cross-fitting.>>

Figure S2 shows the relatedness of the test lines and of the calibration lines of the two cross-fitting schemes, which explains the different calibration of random-fold and group-wise intervals (Section 3.3 of the main text).

## Ablation, robustness and generalisation

<<TABLE|table5_ablation|variant:Variant:,coverage:Coverage:.3f,abs_cov_gap:Absolute coverage gap:.3f,cond_gap_mean:Conditional gap:.3f,cov_lowest_rho_quintile:Coverage in least-related quintile:.3f,width_rel:Relative width:.2f,interval_score_rel:Interval score:.2f|Ablation of RM-CP under leave-groups-out validation (means over trait cells). The variants are defined in Section 2.7 of the main text.>>

<<TABLE|table6_robustness_generalization|scenario:Scenario:,method:Procedure:,n_cells:n:.0f,coverage:Coverage:.3f,cond_gap_mean:Cond. gap:.3f,cov_lowest_rho_quintile:Coverage least-related quintile:.3f,width_rel:Width:.2f,main_coverage_matched:Coverage main run:.3f,main_width_matched:Width main run:.2f|Robustness and generalisation scenarios (one factor varied at a time; kernel models, leave-groups-out validation). rob_alpha0.05 and rob_alpha0.2 have nominal coverage 0.95 and 0.80; all other scenarios 0.90. gen_cluster and gen_half are the SoyNAM scenarios with genotype clusters and a half-sample split as groups. n, number of cell-model combinations; Width, relative width; the columns marked main run give the values of the same procedure in the main run on the same trait cells, models and seeds.>>

## Computational cost

<<TABLE|table7_efficiency|dataset:Panel:,model:Predictor:,protocol:Protocol:,n_train:Training lines:.0f,cost_point_only:Point:.3f,cost_split:Split:.3f,cost_cvrand:Cross-conformal (random):.3f,cost_rmcp:Group CC / RM-CP:.3f,rmcp_over_point_x:Ratio to point:.2f,rmcp_over_cvrand_x:Ratio to random-fold:.2f|Wall-clock cost per outer fold and trait, in seconds (CPU, four cores), averaged over trait cells and seeds, and ratios of the cost of group CC and RM-CP to the cost of fitting the predictor once and to the cost of random-fold cross-conformal prediction.>>

<<FIGURE|fig8_efficiency.png|180|Wall-clock seconds per outer fold and trait of random-fold cross-conformal prediction and of group cross-conformal prediction and RM-CP (which share the cost of one group cross-fitting pass), by panel and predictor under leave-groups-out validation, on a log scale.>>

## Selection decisions

<<TABLE|table9_selection|model:Predictor:,scorer:Ranking score:,mean_z:Mean standardised phenotype of the selected 10%:.3f,bad_rate:Share of selected lines below the trait median:.3f|Quality of the top 10% of test candidates selected by the point prediction or by the lower bound of an interval, under leave-groups-out validation (means over trait cells). PEV lower bounds are available for the kernel models only; intervals of constant width rank candidates as the point prediction does.>>

<<FIGURE|fig10_selection.png|180|(A) Mean standardised phenotype and (B) share below the trait median among the top 10% of candidates selected by the point prediction or by the lower bound of an interval, by predictor under leave-groups-out validation. Bars are means over trait cells; PEV lower bounds are defined for the kernel models only.>>

## Relatedness and error

<<TABLE|tableS6_relatedness_error_dependence|dataset:Panel:,n_trait_cells:Trait cells:.0f,median_spearman:Median Spearman ρ with absolute error:.3f,ci_lo:Lower 95% limit:.3f,ci_hi:Upper 95% limit:.3f,min_spearman:Minimum:.3f,max_spearman:Maximum:.3f,abs_err_low_over_high_rho:Error ratio (least- to most-related quintile):.3f|Exploratory (not pre-specified) dependence of the absolute prediction error on relatedness under leave-groups-out validation. For each trait cell the table uses the Spearman correlation between a candidate's relatedness to the training set and its absolute error divided by the standard deviation of the trait, and the ratio of the mean absolute error in the least-related quintile to that in the most-related quintile; values are medians over trait cells with percentile intervals from a bootstrap over cells.>>


## Coverage within groups

<<TABLE|tableS3_worst_groups_cvrand|dataset:Panel:,trait:Trait:,model:Predictor:,group:Group:,coverage:Coverage:.3f,rho:Mean relatedness:.2f,n:Lines:.0f|The twelve held-out (group, trait, predictor) combinations with the lowest coverage of random-fold cross-conformal intervals under leave-groups-out validation (seeds averaged).>>

<<TABLE|tableS4_worst_groups_group_cc|dataset:Panel:,trait:Trait:,model:Predictor:,group:Group:,coverage:Coverage:.3f,rho:Mean relatedness:.2f,n:Lines:.0f|The twelve held-out (group, trait, predictor) combinations with the lowest coverage of group cross-conformal intervals under leave-groups-out validation (seeds averaged).>>

## Statistical tests

<<TABLE|tableS7_all_tests|family:Family:,name:Comparison:,n_pairs:Pairs:.0f,median_diff:Median difference:.4f,rank_biserial:Rank-biserial correlation:.2f,p:p:.4g,p_holm:Holm-adjusted p:.4g|All statistical tests of the study. Tests are one- or two-sided Wilcoxon signed-rank tests on trait cells (seeds averaged); p-values are adjusted by the Holm procedure within each hypothesis family. The direction tested is stated in the comparison; median difference is in the unit of the metric compared.>>

## Development experiment for the difficulty function

The family of the difficulty function of RM-CP was chosen on the heterogeneous-stock mouse panel (two traits, GBLUP and RKHS, both protocols, development seeds 100 and 101) with a rule written before the experiment: the family with the smallest mean of 0.5 × |coverage − 0.90| + 0.5 × conditional gap, averaged over protocols and cells. The binned family had the smallest score ({{d:validity_by_kind.binned|.4f}}), followed by the linear ({{d:validity_by_kind.linear|.4f}}) and the isotonic ({{d:validity_by_kind.isotonic|.4f}}) family, and was selected. Table S14 also gives the same quantities for group cross-conformal prediction without scaling on this panel. As in the main evaluation, the unscaled interval was no worse than the scaled ones on the development panel, which in retrospect was an early sign that scaling would not help; the selection rule compared only the families of the difficulty function and was not designed to test the scaling itself.

<<TABLE|tableS8_dev_difficulty_function|variant:Variant:,protocol:Protocol:,coverage:Coverage:.3f,bin_gap_mean:Conditional gap:.3f,width_rel:Relative width:.2f,validity:Selection score:.4f|Development experiment on the mouse panel: coverage, conditional gap, relative width and selection score of RM-CP with three difficulty-function families and of group cross-conformal prediction without scaling.>>

## Extension study: additional panels, weighted conformal prediction, simulation and shift index

This part accompanies Sections 2.12–2.17 and 3.10–3.14 of the main text. The extension was designed in a pre-registration document (supplementary/extension_preregistration.md) with four amendments, all committed before the runs they concern. Table S15 gives the diagnostics of the weights of weighted conformal prediction (effective sample size and the share of candidates at which the weighted quantile was +∞). Table S16 gives the simulation results for the weighted procedures with the frozen setting and with the two settings added by Amendment A3, and Table S17 gives the full simulation results by scenario and procedure. Table S18 lists the results of the six main procedures by panel and protocol, and Table S19 the same quantities over all cells, over the new cells and over the original cells. Table S20 gives the shift index and the coverage of random-fold and group-wise calibration for every trait cell, Table S21 the sensitivity analysis with the four published genetic groups of the maize panel, Table S22 the point accuracy of the kernel predictors in all panels, and Table S23 every test of the extension.

<<TABLE|ext_table_wcp_diagnostics|dataset:Panel:,protocol:Protocol:,ess_frac_mean:Mean effective sample size (share of training lines):.3f,ess_frac_min:Smallest value over folds:.3f,capped_wcp_rand:Candidates at +∞ (random-fold scores):.3f,capped_wcp_grp:Candidates at +∞ (group-fold scores):.3f,capped_wcp_rho:Candidates at +∞ (relatedness weights):.3f,folds_all_capped:Folds with every candidate at +∞:.3f|Diagnostics of the weights of weighted conformal prediction (frozen setting; GBLUP and kernel model, seeds averaged). The effective sample size is (Σ *w*)² / Σ *w*² of the calibration weights divided by the number of training lines; a candidate is at +∞ when the weighted quantile falls on the mass at +∞ and the half-width is set to the largest calibration score.>>

<<TABLE|ext_table_simulation_wcp_variants|variant:Weight setting:,scenario:Scenario:,method:Procedure:,n_rep:Replicates:d,coverage:Coverage:.3f,width_rel:Relative width:.2f|Weighted conformal prediction in the simulation with the frozen setting (frozen; ten coordinates, *C* = 1, probabilities clipped to [0.01, 0.99]) and the two settings added by Amendment A3 (C0.01: *C* = 0.01; clip0.1: probabilities clipped to [0.1, 0.9]). Scenarios are named as in the simulation grid (pop_F002 to pop_F025, subpopulations with *F*_{ST} 0.02 to 0.25; fam_F010, F2 families; het_corr07 and het_corr04, group-specific effects with correlation 0.7 and 0.4; few_groups, eight groups; novel_F025, test groups more diverged; control_random, random lines held out). wcp_rand, wcp_grp and wcp_rho: weighted conformal prediction with random-fold scores, group-fold scores and relatedness weights.>>

<<TABLE|ext_table_simulation|scenario:Scenario:,method:Procedure:,n_rep:Replicates:d,coverage:Coverage:.3f,se:Standard error:.3f,width_rel:Relative width:.2f,group_cov_min:Smallest group coverage:.3f,r:Held-out correlation r:.2f,R:Shift index R:.2f|Simulation with known truth: coverage, Monte-Carlo standard error of the coverage, relative width, mean of the lowest coverage over held-out groups, held-out correlation between predictions and phenotypes and shift index, by scenario and procedure (GBLUP; scenario names as in Table S16).>>

<<TABLE|ext_table_panels|protocol:Protocol:,dataset:Panel:,method:Procedure:,n_cells:Trait cells:d,coverage:Coverage:.3f,abs_gap:Absolute gap:.3f,width_rel:Relative width:.2f,iscore_rel:Interval score:.2f,min_cell_coverage:Lowest cell:.3f,max_cell_coverage:Highest cell:.3f|Coverage, absolute coverage gap, relative width, interval score and the range of cell coverage of six interval procedures by panel and protocol (GBLUP and kernel model, seeds averaged; cross-conformal (random) is cv_rand, group cross-conformal is grp, RM-CP is grp_norm, and wcp_rand, wcp_grp and wcp_rho are the weighted procedures).>>

<<TABLE|ext_table_overall|protocol:Protocol:,cells:Cells:,method:Procedure:,n_cells:Trait cells:d,coverage:Coverage:.3f,cov_minus_nominal_ci_lo:Lower 95% limit:.3f,cov_minus_nominal_ci_hi:Upper 95% limit:.3f,abs_gap:Absolute gap:.3f,width_rel:Relative width:.2f,iscore_rel:Interval score:.2f,n_within_0.03:Cells within 0.03:d|Interval procedures over all trait cells of the seven panels, over the cells of the four new panels and over the cells of the original panels, under leave-groups-out (group) and random validation. The limits are a 95% bootstrap interval of the mean coverage minus nominal over cells. Procedure codes as in Table S18; gauss, Gaussian plug-in; pev, model-based prediction-error variance; split, split conformal; grp_mond, group cross-conformal with Mondrian bins of relatedness; rand_norm, random-fold cross-conformal with relatedness scaling.>>

<<TABLE|ext_table_shift_index|dataset:Panel:,trait:Trait:,R:Shift index R:.3f,log_R:ln R:.3f,cov_cv_rand:Coverage (random-fold):.3f,cov_grp:Coverage (group-wise):.3f,deficit_cv_rand:Coverage minus nominal (random-fold):.3f,gap_grp:Coverage minus nominal (group-wise):.3f,panel_set:Cell set:|Shift index and coverage of random-fold and group cross-conformal calibration under leave-groups-out validation, for every trait cell (GBLUP and kernel model, seeds averaged). The cell set is 'original' for the panels of the first part of the study and 'new' for the four additional panels.>>

<<TABLE|ext_table_maize_groups|dataset:Groups:,protocol:Protocol:,method:Procedure:,coverage:Coverage:.3f,abs_gap:Absolute gap:.3f,width_rel:Relative width:.2f,iscore_rel:Interval score:.2f|Maize panel with eight Ward clusters (maize) and with the four published genetic groups (maize_gg) as groups (Amendment A2), four trait cells, GBLUP and kernel model, seeds averaged.>>

<<TABLE|ext_table_accuracy|dataset:Panel:,random:r (random):.3f,group:r (groups):.3f,loss:Loss:.3f|Pearson correlation between predictions and phenotypes of the kernel predictors (GBLUP and kernel model averaged, seeds averaged) under random and leave-groups-out validation, by panel (mean over trait cells).>>

<<TABLE|ext_table_statistics|family:Family:,test:Test:,n:Cells:d,statistic:Statistic:.4f,statistic_type:Statistic type:,rank_biserial:Rank-biserial correlation:.2f,p:p:.3g,p_holm:Holm-adjusted p:.3g|Pre-specified tests of the extension (families N, W and S; Holm adjustment within family). N1 is a one-sided one-sample Wilcoxon test against 0.90, N2, N3 and W are paired Wilcoxon tests on the absolute coverage gap (N2 and N3 one-sided), S1 is a one-sided Spearman correlation and S2 a one-sided paired Wilcoxon test of the absolute prediction errors of the fitted line and of a constant.>>

@references
