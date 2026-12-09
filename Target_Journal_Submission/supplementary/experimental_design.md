# Experimental design (frozen in `code/config/default.yaml`)

| Element | Choice |
|---|---|
| Datasets (evaluation) | Wheat (BGLR, 599 CIMMYT lines, 1183 DArT markers after QC, 4 yield environments; 10 Ward genotype clusters), Rice (Spindel et al. 2015, 315 breeding lines after merging, 10,000 random SNPs, YLD/PH/FLW in dry and wet season = 6 traits; 8 clusters), SoyNAM (40 real NAM families, yield/protein/oil/R8 line effects from a line + environment additive model) |
| Development data (not evaluated) | BGLR mouse panel: used only to choose the difficulty-function family with a pre-registered rule, seeds 100/101 |
| Protocols | Leave-groups-out 5-fold (groups never split; test groups absent from training and calibration) and random 5-fold (exchangeable control) |
| Models | GBLUP (linear kernel), RKHS (RBF kernel, median heuristic), LightGBM, MLP (2 hidden layers) - fixed hyperparameters, no tuning on the test folds |
| Interval methods | Gaussian plug-in; model-based PEV (kernel models); split conformal (20% hold-out); cross-conformal with random inner folds; group cross-conformal; RM-CP (proposed, group cross-fit + cross-fitted normaliser); RM-CP with in-sample normaliser; group cross-fit + relatedness Mondrian (5 bins); random cross-fit + relatedness normaliser |
| Seeds | 0-4 for kernel models; 0-2 for LightGBM and MLP (compute budget; predefined) |
| Nominal level | 0.90 (extras 0.80 and 0.95 in robustness only) |
| Metrics | Coverage, relative width (mean width / SD of y), interval score (Winkler), coverage within five relatedness quintiles (conditional gap), coverage in the least-related quintile, selection gain (top 10% by lower bound vs point prediction) |
| Ablations | In-sample vs cross-fitted normaliser; group vs random cross-fitting; normalised vs plain vs Mondrian; relatedness covariate used or not |
| Robustness / sensitivity | Training fraction (0.5, 0.25), marker fraction (0.1, 0.01), label noise (SD 0.5, 1.0), outer folds (3, 10), cluster count (5, 20), k = 1, 5, 25, 100, inner folds (3, 10), nominal level, variance-ratio re-estimation (kernel models, 2 seeds) |
| Generalisation | SoyNAM under three shift definitions: real families, 8 genotype clusters, half-sample split |
| Efficiency | Wall-clock per outer fold and trait; peak memory |
| Error analysis | Per held-out-group coverage vs group relatedness; failure cases |
| Statistics | Cell-level paired Wilcoxon / one-sample Wilcoxon, matched-pairs rank-biserial, bootstrap CIs, cluster bootstrap, Holm correction within families |
| Leakage controls | Genotype-only QC; fold-wise imputation/centering/scaling on training lines only; whole-group hold-out; calibration residuals never include the test group; cross-group near-duplicate genotypes (r >= 0.98) excluded (rule added after the label-free audit; applies to all methods identically) |

Known limitations built into the design: wheat and rice groups are genotype clusters, not breeding families; only SoyNAM has real families;
traits are line means or line effects, not plot-level observations; LightGBM and MLP are not tuned.
