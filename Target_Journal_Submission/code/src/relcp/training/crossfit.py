"""Fold construction and cross-fitted (out-of-fold) residuals."""
from __future__ import annotations

import numpy as np

from relcp.preprocessing.genotype import relatedness


def random_folds(idx: np.ndarray, n_folds: int, rng: np.random.Generator) -> list[np.ndarray]:
    perm = rng.permutation(idx)
    return [np.sort(a) for a in np.array_split(perm, n_folds)]


def group_folds(idx: np.ndarray, groups: np.ndarray, n_folds: int, rng: np.random.Generator) -> list[np.ndarray]:
    """Partition *groups* (not lines) into folds, greedily balancing fold sizes; a group is never split."""
    labs = groups[idx]
    uniq, counts = np.unique(labs, return_counts=True)
    n_folds = min(n_folds, len(uniq))
    order = rng.permutation(len(uniq))
    order = order[np.argsort(-counts[order], kind="stable")]  # large groups first, ties broken at random
    loads = np.zeros(n_folds)
    assign = {}
    for j in order:
        f = int(np.argmin(loads + rng.random(n_folds) * 1e-6))
        assign[uniq[j]] = f
        loads[f] += counts[j]
    fold_of = np.array([assign[g] for g in labs])
    return [np.sort(idx[fold_of == f]) for f in range(n_folds)]


def crossfit(model, ctx, tr: np.ndarray, y_all: np.ndarray, folds: list[np.ndarray], seed: int, state, K, k_rel: int,
             reestimate: bool = False, te: np.ndarray | None = None):
    """Out-of-fold predictions and relatedness for every training line.

    Each line is predicted by a model fitted on the other folds only; its relatedness is measured against exactly
    the lines that model was fitted on.  Returns (indices, predictions, relatedness, fold-id) aligned with ``np.concatenate(folds)``.
    """
    idxs, preds, rhos, fids, te_preds = [], [], [], [], []
    for j, hold in enumerate(folds):
        sub = np.setdiff1d(tr, hold, assume_unique=False)
        fitted = model.fit(ctx, sub, y_all[sub], seed=seed * 100 + j, state=state, reestimate=reestimate)
        preds.append(fitted.predict(hold))
        if te is not None:                      # predictions of every fold model at the candidates (for CV+ intervals)
            te_preds.append(fitted.predict(te))
        rhos.append(relatedness(K, hold, sub, k_rel))
        idxs.append(hold)
        fids.append(np.full(len(hold), j))
    out = (np.concatenate(idxs), np.concatenate(preds), np.concatenate(rhos), np.concatenate(fids))
    return out if te is None else (*out, np.stack(te_preds, axis=1))
