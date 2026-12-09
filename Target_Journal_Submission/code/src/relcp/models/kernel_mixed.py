"""Kernel mixed model  y = 1*mu + g + e,  g ~ N(0, s2g K),  e ~ N(0, s2e I)   (GBLUP for a linear kernel, RKHS regression
for a Gaussian kernel).  The variance ratio delta = s2e / s2g is estimated by REML (with an unpenalised intercept) using
the eigen-decomposition of the training kernel (Kang et al., 2008, EMMA).

* ``fit_outer``  estimates delta / s2g from the full training set of an outer fold and returns the eigen-system;
* ``fit_fixed``  refits on a subset with delta held fixed (cross-fitting; documented, see manuscript) using Cholesky;
* ``pev_variance`` gives the classical model-based predictive variance (prediction-error variance + residual).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import scipy.linalg as sla
from scipy.optimize import minimize_scalar

from relcp.preprocessing.genotype import FoldContext


def _eig(Ktr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    d, U = sla.eigh(Ktr.astype(np.float32), driver="evd")
    return np.maximum(d.astype(np.float64), 0.0), U.astype(np.float64)


def reml_delta(d: np.ndarray, y_rot: np.ndarray, one_rot: np.ndarray) -> tuple[float, float]:
    """REML estimate of delta = s2e/s2g and the corresponding s2g (intercept profiled out)."""
    n = len(d)

    def parts(log_delta: float):
        delta = np.exp(log_delta)
        w = 1.0 / (d + delta)
        s11 = np.sum(one_rot**2 * w)
        beta = np.sum(one_rot * y_rot * w) / s11
        r = y_rot - one_rot * beta
        s2 = np.sum(r**2 * w) / (n - 1)
        return s2, w, s11

    def nll(log_delta: float) -> float:
        s2, w, s11 = parts(log_delta)
        return 0.5 * ((n - 1) * np.log(s2) - np.sum(np.log(w)) + np.log(s11))

    grid = np.linspace(-7.0, 7.0, 57)
    vals = [nll(g) for g in grid]
    i = int(np.argmin(vals))
    lo, hi = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
    res = minimize_scalar(nll, bounds=(lo, hi), method="bounded", options={"xatol": 1e-4})
    s2, _, _ = parts(res.x)
    return float(np.exp(res.x)), float(s2)


@dataclass
class KernelState:
    """Outer-fold quantities needed by cross-fits and by the analytic PEV interval."""
    delta: float
    sigma2_g: float
    U: np.ndarray | None = None
    d: np.ndarray | None = None


class KernelFitted:
    def __init__(self, K_te_tr_fn, mu: float, alpha: np.ndarray, state: KernelState, tr: np.ndarray, kernel: str,
                 ctx: FoldContext):
        self._fn, self.mu, self.alpha, self.state, self.tr, self.kernel, self.ctx = (K_te_tr_fn, mu, alpha, state, tr,
                                                                                    kernel, ctx)

    def predict(self, te: np.ndarray) -> np.ndarray:
        return self.mu + self._fn(te) @ self.alpha

    def pev_variance(self, te: np.ndarray) -> np.ndarray:
        """Model-based predictive variance of a *new phenotype* for lines ``te`` (genetic PEV + residual)."""
        st = self.state
        assert st.U is not None, "PEV requires the outer-fold eigen-system"
        K = self.ctx.kernel(self.kernel)
        A = K[np.ix_(te, self.tr)].astype(np.float64) @ st.U
        w = 1.0 / (st.d + st.delta)
        one_rot = st.U.T @ np.ones(len(self.tr))
        s11 = np.sum(one_rot**2 * w)
        t1 = np.sum(A**2 * w, axis=1)
        c = A @ (one_rot * w)
        kss = np.diag(K)[te].astype(np.float64)
        var_g = np.maximum(kss - t1 + (1.0 - c) ** 2 / s11, 0.0)
        return st.sigma2_g * (var_g + st.delta)


class KernelMixedModel:
    kind = "kernel"

    def __init__(self, kernel: str):
        self.kernel = kernel

    def _eig_for(self, ctx: FoldContext, tr: np.ndarray):
        key = ("eig", self.kernel, hash(tr.tobytes()))
        if key not in ctx.cache:
            ctx.cache[key] = _eig(ctx.kernel(self.kernel)[np.ix_(tr, tr)])
        return ctx.cache[key]

    def fit(self, ctx: FoldContext, tr: np.ndarray, y: np.ndarray, seed: int = 0,
            state: KernelState | None = None, reestimate: bool = False) -> KernelFitted:
        Kfull = ctx.kernel(self.kernel)
        y = np.asarray(y, dtype=np.float64)
        Ktr = Kfull[np.ix_(tr, tr)].astype(np.float64)
        n = len(tr)
        if state is None or reestimate:
            d, U = self._eig_for(ctx, tr) if state is None else _eig(Ktr)
            y_rot, one_rot = U.T @ y, U.T @ np.ones(n)
            delta, s2g = reml_delta(d, y_rot, one_rot)
            new_state = KernelState(delta, s2g, U, d)
        else:
            new_state = state
            delta = state.delta
        H = Ktr + delta * np.eye(n)
        cho = sla.cho_factor(H, lower=True, check_finite=False)
        h1 = sla.cho_solve(cho, np.ones(n), check_finite=False)
        hy = sla.cho_solve(cho, y, check_finite=False)
        mu = float(np.sum(hy) / np.sum(h1))
        alpha = hy - mu * h1
        fn = lambda te: Kfull[np.ix_(te, tr)].astype(np.float64)
        return KernelFitted(fn, mu, alpha, new_state, tr, self.kernel, ctx)
