# Novelty statement and prior-art defence

## Proposed contribution (what is claimed, and what is not)

**RM-CP (relatedness-matched conformal prediction)** is a prediction-interval procedure for genomic predictors of unphenotyped
candidate lines. It combines three ingredients, each of which exists separately in the literature:

1. **Group cross-fitting for the calibration residuals.** Calibration residuals come from inner folds that leave whole
   groups (families / genotype clusters) out, so the residual distribution reflects the relatedness regime of a candidate
   that belongs to a group absent from training (cross-conformal, Vovk 2015, with group-wise folds).
2. **A scalar, genotype-only relatedness covariate rho(x)** (mean of the k largest standardised genomic relationships to the
   lines the predictor was trained on). It is evaluated for calibration lines relative to the training set of the model that predicted
   them, and for candidates relative to the final training set: this is the "matching".
3. **A cross-fitted difficulty function sigma(rho)** that normalises the scores (normalised conformal prediction, Papadopoulos et al.
   2011), fitted so that no score influences its own scale.

The **claim** is empirical and methodological: *in real crop panels with real or cluster-defined group shift, conformal
intervals calibrated by random cross-validation under-cover; matching the calibration regime to the deployment regime and
scaling by relatedness restores marginal and relatedness-conditional coverage, at a measured width cost*. The specific
hypotheses and their outcomes are in the manuscript; negative outcomes are reported as such.

**Not claimed:** a new coverage theorem; exact conditional coverage (impossible distribution-free; Barber et al. 2021);
superiority of the difficulty-function family beyond the datasets studied; a new genomic prediction model; validity for
selection in environments or years not represented in the data.

## Closest prior art and how this work differs

| Prior work | What it does | Difference |
|---|---|---|
| Kumar et al. 2026, *Front. Plant Sci.* (same journal) | Split conformal for GBLUP/neural predictors on **simulated** sesame panels, unseen subpopulation vs unseen environment | Real crop data, real family hold-outs (SoyNAM), group cross-fitting rather than a single random calibration split, relatedness-adaptive widths, ablations, robustness grid |
| Wang et al. 2025 (bioRxiv); Yun et al. 2026 (medRxiv) | Conformalised quantile regression / clustered normalised residuals for human PGS in biobanks | Humans, preprints; strata learned from residuals; no relatedness-to-training covariate; no group-structured calibration |
| Hou et al. 2024; Xu et al. 2025 (*Nat. Genet.*); Shi et al. 2026; Xu et al. 2026 | CalPred and PredInterval: calibrated PGS intervals across contexts | Human; contextual covariates supplied by the user (ancestry PCs, age, sex); no leave-group-out calibration |
| Ding et al. 2023; Scutari et al. 2016; Pszczola et al. 2012; Habier et al. 2007 | Accuracy depends on genetic distance / relationship to the training set | Explains *why* residual scale depends on relatedness; none turns it into interval construction with a finite-sample guarantee argument |
| Guan 2023; Hore & Barber 2023 | Localised conformal (kernel weights in covariate space) | Distance to calibration points, not to the predictor's training set; no genomic design |
| Papadopoulos et al. 2011; Johansson et al. 2014 | Normalised conformal regression | Difficulty from an error model; here from genomic relatedness with cross-fitting |
| Klingspohn et al. 2017; Eklund et al. 2012 | Applicability domain / conformal prediction in QSAR | Chemistry, similarity-based; the idea "distance to training set predicts error" is **not new in general**, only its use in crop genomic prediction interval calibration |

## Honest assessment of novelty

* Incremental, application-specific. Every component has precedent; the combination, the group-matched calibration regime
  and the extensive real-data evaluation for crop genomic prediction are what is new (to the best of a documented but finite
  search, see `literature/prior_art_hits.jsonl`).
* A genuine risk: a reviewer may judge the contribution as an application of known tools. The defence rests on the evidence that
  the *calibration regime* (random vs group cross-fitting) is the decisive factor, which the ablation isolates, and on the reported negative results.
* The prior-art search covered OpenAlex (queries recorded) and the Crossref index. Unpublished or non-indexed work could exist.
* The record of the initial screening of alternative topics (done before the context reset that preceded this file) was not persisted as a
  file; only the final decision and the prior-art evidence are archived.
