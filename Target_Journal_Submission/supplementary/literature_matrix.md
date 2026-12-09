# Literature matrix (every entry verified against Crossref; see `citation_verification.json`)

Search record: OpenAlex queries saved in `prior_art_hits.jsonl` (script `oa_search.py`), plus Crossref DOI verification (`verify_citations.py`, `pin_dois.py`, `add_candidates.py`). A reference enters the manuscript only if its status is VERIFIED.

## A. Conformal prediction: validity and efficiency

| Key | Reference | DOI | What it contributes | Gap relative to this study |
|---|---|---|---|---|
| vovk2005 | Vladimir Vovk et al. (2005) Algorithmic Learning in a Random World; *Springer eBooks* | https://doi.org/10.1007/b106715 | Foundational monograph; exchangeability-based finite-sample validity | Marginal validity only; no relatedness structure |
| papadopoulos2002 | Papadopoulos et al. (2002) Inductive Confidence Machines for Regression; *Lecture Notes in Computer Science* | 10.1007/3-540-36755-1_29 | Inductive (split) conformal regression | Wastes data; single split is noisy |
| lei2018 | Jing Lei et al. (2018) Distribution-Free Predictive Inference for Regression; *Journal of the American Statistical Association* | https://doi.org/10.1080/01621459.2017.1307116 | Distribution-free split/full conformal regression | Exchangeability assumed; marginal coverage only |
| barber2021jackknife | Barber et al. (2021) Predictive inference with the jackknife+; *The Annals of Statistics* | 10.1214/20-aos1965 | Jackknife+: leave-one-out residuals, covers with 1-2alpha guarantee | Leave-one-out residuals are too optimistic when test lines are less related than training lines |
| vovk2015cross | Vovk (2013) Cross-conformal predictors; *Annals of Mathematics and Artificial Intelligence* | 10.1007/s10472-013-9368-4 | Cross-conformal predictors: K-fold aggregation of conformal p-values | Random folds produce residuals from a relatedness regime the deployment will not face |
| romano2019 | Yaniv Romano et al. (2019) Conformalized Quantile Regression; *neural information processing systems* | https://doi.org/10.48550/arxiv.1905.03222 | Conformalized quantile regression: heteroscedastic intervals | Requires a quantile learner; not tied to genomic relatedness |
| papadopoulos2011 | Papadopoulos (2011) Reliable prediction intervals with regression neural networks; *Neural Networks* | 10.1016/j.neunet.2011.05.008 | Normalized nonconformity measures with a learned difficulty estimator | Difficulty estimated from error models, not from relatedness to training set |
| johansson2014 | Johansson et al. (2014) Regression conformal prediction with random forests; *Machine Learning* | 10.1007/s10994-014-5453-0 | Normalized conformal regression with random forests | Idem |
| vovk2013 | Vovk (2013) Conditional validity of inductive conformal predictors; *Machine Learning* | 10.1007/s10994-013-5355-6 | Conditional validity: Mondrian conformal predictors, training-conditional validity | Mondrian taxonomy must be chosen; here relatedness bins are one concrete choice and a baseline |
| bostrom2020 | Henrik Boström (2020) Mondrian conformal regressors.; *article* | None | Mondrian conformal regressors | Idem |
| barber2021limits | Foygel Barber et al. (2020) The limits of distribution-free conditional predictive inference; *Information and Inference: A Journal of the IMA* | 10.1093/imaiai/iaaa017 | Impossibility of distribution-free exact conditional coverage | Motivates approximate, stratum-wise conditional validity as the target, not exact |
| gibbs2025 | Gibbs et al. (2025) Conformal prediction with conditional guarantees; *Journal of the Royal Statistical Society Series B: Statistical Methodology* | 10.1093/jrsssb/qkaf008 | Conformal prediction with conditional guarantees over covariate classes | Needs a pre-specified function class; no genomic relatedness analysis |
| romano2020equalized | Romano et al. (2020) With Malice Toward None: Assessing Uncertainty via Equalized Coverage; *Harvard Data Science Review* | 10.1162/99608f92.03f00592 | Equalized coverage across protected groups | Groups are given; relatedness is continuous |
| guan2023 | Guan (2022) Localized conformal prediction: a generalized inference framework for conformal prediction; *Biometrika* | 10.1093/biomet/asac040 | Localized conformal prediction (kernel-weighted by covariate proximity) | Weights by covariate distance of the test point to calibration points, not to the *predictor's training set* |
| hore2023 | Hore (2024) Conformal prediction with local weights: randomization enables robust guarantees; *Journal of the Royal Statistical Society Series B: Statistical Methodology* | 10.1093/jrsssb/qkae103 | Conformal prediction with local weights | Idem |
| lin2021 | Zhen Lin et al. (2021) Locally Valid and Discriminative Prediction Intervals for Deep Learning Models; *neural information processing systems* | https://doi.org/10.48550/arxiv.2106.00225 | Locally valid and discriminative intervals for deep learning | Idem |
| tibshirani2019 | Ryan J. Tibshirani et al. (2019) Conformal Prediction Under Covariate Shift; *neural information processing systems* | https://doi.org/10.48550/arxiv.1904.06019 | Weighted conformal under covariate shift (known likelihood ratio) | Requires a density ratio estimate; leave-group-out shift in 1k-marker space is not estimable |
| barber2023 | Barber et al. (2023) Conformal prediction beyond exchangeability; *The Annals of Statistics* | 10.1214/23-aos2276 | Conformal prediction beyond exchangeability | Idem; no group-structured genomic design |
| gibbs2021 | Isaac Gibbs (2021) Adaptive Conformal Inference Under Distribution Shift; *neural information processing systems* | https://doi.org/10.48550/arxiv.2106.00170 | Adaptive conformal inference for online shift | Online setting; genomic selection candidates arrive in batches |
| dunn2023 | Dunn et al. (2022) Distribution-Free Prediction Sets for Two-Layer Hierarchical Models; *Journal of the American Statistical Association* | 10.1080/01621459.2022.2060112 | Prediction sets for two-layer hierarchical models | Hierarchical exchangeability; no continuous relatedness covariate |
| mao2024 | Mao et al. (2023) Valid Model-Free Spatial Prediction; *Journal of the American Statistical Association* | 10.1080/01621459.2022.2147531 | Valid model-free spatial prediction | Spatial dependence, not additive genetic relatedness |
| angelopoulos2023 | Angelopoulos (2023) Conformal Prediction: A Gentle Introduction; *monograph* | 10.1561/9781638281597 | Tutorial | - |

