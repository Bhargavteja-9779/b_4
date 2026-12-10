"""Conformal building blocks (pure functions, no I/O).

Notation: e_i are calibration residuals y_i - f(x_i) obtained from predictors that did NOT see line i;
rho_i is the genomic relatedness (to the lines that predictor DID see) of line i.
"""
from __future__ import annotations

import numpy as np
from sklearn.isotonic import IsotonicRegression


def conformal_quantile(scores: np.ndarray, alpha: float) -> float:
    """Finite-sample-corrected empirical quantile: the ceil((n+1)(1-alpha))-th smallest score."""
    s = np.sort(np.asarray(scores, dtype=np.float64))
    n = len(s)
    k = int(np.ceil((n + 1) * (1.0 - alpha)))
    return float(s[min(k, n) - 1])  # if k > n the interval would be infinite; we fall back to the largest score


class RelatednessScale:
    """Difficulty function sigma(rho) ~ E|e| given relatedness (expected to be non-increasing in rho).

    kind = "isotonic": monotone non-increasing step function (pool-adjacent-violators)
    kind = "linear"  : least-squares line |e| = a + b*rho
    kind = "binned"  : piecewise-linear interpolation of per-quantile-bin means (5 bins)
    All variants extrapolate flat outside the calibration range of rho (documented limitation) and are floored at
    ``min_frac * mean|e|``.
    """

    def __init__(self, rho: np.ndarray, abs_err: np.ndarray, min_frac: float = 0.05, kind: str = "isotonic"):
        self.kind = kind
        self.floor = float(min_frac * np.mean(abs_err))
        self.lo, self.hi = float(np.min(rho)), float(np.max(rho))
        if kind == "isotonic":
            self.iso = IsotonicRegression(increasing=False, out_of_bounds="clip")
            self.iso.fit(rho, abs_err)
        elif kind == "linear":
            self.coef = np.polyfit(rho, abs_err, 1) if np.ptp(rho) > 1e-12 else np.array([0.0, float(np.mean(abs_err))])
        elif kind == "binned":
            edges = np.quantile(rho, np.linspace(0, 1, 6))
            b = np.clip(np.searchsorted(edges[1:-1], rho, side="right"), 0, 4)
            cs = [rho[b == i].mean() for i in range(5) if np.any(b == i)]
            vs = [abs_err[b == i].mean() for i in range(5) if np.any(b == i)]
            self.cs, self.vs = np.array(cs), np.array(vs)
        else:
            raise ValueError(kind)

    def __call__(self, rho: np.ndarray) -> np.ndarray:
        if self.kind == "isotonic":
            v = self.iso.predict(rho)
        elif self.kind == "linear":
            v = np.polyval(self.coef, np.clip(rho, self.lo, self.hi))
        else:
            v = np.interp(rho, self.cs, self.vs)
        return np.maximum(v, self.floor)


def normalized_interval(yhat: np.ndarray, rho_te: np.ndarray, rho_cal: np.ndarray, e_cal: np.ndarray, alpha: float,
                        min_frac: float = 0.05, fold_cal: np.ndarray | None = None, kind: str = "isotonic"):
    """Relatedness-normalised conformal interval.

    With ``fold_cal`` (cross-fitting folds of the calibration residuals) the difficulty function used to scale each
    calibration score is fitted on the *other* folds only, so a score never influences its own scale (required for
    the exchangeability argument behind normalised conformal prediction).  Without ``fold_cal`` the scale is fitted
    on all calibration points ("naive", in-sample): kept as an ablation because it over-fits and under-covers.
    """
    a = np.abs(e_cal)
    sig_all = RelatednessScale(rho_cal, a, min_frac, kind)
    if fold_cal is None:
        scores = a / sig_all(rho_cal)
    else:
        scores = np.empty_like(a)
        for j in np.unique(fold_cal):
            m = fold_cal == j
            scores[m] = a[m] / RelatednessScale(rho_cal[~m], a[~m], min_frac, kind)(rho_cal[m])
    q = conformal_quantile(scores, alpha)
    half = q * sig_all(rho_te)
    return yhat - half, yhat + half


def mondrian_interval(yhat: np.ndarray, rho_te: np.ndarray, rho_cal: np.ndarray, e_cal: np.ndarray, alpha: float,
                      n_bins: int = 5, min_bin: int = 20):
    """Relatedness-Mondrian conformal: one conformal quantile per relatedness bin (bins from calibration rho).

    Bins with fewer than ``min_bin`` calibration points fall back to the pooled quantile.
    """
    edges = np.quantile(rho_cal, np.linspace(0, 1, n_bins + 1)[1:-1])
    b_cal = np.searchsorted(edges, rho_cal, side="right")
    b_te = np.searchsorted(edges, rho_te, side="right")
    pooled = conformal_quantile(np.abs(e_cal), alpha)
    half = np.empty(len(yhat))
    for b in range(n_bins):
        s = np.abs(e_cal[b_cal == b])
        half[b_te == b] = conformal_quantile(s, alpha) if len(s) >= min_bin else pooled
    return yhat - half, yhat + half


def symmetric_interval(yhat: np.ndarray, e_cal: np.ndarray, alpha: float):
    q = conformal_quantile(np.abs(e_cal), alpha)
    return yhat - q, yhat + q


def cv_plus_interval(pred_te_folds: np.ndarray, fid_cal: np.ndarray, e_cal: np.ndarray, alpha: float):
    """CV+ interval (Barber et al., 2021): lower = floor(alpha (n+1))-th smallest of mu_{k(i)}(x) - R_i, upper =
    ceil((1-alpha)(n+1))-th smallest of mu_{k(i)}(x) + R_i, with R_i the absolute out-of-fold residual and k(i) the fold of
    calibration line i.  ``pred_te_folds`` has one column per fold model.  Folds made of whole groups give the group CV+,
    a K-fold analogue of the hierarchical jackknife+ of Lee, Barber and Willett (2026).  If a rank falls outside 1..n the
    corresponding bound is the extreme value (finite fallback, as for the other procedures).
    """
    R = np.abs(np.asarray(e_cal, float))
    n = len(R)
    mu = pred_te_folds[:, fid_cal]                                   # (m, n)
    k_lo = max(int(np.floor(alpha * (n + 1))), 1)
    k_hi = min(int(np.ceil((1.0 - alpha) * (n + 1))), n)
    lo = np.partition(mu - R[None, :], k_lo - 1, axis=1)[:, k_lo - 1]
    hi = np.partition(mu + R[None, :], k_hi - 1, axis=1)[:, k_hi - 1]
    return lo, hi
