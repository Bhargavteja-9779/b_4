"""Generate literature_matrix.md from citation_verification.json + the curated role/gap annotations below."""
import json, pathlib
H = pathlib.Path(__file__).parent
ver = {r["key"]: r for r in json.load(open(H / "citation_verification.json"))}
ROWS = [
 ("A. Conformal prediction: validity and efficiency", [
  ("vovk2005", "Foundational monograph; exchangeability-based finite-sample validity", "Marginal validity only; no relatedness structure"),
  ("papadopoulos2002", "Inductive (split) conformal regression", "Wastes data; single split is noisy"),
  ("lei2018", "Distribution-free split/full conformal regression", "Exchangeability assumed; marginal coverage only"),
  ("barber2021jackknife", "Jackknife+: leave-one-out residuals, covers with 1-2alpha guarantee", "Leave-one-out residuals are too optimistic when test lines are less related than training lines"),
  ("vovk2015cross", "Cross-conformal predictors: K-fold aggregation of conformal p-values", "Random folds produce residuals from a relatedness regime the deployment will not face"),
  ("romano2019", "Conformalized quantile regression: heteroscedastic intervals", "Requires a quantile learner; not tied to genomic relatedness"),
  ("papadopoulos2011", "Normalized nonconformity measures with a learned difficulty estimator", "Difficulty estimated from error models, not from relatedness to training set"),
  ("johansson2014", "Normalized conformal regression with random forests", "Idem"),
  ("vovk2013", "Conditional validity: Mondrian conformal predictors, training-conditional validity", "Mondrian taxonomy must be chosen; here relatedness bins are one concrete choice and a baseline"),
  ("bostrom2020", "Mondrian conformal regressors", "Idem"),
  ("barber2021limits", "Impossibility of distribution-free exact conditional coverage", "Motivates approximate, stratum-wise conditional validity as the target, not exact"),
  ("gibbs2025", "Conformal prediction with conditional guarantees over covariate classes", "Needs a pre-specified function class; no genomic relatedness analysis"),
  ("romano2020equalized", "Equalized coverage across protected groups", "Groups are given; relatedness is continuous"),
  ("guan2023", "Localized conformal prediction (kernel-weighted by covariate proximity)", "Weights by covariate distance of the test point to calibration points, not to the *predictor's training set*"),
  ("hore2023", "Conformal prediction with local weights", "Idem"),
  ("lin2021", "Locally valid and discriminative intervals for deep learning", "Idem"),
  ("tibshirani2019", "Weighted conformal under covariate shift (known likelihood ratio)", "Requires a density ratio estimate; leave-group-out shift in 1k-marker space is not estimable"),
  ("barber2023", "Conformal prediction beyond exchangeability", "Idem; no group-structured genomic design"),
  ("gibbs2021", "Adaptive conformal inference for online shift", "Online setting; genomic selection candidates arrive in batches"),
  ("dunn2023", "Prediction sets for two-layer hierarchical models", "Hierarchical exchangeability; no continuous relatedness covariate"),
  ("mao2024", "Valid model-free spatial prediction", "Spatial dependence, not additive genetic relatedness"),
  ("angelopoulos2023", "Tutorial", "-")]),
 ("B. Genomic prediction models and uncertainty", [
  ("meuwissen2001", "Genomic selection: marker-based prediction of total genetic value", "Point prediction"),
  ("vanraden2008", "GBLUP and the genomic relationship matrix", "Point prediction; PEV intervals assume model correctness"),
  ("gianola2008", "RKHS regression for genomic prediction", "Idem"),
  ("perez2014", "BGLR package (Bayesian regressions, RKHS); source of the wheat and mice data used here", "Credible intervals are model-based"),
  ("endelman2011", "rrBLUP and kernel genomic selection", "Idem"),
  ("kang2008", "EMMA: efficient mixed-model REML for kernels", "Method used here for variance-component estimation"),
  ("strande2009", "Reliabilities of genomic predictions derived from prediction-error variances", "Model-based reliability, no robustness to relatedness shift"),
  ("heslot2012", "Comparison of genomic selection models in plants", "Accuracy, not interval validity"),
  ("crossa2017", "Review: genomic selection in plant breeding", "Accuracy"),
  ("montesinos2021", "Review: deep learning for genomic selection", "Accuracy"),
  ("bellot2018", "Deep learning for genomic prediction of human traits", "Accuracy"),
  ("jannink2010", "Genomic selection in plant breeding: theory to practice", "Accuracy")]),
 ("C. Relatedness determines accuracy (basis of the difficulty covariate)", [
  ("habier2007", "Relatedness drives genome-assisted breeding value accuracy", "Accuracy by relationship; no interval procedure"),
  ("habier2013", "GBLUP decoded: what the model exploits", "Idem"),
  ("clark2012", "Importance of relatives in the reference set", "Accuracy by relationship"),
  ("pszczola2012", "Reliability of genomic values depends on relationship to the reference population", "Reliability, not conformal coverage"),
  ("wientjes2013", "Effect of LD and family relationships on reliability", "Idem"),
  ("scutari2016", "Genetic distance predicts accuracy of genomic prediction", "Distance-accuracy link; no intervals"),
  ("ding2023", "Polygenic-score accuracy decays continuously with genetic distance from the training data", "Human PGS, no interval procedure"),
  ("rincent2012", "Optimizing the calibration set (CDmean)", "Design of training sets"),
  ("isidro2015", "Training-set optimisation under population structure", "Design of training sets"),
  ("roberts2017", "Cross-validation for structured data: random CV is optimistic", "Validation design principle used here")]),
 ("D. Prediction intervals / conformal methods for genetic predictors (closest prior art)", [
  ("kumar2026", "Split-conformal intervals for GBLUP and neural genomic predictors in simulated sesame panels; unseen subpopulation vs unseen environment", "Simulated data; one global quantile; no relatedness-adaptive width; no group cross-fitting"),
  ("wang2025prs", "Conformalized quantile regression for individualized PRS intervals", "Human biobank; no relatedness-to-training covariate; preprint"),
  ("yun2026", "Clustering-based split conformal with normalized residuals for PGS", "Human biobank; strata learned from residuals; preprint"),
  ("hou2024", "CalPred: calibrated PGS intervals across contexts (ancestry, age, sex, ...)", "Parametric, requires contextual covariates; human"),
  ("xu2025predinterval", "PredInterval: non-parametric calibrated PGS intervals", "Human; no group-structured calibration"),
  ("shi2026", "CalPred maintains calibration across contexts", "Preprint; human"),
  ("xu2026", "Comparison CalPred/PredInterval; contextual calibration via normalisation", "Preprint; human")]),
 ("E. Applicability-domain analogues", [
  ("eklund2012", "Conformal prediction applied in QSAR modelling", "Chemistry"),
  ("klingspohn2017", "Applicability-domain measures (distance to training data) for classifiers", "Chemistry; classification")]),
 ("F. Data, software and statistics", [
  ("spindel2015", "Rice breeding-line genotypes and 2012 yield trials (data used)", "-"),
  ("song2017", "SoyNAM population construction and genotyping (data used)", "-"),
  ("diers2018", "SoyNAM phenotypes (data used)", "-"),
  ("xavier2016", "Genomic prediction in SoyNAM", "-"),
  ("valdar2006", "Heterogeneous-stock mice (development data only)", "-"),
  ("legarra2008", "Genomic selection in mice", "-"),
  ("crossa2010", "Genomic prediction with pedigree and markers in CIMMYT wheat", "-"),
  ("crossa2014", "Genomic prediction in CIMMYT maize and wheat programmes", "-"),
  ("ke2017", "LightGBM", "-"), ("paszke2019", "PyTorch", "-"),
  ("wilcoxon1945", "Signed-rank test", "-"), ("holm1979", "Holm step-down correction", "-"), ("efron1979", "Bootstrap", "-"),
  ("gneiting2007", "Proper scoring rules (interval score)", "-"), ("winkler1972", "Winkler score origin", "-"),
  ("demsar2006", "Non-parametric comparisons over multiple datasets", "-"), ("ward1963", "Ward hierarchical clustering", "-"),
  ("kerby2014", "Matched-pairs rank-biserial effect size", "-"), ("patterson1971", "REML", "-")]),
]
out = ["# Literature matrix (every entry verified against Crossref; see `citation_verification.json`)\n",
       "Search record: OpenAlex queries saved in `prior_art_hits.jsonl` (script `oa_search.py`), plus Crossref DOI verification (`verify_citations.py`, "
       "`pin_dois.py`, `add_candidates.py`). A reference enters the manuscript only if its status is VERIFIED.\n"]
for sec, rows in ROWS:
    out += [f"## {sec}\n", "| Key | Reference | DOI | What it contributes | Gap relative to this study |", "|---|---|---|---|---|"]
    for key, what, gap in rows:
        v = ver[key]
        au = (v["authors"][0].split(",")[0] if v.get("authors") else "?") + (" et al." if len(v.get("authors", [])) > 2 else "")
        out.append(f'| {key} | {au} ({v["year"]}) {v["title"][:90]}; *{v.get("container") or v.get("type")}* | {v.get("doi")} | {what} | {gap} |')
    out.append("")
(H.parent / "literature_matrix.md").write_text("\n".join(out))
print(len(out), "lines")
missing = [k for _, rows in ROWS for k, *_ in rows if k not in ver]
print("missing keys:", missing)