## B. Genomic prediction models and uncertainty

| Key | Reference | DOI | What it contributes | Gap relative to this study |
|---|---|---|---|---|
| meuwissen2001 | Meuwissen et al. (2001) Prediction of Total Genetic Value Using Genome-Wide Dense Marker Maps; *Genetics* | 10.1093/genetics/157.4.1819 | Genomic selection: marker-based prediction of total genetic value | Point prediction |
| vanraden2008 | VanRaden (2008) Efficient Methods to Compute Genomic Predictions; *Journal of Dairy Science* | 10.3168/jds.2007-0980 | GBLUP and the genomic relationship matrix | Point prediction; PEV intervals assume model correctness |
| gianola2008 | Gianola (2008) Reproducing Kernel Hilbert Spaces Regression Methods for Genomic Assisted Prediction of Qu; *Genetics* | 10.1534/genetics.107.084285 | RKHS regression for genomic prediction | Idem |
| perez2014 | Pérez (2014) Genome-Wide Regression and Prediction with the BGLR Statistical Package; *Genetics* | 10.1534/genetics.114.164442 | BGLR package (Bayesian regressions, RKHS); source of the wheat and mice data used here | Credible intervals are model-based |
| endelman2011 | Endelman (2011) Ridge Regression and Other Kernels for Genomic Selection with R Package rrBLUP; *The Plant Genome* | 10.3835/plantgenome2011.08.0024 | rrBLUP and kernel genomic selection | Idem |
| kang2008 | Kang et al. (2008) Efficient Control of Population Structure in Model Organism Association Mapping; *Genetics* | 10.1534/genetics.107.080101 | EMMA: efficient mixed-model REML for kernels | Method used here for variance-component estimation |
| strande2009 | Strandén (2009) Technical note: Derivation of equivalent computing algorithms for genomic predictions and ; *Journal of Dairy Science* | 10.3168/jds.2008-1929 | Reliabilities of genomic predictions derived from prediction-error variances | Model-based reliability, no robustness to relatedness shift |
| heslot2012 | Heslot et al. (2012) Genomic Selection in Plant Breeding: A Comparison of Models; *Crop Science* | 10.2135/cropsci2011.06.0297 | Comparison of genomic selection models in plants | Accuracy, not interval validity |
| crossa2017 | Crossa et al. (2017) Genomic Selection in Plant Breeding: Methods, Models, and Perspectives; *Trends in Plant Science* | 10.1016/j.tplants.2017.08.011 | Review: genomic selection in plant breeding | Accuracy |
| montesinos2021 | Montesinos-López et al. (2021) A review of deep learning applications for genomic selection; *BMC Genomics* | 10.1186/s12864-020-07319-x | Review: deep learning for genomic selection | Accuracy |
| bellot2018 | Bellot et al. (2018) Can Deep Learning Improve Genomic Prediction of Complex Human Traits?; *Genetics* | 10.1534/genetics.118.301298 | Deep learning for genomic prediction of human traits | Accuracy |
| jannink2010 | Jannink et al. (2010) Genomic selection in plant breeding: from theory to practice; *Briefings in Functional Genomics* | 10.1093/bfgp/elq001 | Genomic selection in plant breeding: theory to practice | Accuracy |

