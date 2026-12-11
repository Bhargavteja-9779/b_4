# Protocol of the extension study (pre-specification, written before any extension result was computed; time-stamped by the git history, not deposited in an external registry)

Status of this document. The original study (three panels, 14 trait cells, nine interval procedures) was completed and its
results were read before this extension was designed. This file fixes the extension's design **before any extension number
was computed**; its git commit time stamps that. Nothing in the original results is altered by the extension; the extension is
reported as a separate, labelled part of the paper. What the author had seen when the extension was designed: the original
results; the *shape* (rows, columns, group counts, missing-value counts) of the new panels, but no phenotype-versus-interval
result.

Why the extension. A reviewer-style audit of the original study (REVIEW/rejection_risk_report.md) listed three weaknesses:
(1) no weighted-conformal baseline although importance weighting is the standard remedy for covariate shift; (2) only three
panels, one with real families; (3) the recommended procedure had no stated validity condition. The extension addresses each.

## E1. Weighted-conformal baselines (new procedures; added to the same fitted predictors)

All three use the covariate-shift weighted conformal quantile of Tibshirani et al. (2019). Weights are an estimate of the
density ratio of the unlabelled candidate lines (test fold) to the training lines.

* Weight model (frozen): features are the first 10 principal coordinates of the centred genomic relationship matrix of the
  training and test lines of the fold (label-free; the candidates' genotypes are known at prediction time, as in the main
  method). Each coordinate is scaled to unit variance. L2-penalised logistic regression (C = 1) separates test (1) from
  training (0) lines; probabilities are clipped to [0.01, 0.99]; w(x) = (n_train / n_test) p(x) / (1 - p(x)).
* Interval: yhat(x) ± q(x), q(x) the (1 - alpha) quantile of the weighted score distribution
  sum_i p_i(x) delta_{s_i} + p_inf(x) delta_{+inf}, p_i = w_i / (sum_j w_j + w(x)), p_inf = w(x) / (sum_j w_j + w(x)).
  Where the quantile is +inf the half-width is set to the largest calibration score (as for the unweighted methods) and
  the fraction of such test lines is recorded.
* `wcp_rand`: scores are the absolute random-fold cross-fitted residuals; the classical covariate-shift weighted conformal
  prediction.
* `wcp_grp`: scores are the absolute group-fold cross-fitted residuals (weighted version of group cross-conformal).
* `wcp_rho`: scores are the absolute random-fold residuals; weights are a one-dimensional logistic density ratio in the
  relatedness rho(x) only (the covariate that RM-CP scales by).
* Diagnostics recorded per outer fold: effective sample size of the weights (sum w)^2 / sum w^2 and the fraction of
  infinite quantiles.
* Not tuned after seeing results. A sensitivity analysis (5 or 20 coordinates; C = 0.1 or 10) is reported separately on the
  three original panels and never replaces the frozen setting.

## E2. Shift index (new diagnostic, derived after seeing the original results; therefore confirmed on new data only)

R = q_group / q_random, the ratio of the two conformal quantiles of the absolute cross-fitted residuals computed on the
*training* lines (group folds vs random folds). It uses no label of the candidates. Expected: random-fold conformal
intervals under-cover roughly when R is large.

## E3. New panels (all public; genotypes and phenotypes already in place)

| Panel | Source | Lines | Markers (before QC) | Groups used for leave-groups-out | Traits (rule fixed now) |
|---|---|---|---|---|---|
| apple | R package ASRgenomics (apple) | 243 with records | 2,828 SNP | 17 real full-sib families (column Family) | first four trait columns in file order: WT_HB, GRE_HB, FF_HB, CRI_HB |
| pine | R package ASRgenomics (loblolly pine) | 861 with records | 4,853 SNP | 71 real full-sib families (Mother x Father) | DBH_Adj (the only trait) |
| rdp1 | Rice Diversity Panel 1, 44K SNP set (ricediversity.org) | 413 | 36,901 SNP; 10,000 seeded random subset as for rice | 5 real subpopulations (IND, AUS, TEJ, TRJ, ADMIX); AROMATIC (14 accessions) merged into ADMIX because < 20 | Flowering time at Arkansas, Plant height, Seed length, Seed number per panicle |
| maize | R package statgenGWAS (DROPS maize panel) | 246 | 41,722 SNP; 10,000 seeded random subset | 8 Ward clusters on 10 marker PCs (as wheat and rice) | line effects over the 10 environments (additive line + environment model, as SoyNAM) of the first four traits after geno.panel: grain.yield, grain.number, seed.size, anthesis |

