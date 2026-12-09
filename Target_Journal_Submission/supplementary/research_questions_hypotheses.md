# Research questions and pre-specified hypotheses

All hypotheses were written into `code/scripts/analyze.py` as test families before the full-evaluation results existed. Quick-mode
output (reduced data) was inspected only to debug code and figures.

## Research questions

* **RQ1.** How large is the loss in predictive ability and in interval validity when candidates come from groups unseen in training,
  compared with ordinary random cross-validation, in real crop panels?
* **RQ2.** Do standard intervals (Gaussian plug-in, model-based PEV, split conformal, random-fold cross-conformal) keep their nominal coverage under that shift?
* **RQ3.** Does calibrating on group-wise cross-fitted residuals restore marginal coverage, and does relatedness normalisation (RM-CP)
  further reduce the dependence of coverage on the candidate's relatedness to the training set?
* **RQ4.** What does validity cost in interval width and computation, and how sensitive are the conclusions to design choices
  (training size, marker density, label noise, number of folds/clusters, k, nominal level, shift definition)?
* **RQ5.** Does the added information change a decision? (selection of the top candidates by lower bound versus by point prediction)

## Hypotheses (unit of analysis: dataset x trait cell, seeds averaged; Holm correction within each family)

| Id | Statement | Test |
|---|---|---|
| H1 | Pearson r is lower under leave-group-out than under random 5-fold CV | paired Wilcoxon signed-rank, one-sided, per model |
| H2 | Baseline intervals (Gaussian, PEV, split, random-fold cross-conformal) have coverage < 0.90 under leave-group-out | one-sample Wilcoxon on (coverage - 0.90), one-sided |
| H3 | RM-CP |coverage - 0.90| is smaller than each baseline's | paired Wilcoxon, one-sided |
| H4 | RM-CP mean absolute deviation of coverage across relatedness quintiles is smaller than each baseline's | paired Wilcoxon, one-sided |
| H5 | RM-CP width is not materially larger than group cross-conformal or split conformal (exploratory, two-sided) | paired Wilcoxon, two-sided; effect size and CI reported |

Effect sizes: matched-pairs rank-biserial correlation. Intervals: bootstrap percentile CIs over cells; group-cluster bootstrap for
coverage. Failure of any hypothesis is a reportable result.