## C. Relatedness determines accuracy (basis of the difficulty covariate)

| Key | Reference | DOI | What it contributes | Gap relative to this study |
|---|---|---|---|---|
| habier2007 | Habier et al. (2007) The Impact of Genetic Relationship Information on Genome-Assisted Breeding Values; *Genetics* | 10.1534/genetics.107.081190 | Relatedness drives genome-assisted breeding value accuracy | Accuracy by relationship; no interval procedure |
| habier2013 | Habier et al. (2013) Genomic BLUP Decoded: A Look into the Black Box of Genomic Prediction; *Genetics* | 10.1534/genetics.113.152207 | GBLUP decoded: what the model exploits | Idem |
| clark2012 | Clark et al. (2012) The importance of information on relatives for the prediction of genomic breeding values a; *Genetics Selection Evolution* | 10.1186/1297-9686-44-4 | Importance of relatives in the reference set | Accuracy by relationship |
| pszczola2012 | Pszczola et al. (2012) Reliability of direct genomic values for animals with different relationships within and t; *Journal of Dairy Science* | 10.3168/jds.2011-4338 | Reliability of genomic values depends on relationship to the reference population | Reliability, not conformal coverage |
| wientjes2013 | Wientjes et al. (2013) The Effect of Linkage Disequilibrium and Family Relationships on the Reliability of Genomi; *Genetics* | 10.1534/genetics.112.146290 | Effect of LD and family relationships on reliability | Idem |
| scutari2016 | Scutari et al. (2016) Using Genetic Distance to Infer the Accuracy of Genomic Prediction; *PLOS Genetics* | 10.1371/journal.pgen.1006288 | Genetic distance predicts accuracy of genomic prediction | Distance-accuracy link; no intervals |
| ding2023 | Ding et al. (2023) Polygenic scoring accuracy varies across the genetic ancestry continuum; *Nature* | 10.1038/s41586-023-06079-4 | Polygenic-score accuracy decays continuously with genetic distance from the training data | Human PGS, no interval procedure |
| rincent2012 | Rincent et al. (2012) Maximizing the Reliability of Genomic Selection by Optimizing the Calibration Set of Refer; *Genetics* | 10.1534/genetics.112.141473 | Optimizing the calibration set (CDmean) | Design of training sets |
| isidro2015 | Isidro et al. (2014) Training set optimization under population structure in genomic selection; *Theoretical and Applied Genetics* | 10.1007/s00122-014-2418-4 | Training-set optimisation under population structure | Design of training sets |
| roberts2017 | Roberts et al. (2017) Cross‐validation strategies for data with temporal, spatial, hierarchical, or phylogenetic; *Ecography* | 10.1111/ecog.02881 | Cross-validation for structured data: random CV is optimistic | Validation design principle used here |