Same QC, same label-free hygiene (exclude lines with a near-identical genotype, r >= 0.98, in another group), same protocols
(leave-groups-out 5-fold and random 5-fold), same seeds 0-4, same predictors for this extension: GBLUP and RKHS (the two
slow baselines are not run in the extension; weighted conformal is predictor-agnostic). Interval procedures: all nine
original procedures plus the three weighted ones. 13 new trait cells. The extension also re-runs the three original panels
with the same predictors and seeds to attach the weighted procedures to them, which doubles as a determinism check of the
original results (unweighted procedures must reproduce the stored values).

## E4. Known-truth simulation of the validity condition

Purpose: show when group cross-conformal is valid and when it is not, with the truth known.

* Genotypes: 3,000 unlinked biallelic SNPs, 24 groups of 25 lines (see Amendment A1) (n = 600; see Amendment A1: now n = 1,200), test = the groups of one leave-groups-out fold
  (5 randomly chosen groups, the other 19 are training; group labels known). Phenotype: 300 causal SNPs with N(0, 1) effects,
  heritability 0.5, N(0, noise) residuals. Predictor GBLUP; alpha = 0.10; 40 replicates per scenario (seeds 1000-1039).
* Scenario families (all values fixed now):
  1. Subpopulations (Balding-Nichols F-model), F_ST in {0.02, 0.10, 0.25}; groups are subpopulations; test groups are exchangeable
     with the training groups (same generating process).
  2. Families: 30 founders from the F-model (F_ST 0.10), each group an F2 family of a random founder pair (unlinked loci);
     exchangeable groups.
  3. Group-by-genotype heterogeneity: effect correlation between groups r_g in {1.0, 0.7, 0.4} (F_ST 0.10); exchangeable groups.
  4. Violated exchangeability: the 5 test groups come from a more diverged process (F_ST 0.25 from the common ancestor
     against 0.05 for the 19 training groups).
  5. Control: random 5-fold lines (F_ST 0.10), where all lines are exchangeable.
* Outcome: mean coverage and its Monte-Carlo standard error per procedure; no hypothesis test (descriptive), the condition is
  stated from the pattern.

## E5. Pre-specified hypotheses and tests of the extension

Unit = trait cell (dataset x trait), values averaged over predictors and seeds; one-sided where a direction was stated before
the data; Holm within each family; alpha = 0.05.

* Family N (confirmatory, 13 new cells; replication of the original findings on unseen panels), 3 tests:
  * N1. cv_rand marginal coverage under leave-groups-out is below the nominal 0.90 (Wilcoxon signed rank on coverage - 0.90, one-sided less).
  * N2. group cross-conformal has a smaller |coverage - 0.90| than cv_rand (paired Wilcoxon, one-sided).
  * N3. RM-CP does not have a smaller |coverage - 0.90| than group cross-conformal (paired Wilcoxon on |gap|(RM-CP) - |gap|(group CC), one-sided: RM-CP is *not* better, i.e. alternative "greater" tested; reported as supporting the original negative result if not rejected in favour of RM-CP).
* Family W (weighted baselines, all 27 cells = 14 original + 13 new), 3 tests, paired Wilcoxon two-sided on |coverage - 0.90| of
  group cross-conformal vs `wcp_rand`, vs `wcp_grp`, vs `wcp_rho`. Expectation (stated, not assumed): `wcp_rand` and `wcp_rho` do not
  remove the group-shift deficit, because the weights cannot create calibration scores from unseen groups; whether `wcp_grp`
  differs from group cross-conformal is open.
* Family S (shift index, 13 new cells and, descriptively, the 14 original cells), 2 tests:
  * S1. Spearman correlation between log R and the cv_rand coverage deficit (coverage - 0.90) is negative (one-sided).
  * S2. Leaving the original cells out, a linear fit of the deficit on log R made on the 14 original cells predicts the 13 new cells with
    a mean absolute error smaller than that of the constant mean deficit of the original cells (paired Wilcoxon on absolute
    errors, one-sided).
