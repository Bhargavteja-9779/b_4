# Supplementary Material: Group-wise cross-conformal calibration restores interval coverage for genomic prediction of unseen groups of crop lines, whereas relatedness scaling does not improve it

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

@references