## D. Prediction intervals / conformal methods for genetic predictors (closest prior art)

| Key | Reference | DOI | What it contributes | Gap relative to this study |
|---|---|---|---|---|
| kumar2026 | Kumar et al. (2026) Calibrated genomic selection: split-conformal prediction intervals for deep and linear gen; *Frontiers in Plant Science* | 10.3389/fpls.2026.2021142 | Split-conformal intervals for GBLUP and neural genomic predictors in simulated sesame panels; unseen subpopulation vs unseen environment | Simulated data; one global quantile; no relatedness-adaptive width; no group cross-fitting |
| wang2025prs | Wang et al. (2025) Individualized Uncertainty Quantification in Polygenic Risk Scores Using Conformalized Qua; *posted-content* | 10.1101/2025.10.13.682102 | Conformalized quantile regression for individualized PRS intervals | Human biobank; no relatedness-to-training covariate; preprint |
| yun2026 | Yun et al. (2026) Locally adaptive conformal prediction intervals for polygenic score-based phenotype predic; *posted-content* | 10.64898/2026.05.28.26354326 | Clustering-based split conformal with normalized residuals for PGS | Human biobank; strata learned from residuals; preprint |
| hou2024 | Hou et al. (2024) Calibrated prediction intervals for polygenic scores across diverse contexts; *Nature Genetics* | 10.1038/s41588-024-01792-w | CalPred: calibrated PGS intervals across contexts (ancestry, age, sex, ...) | Parametric, requires contextual covariates; human |
| xu2025predinterval | Xu et al. (2025) Statistical construction of calibrated prediction intervals for polygenic score-based phen; *Nature Genetics* | 10.1038/s41588-025-02360-6 | PredInterval: non-parametric calibrated PGS intervals | Human; no group-structured calibration |
| shi2026 | Shi et al. (2026) CalPred yields calibrated intervals for polygenic risk prediction; *posted-content* | 10.64898/2026.04.21.26351410 | CalPred maintains calibration across contexts | Preprint; human |
| xu2026 | Xu et al. (2026) Calibrated Prediction Intervals for Polygenic Scores: Updated Comparisons, Contextual Cali; *posted-content* | 10.64898/2026.05.15.26353336 | Comparison CalPred/PredInterval; contextual calibration via normalisation | Preprint; human |

## E. Applicability-domain analogues

| Key | Reference | DOI | What it contributes | Gap relative to this study |
|---|---|---|---|---|
| eklund2012 | Eklund et al. (2012) Application of Conformal Prediction in QSAR; *IFIP Advances in Information and Communication Technology* | 10.1007/978-3-642-33412-2_17 | Conformal prediction applied in QSAR modelling | Chemistry |
| klingspohn2017 | Klingspohn et al. (2017) Efficiency of different measures for defining the applicability domain of classification m; *Journal of Cheminformatics* | 10.1186/s13321-017-0230-2 | Applicability-domain measures (distance to training data) for classifiers | Chemistry; classification |

## F. Data, software and statistics