* Descriptive (no test): coverage and width of every procedure per panel; ESS and infinite-quantile fractions; the simulation table;
  group-conditional coverage on the new panels.

## E6. What would be reported whatever the outcome

Negative or null results for N1-N3, W, S are reported as such. If a new panel breaks the pattern (for example under-coverage of
group cross-conformal), it is reported in the main text and the recommendation is narrowed accordingly. Deviations from this
document will be listed in the manuscript.

## Amendment A1 (before the full simulation was run)

A one-replicate smoke test of the simulation (four scenarios, replicate 0, seed 1000) showed that with 25 lines per group and
300 causal SNPs the held-out Pearson correlation was about 0.02 in the structured scenarios, i.e. the predictor carried almost
no signal and the scenario could not say anything about interval validity. The coverage values of that smoke test were also
displayed (single replicate, not analysed). Before the full simulation was run the design was changed to **50 lines per group
(n = 1,200) and 100 causal SNPs** (the `few_groups` scenario keeps its 8 groups of 75 lines); the held-out correlations of one
replicate of each scenario were then in the range 0.15-0.45, similar to the real panels. No other parameter, scenario, method
or analysis plan was changed. Everything in E4 above that says 25 lines per group / n = 600 / 300 causal SNPs is superseded by
this amendment.

## Amendment A2 (before any maize result existed)

The maize panel carries a published classification of its 246 lines into four genetic groups (column `geneticGroup` of the
phenotype table). This was noticed after the design above was frozen. The primary analysis keeps the Ward clusters (k = 8) of
E3. The published groups are added as a **sensitivity analysis** (`maize_gg`: same lines, markers, traits, predictors, seeds and
procedures; groups = the four genetic groups). It is reported separately, is not part of the 13 new cells, and enters none of the
confirmatory families N, W, S.

## Amendment A3 (before the weighted-conformal sensitivity runs; after the frozen weighted procedures had been seen to over-cover)

By this time the following had been seen: the one-seed smoke test on two panels and the full simulation (frozen weighted settings).
In them the covariate-shift weights are extreme under group shift (the test groups are almost perfectly separable from the training
lines), the weighted quantile reaches the +inf mass, the half-width is capped at the largest calibration score, and coverage is
0.96-1.00 with intervals roughly twice as wide as group cross-conformal. To give the weighted baseline its best chance and so
avoid a straw man, two more weight settings are added to the sensitivity analysis: **C = 0.01** (strongly shrunk classifier) and
**probabilities clipped to [0.1, 0.9]** (bounded weights). The frozen setting (10 coordinates, C = 1, clip 0.01) remains the
pre-specified result of family W; the alternatives are reported next to it and are never substituted for it. The simulation is also
re-run with the two new settings for the weighted procedures (file `simulation_wcp_variants.csv`).

## Amendment A4 (before any group-CV+ result existed)

While reading the closest theory (Lee, Barber and Willett, hierarchical exchangeability, with a hierarchical jackknife+ that has a
1 - 2 alpha guarantee when groups are exchangeable) it became clear that the cross-fitted calibration used here is a heuristic
relative to that theory. A **CV+ comparator over group folds** (`grp_cvp`; K-fold analogue of the hierarchical jackknife+; each
calibration line contributes mu_{k(i)}(x) -/+ R_i, Barber et al. 2021 definition of CV+) and its random-fold counterpart
(`rand_cvp`) are therefore added: on the simulation replicates (same seeds, file `simulation_cvp.csv`) and on all seven panels
under the group protocol with GBLUP and RKHS, seeds 0-2 (tag `cvp`). Descriptive only (no hypothesis test, no new family). What had
been seen when this was decided: the simulation results (frozen and A3 weight settings) and a one-seed smoke test; none of
the real-panel results of the extension had been tabulated.

## Disclosed correction of an expectation (not a hypothesis)

E3 says the re-run of the original panels "must reproduce the stored values". The random stream of the inner cross-fitting folds and
of the split-conformal partition includes the run tag, so the interval procedures of the extension re-randomise those partitions.
The analysis therefore checks that point predictions and relatedness values reproduce exactly (same outer folds and seeds) and
reports the difference in cell-level coverage and width of the unweighted procedures between the two runs as a stability check
under re-randomisation.
