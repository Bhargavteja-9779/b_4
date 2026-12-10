"""Covariate-shift weights and the weighted conformal quantile (Tibshirani et al., 2019).

Pure functions, genotypes only (no phenotype enters the weights).  The weights estimate the density ratio of the
unlabelled candidate lines (test fold) to the training lines.
"""
from __future__ import annotations

import warnings

import numpy as np
from scipy.sparse.linalg import eigsh
from sklearn.linear_model import LogisticRegression


def principal_coordinates(K: np.ndarray, idx: np.ndarray, n_pc: int) -> np.ndarray:
    """Top ``n_pc`` principal coordinates of the centred relationship matrix restricted to ``idx`` (label-free)."""
    Ks = K[np.ix_(idx, idx)].astype(np.float64)
    Ks = Ks - Ks.mean(0, keepdims=True) - Ks.mean(1, keepdims=True) + Ks.mean()
    k = int(min(n_pc, len(idx) - 2))
    v0 = np.random.RandomState(0).rand(len(idx)) - 0.5  # fixed start vector: deterministic ARPACK
    w, V = eigsh(Ks, k=k, which="LA", v0=v0)
    o = np.argsort(w)[::-1]
    w, V = np.maximum(w[o], 0.0), V[:, o]
    pcs = V * np.sqrt(w)
    sd = pcs.std(0)
    return pcs / np.maximum(sd, 1e-12)


def _ratio(feat: np.ndarray, is_test: np.ndarray, C: float, clip: float) -> np.ndarray:
    clf = LogisticRegression(C=C, max_iter=1000)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)  # scikit-learn >= 1.10 announces a rename of C
        clf.fit(feat, is_test.astype(int))
    p = np.clip(clf.predict_proba(feat)[:, 1], clip, 1.0 - clip)
    n1, n0 = float(is_test.sum()), float((~is_test).sum())
    return (n0 / n1) * p / (1.0 - p)


def pc_weights(K: np.ndarray, tr: np.ndarray, te: np.ndarray, n_pc: int = 10, C: float = 1.0, clip: float = 0.01):
    """Density-ratio weights from a penalised logistic regression on the principal coordinates.

    Returns (w_full, ess): ``w_full`` has length K.shape[0] (NaN outside tr and te); ``ess`` is the effective sample
    size of the training-line weights.
    """
    idx = np.concatenate([tr, te])
    feat = principal_coordinates(K, idx, n_pc)
    is_test = np.concatenate([np.zeros(len(tr), bool), np.ones(len(te), bool)])
    w = _ratio(feat, is_test, C, clip)
    w_full = np.full(K.shape[0], np.nan)
    w_full[idx] = w
    wt = w[: len(tr)]
    return w_full, float(wt.sum() ** 2 / np.sum(wt**2))


def rho_weights(rho_cal: np.ndarray, rho_te: np.ndarray, C: float = 1.0, clip: float = 0.01):
    """Density-ratio weights in the one-dimensional relatedness covariate (calibration vs test)."""
    f = np.concatenate([rho_cal, rho_te])[:, None]
    f = (f - f.mean()) / max(f.std(), 1e-12)
    is_test = np.concatenate([np.zeros(len(rho_cal), bool), np.ones(len(rho_te), bool)])
    w = _ratio(f, is_test, C, clip)
    wc = w[: len(rho_cal)]
    return wc, w[len(rho_cal):], float(wc.sum() ** 2 / np.sum(wc**2))


def weighted_halfwidth(scores: np.ndarray, w_cal: np.ndarray, w_te: np.ndarray, alpha: float):
    """Per-test-line half-width: the (1 - alpha) quantile of sum_i p_i delta_{s_i} + p_inf delta_{+inf}.

    Where the quantile is +inf the half-width is the largest score (as for the unweighted procedures); the boolean
    mask ``capped`` marks those lines.
    """
    scores = np.asarray(scores, float)
    o = np.argsort(scores, kind="stable")
    s, cw = scores[o], np.cumsum(np.asarray(w_cal, float)[o])
    thr = (1.0 - alpha) * (cw[-1] + np.asarray(w_te, float))
    k = np.searchsorted(cw, thr, side="left")
    capped = k >= len(s)
    return s[np.minimum(k, len(s) - 1)], capped