| Key | Reference | DOI | What it contributes | Gap relative to this study |
|---|---|---|---|---|
| spindel2015 | Spindel et al. (2015) Correction: Genomic Selection and Association Mapping in Rice (Oryza sativa): Effect of Tr; *PLOS Genetics* | 10.1371/journal.pgen.1005350 | Rice breeding-line genotypes and 2012 yield trials (data used) | - |
| song2017 | Song et al. (2017) Genetic Characterization of the Soybean Nested Association Mapping Population; *The Plant Genome* | 10.3835/plantgenome2016.10.0109 | SoyNAM population construction and genotyping (data used) | - |
| diers2018 | Brian W. Diers et al. (2018) Genetic Architecture of Soybean Yield and Agronomic Traits; *G3 Genes Genomes Genetics* | https://doi.org/10.1534/g3.118.200332 | SoyNAM phenotypes (data used) | - |
| xavier2016 | Xavier et al. (2016) Assessing Predictive Properties of Genome-Wide Selection in Soybeans; *G3 Genes|Genomes|Genetics* | 10.1534/g3.116.032268 | Genomic prediction in SoyNAM | - |
| valdar2006 | Valdar et al. (2006) Genome-wide genetic association of complex traits in heterogeneous stock mice; *Nature Genetics* | 10.1038/ng1840 | Heterogeneous-stock mice (development data only) | - |
| legarra2008 | Legarra et al. (2008) Performance of Genomic Selection in Mice; *Genetics* | 10.1534/genetics.108.088575 | Genomic selection in mice | - |
| crossa2010 | Crossa et al. (2010) Prediction of Genetic Values of Quantitative Traits in Plant Breeding Using Pedigree and M; *Genetics* | 10.1534/genetics.110.118521 | Genomic prediction with pedigree and markers in CIMMYT wheat | - |
| crossa2014 | Crossa et al. (2013) Genomic prediction in CIMMYT maize and wheat breeding programs; *Heredity* | 10.1038/hdy.2013.16 | Genomic prediction in CIMMYT maize and wheat programmes | - |
| ke2017 | Guolin Ke et al. (2017) LightGBM: A Highly Efficient Gradient Boosting Decision Tree; *neural information processing systems* | None | LightGBM | - |
| paszke2019 | Adam Paszke et al. (2019) PyTorch: An Imperative Style, High-Performance Deep Learning Library; *neural information processing systems* | https://doi.org/10.48550/arxiv.1912.01703 | PyTorch | - |
| wilcoxon1945 | Wilcoxon (1945) Individual Comparisons by Ranking Methods; *Biometrics Bulletin* | 10.2307/3001968 | Signed-rank test | - |
| holm1979 | Sture Holm (1979) A Simple Sequentially Rejective Multiple Test Procedure; *Scandinavian Journal of Statistics* | None | Holm step-down correction | - |
| efron1979 | Efron (1979) Bootstrap Methods: Another Look at the Jackknife; *The Annals of Statistics* | 10.1214/aos/1176344552 | Bootstrap | - |
| gneiting2007 | Gneiting (2007) Strictly Proper Scoring Rules, Prediction, and Estimation; *Journal of the American Statistical Association* | 10.1198/016214506000001437 | Proper scoring rules (interval score) | - |
| winkler1972 | Winkler (1972) A Decision-Theoretic Approach to Interval Estimation; *Journal of the American Statistical Association* | 10.1080/01621459.1972.10481224 | Winkler score origin | - |
| demsar2006 | Janez Demšar (2006) Statistical Comparisons of Classifiers over Multiple Data Sets; *Journal of Machine Learning Research* | None | Non-parametric comparisons over multiple datasets | - |
| ward1963 | Ward (1963) Hierarchical Grouping to Optimize an Objective Function; *Journal of the American Statistical Association* | 10.1080/01621459.1963.10500845 | Ward hierarchical clustering | - |
| kerby2014 | Kerby (2014) The Simple Difference Formula: An Approach to Teaching Nonparametric Correlation; *Comprehensive Psychology* | 10.2466/11.it.3.1 | Matched-pairs rank-biserial effect size | - |
| patterson1971 | PATTERSON (1971) Recovery of inter-block information when block sizes are unequal; *Biometrika* | 10.1093/biomet/58.3.545 | REML | - |
