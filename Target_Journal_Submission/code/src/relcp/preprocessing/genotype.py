"""Fold-wise genotype preprocessing and relationship matrices.

All statistics (marker means / standard deviations used for imputation, centring and scaling) are computed from
the *training lines of the current outer fold only* and then applied to every line, so no information from the
held-out lines (genotypes or phenotypes) enters the fitted representation.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class FoldContext:
    """Per-outer-fold container: standardised markers, linear and RBF kernels, relatedness helper, eigen-cache."""

    Z: np.ndarray                    # (n, p) float32 standardised genotypes (train statistics)
    K: np.ndarray                    # (n, n) float32 linear kernel  Z Z' / p   (mean train diagonal = 1)
    Kr: np.ndarray                   # (n, n) float32 Gaussian kernel exp(-d^2 / h), h = median train d^2
    train_idx: np.ndarray
    cache: dict = field(default_factory=dict)

    def kernel(self, name: str) -> np.ndarray:
        return self.K if name == "linear" else self.Kr


def standardise_fold(X: np.ndarray, train_idx: np.ndarray, min_sd: float = 1e-3) -> np.ndarray:
    """Impute (train mean), centre (train mean) and scale (train SD) all lines using training statistics only."""
    Xt = X[train_idx]
    mu = np.nanmean(Xt, axis=0)
    mu = np.where(np.isnan(mu), 0.0, mu)
    Xi = np.where(np.isnan(X), mu, X)
    sd = np.sqrt(np.mean((Xi[train_idx] - mu) ** 2, axis=0))
    sd = np.maximum(sd, min_sd)
    return ((Xi - mu) / sd).astype(np.float32)


def build_fold_context(X: np.ndarray, train_idx: np.ndarray) -> FoldContext:
    Z = standardise_fold(X, train_idx)
    p = Z.shape[1]
    K = (Z @ Z.T) / np.float32(p)
    dg = np.diag(K)
    d2 = dg[:, None] + dg[None, :] - 2.0 * K
    tr = np.asarray(train_idx)
    sub = d2[np.ix_(tr, tr)]
    iu = np.triu_indices(len(tr), 1)
    h = float(np.median(sub[iu]))
    Kr = np.exp(-np.maximum(d2, 0) / max(h, 1e-8)).astype(np.float32)
    return FoldContext(Z=Z, K=K.astype(np.float32), Kr=Kr, train_idx=tr)


def relatedness(K: np.ndarray, targets: np.ndarray, support: np.ndarray, k: int = 10) -> np.ndarray:
    """rho(x; S): mean of the k largest genomic relationships between line x and the lines in S.

    Uses genotypes only (no phenotypes).  ``targets`` and ``support`` are index arrays into K; a target that is
    also in the support set never matches itself (self-relationship is excluded).
    """
    sub = K[np.ix_(targets, support)].copy()
    same = targets[:, None] == support[None, :]
    sub[same] = -np.inf
    k = min(k, sub.shape[1] - 1)
    part = np.partition(sub, -k, axis=1)[:, -k:]
    return part.mean(axis=1).astype(np.float64)


def cross_group_near_duplicates(X: np.ndarray, groups: np.ndarray, r_min: float = 0.98) -> np.ndarray:
    """Boolean mask of lines that have a near-identical genotype (Pearson r >= r_min over standardised markers)
    in a *different* group.  Label-free.  Such lines defeat a leave-group-out design because a genotype twin of the
    held-out line sits in the training groups.
    """
    n = X.shape[0]
    ctx = build_fold_context(X, np.arange(n))
    K = ctx.K.astype(np.float64)
    dg = np.sqrt(np.diag(K))
    R = K / dg[:, None] / dg[None, :]
    diff = groups[:, None] != groups[None, :]
    hit = (R >= r_min) & diff
    return hit.any(axis=1)
