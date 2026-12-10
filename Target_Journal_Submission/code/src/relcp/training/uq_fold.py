"""One outer fold: fit the predictor and construct every prediction-interval procedure from shared residuals."""
from __future__ import annotations

import time

import numpy as np
from scipy.stats import norm

from relcp.models import conformal as cp
from relcp.models import weights as wt
from relcp.preprocessing.genotype import FoldContext, relatedness
from relcp.training.crossfit import crossfit, group_folds, random_folds
from relcp.utils.seed import rng_for


def run_fold(model, ctx: FoldContext, tr: np.ndarray, te: np.ndarray, y_all: np.ndarray, groups: np.ndarray,
             cfg: dict, seed: int, key: tuple, methods: list[str], alpha: float, reestimate: bool = False):
    """Return (dict of arrays aligned with ``te``, dict of timings)."""
    uq = cfg["uq"]
    K = ctx.K
    k_rel, J = uq["relatedness_k"], uq["inner_folds"]
    timing: dict[str, float] = {}

    t0 = time.perf_counter()
    fitted = model.fit(ctx, tr, y_all[tr], seed=seed)
    timing["fit_outer"] = time.perf_counter() - t0
    yhat = fitted.predict(te)
    rho_te = relatedness(K, te, tr, k_rel)
    state = getattr(fitted, "state", None)
    out = {"yhat": yhat, "rho": rho_te}

    need_rand = any(m in methods for m in ("gauss", "cv_rand", "rand_norm", "wcp_rand", "wcp_rho", "rand_cvp"))
    need_grp = any(m in methods for m in ("grp", "grp_norm", "grp_norm_naive", "grp_mond", "wcp_grp", "grp_cvp"))
    if need_rand:
        t0 = time.perf_counter()
        fr = random_folds(tr, J, rng_for(*key, "rand-inner"))
        res_r = crossfit(model, ctx, tr, y_all, fr, seed, state, K, k_rel, reestimate, te if "rand_cvp" in methods else None)
        idx_r, pred_r, rho_r, fid_r = res_r[:4]
        e_r = y_all[idx_r] - pred_r
        timing["crossfit_random"] = time.perf_counter() - t0
    if need_grp:
        t0 = time.perf_counter()
        fg = group_folds(tr, groups, J, rng_for(*key, "grp-inner"))
        res_g = crossfit(model, ctx, tr, y_all, fg, seed, state, K, k_rel, reestimate, te if "grp_cvp" in methods else None)
        idx_g, pred_g, rho_g, fid_g = res_g[:4]
        e_g = y_all[idx_g] - pred_g
        timing["crossfit_group"] = time.perf_counter() - t0

    # relatedness diagnostics (quantiles of rho in the calibration residual sets and in the test fold)
    q = [0.1, 0.5, 0.9]
    for name, arr in (("rho_test", rho_te), ("rho_cal_grp", rho_g if need_grp else None),
                      ("rho_cal_rand", rho_r if need_rand else None)):
        if arr is not None:
            for qq, v in zip(q, np.quantile(arr, q)):
                timing[f"{name}_q{int(qq * 100)}"] = float(v)
    # shift index (label-free of the candidates): ratio of the group-fold to the random-fold conformal quantile
    if need_rand and need_grp:
        q_r, q_g = cp.conformal_quantile(np.abs(e_r), alpha), cp.conformal_quantile(np.abs(e_g), alpha)
        timing["diag_q_rand"], timing["diag_q_group"] = q_r, q_g
    z = norm.ppf(1 - alpha / 2)
    iv = {}
    t0 = time.perf_counter()
    if "gauss" in methods:
        sd = float(np.std(e_r, ddof=1))
        iv["gauss"] = (yhat - z * sd, yhat + z * sd)
    if "pev" in methods and getattr(model, "kind", "") == "kernel":
        s = np.sqrt(fitted.pev_variance(te))
        iv["pev"] = (yhat - z * s, yhat + z * s)
    if "cv_rand" in methods:
        iv["cv_rand"] = cp.symmetric_interval(yhat, e_r, alpha)
    if "rand_norm" in methods:
        iv["rand_norm"] = cp.normalized_interval(yhat, rho_te, rho_r, e_r, alpha, uq["min_sigma_frac"], fid_r, uq["normalizer"])
    if "grp" in methods:
        iv["grp"] = cp.symmetric_interval(yhat, e_g, alpha)
    if "grp_cvp" in methods:
        iv["grp_cvp"] = cp.cv_plus_interval(res_g[4], fid_g, e_g, alpha)
    if "rand_cvp" in methods:
        iv["rand_cvp"] = cp.cv_plus_interval(res_r[4], fid_r, e_r, alpha)
    if "grp_norm" in methods:
        iv["grp_norm"] = cp.normalized_interval(yhat, rho_te, rho_g, e_g, alpha, uq["min_sigma_frac"], fid_g, uq["normalizer"])
    if "grp_norm_naive" in methods:
        iv["grp_norm_naive"] = cp.normalized_interval(yhat, rho_te, rho_g, e_g, alpha, uq["min_sigma_frac"], None, uq["normalizer"])
    if "grp_mond" in methods:
        iv["grp_mond"] = cp.mondrian_interval(yhat, rho_te, rho_g, e_g, alpha, uq["mondrian_bins"])
    if any(m in methods for m in ("wcp_rand", "wcp_grp", "wcp_rho")):
        wk = ("wcp", hash(tr.tobytes()), hash(te.tobytes()), uq.get("wcp_n_pc", 10), uq.get("wcp_C", 1.0))
        if wk not in ctx.cache:
            ctx.cache[wk] = wt.pc_weights(K, tr, te, uq.get("wcp_n_pc", 10), uq.get("wcp_C", 1.0), uq.get("wcp_clip", 0.01))
        w_full, ess = ctx.cache[wk]
        timing["diag_ess_pc"] = ess
        if "wcp_rand" in methods:
            h, cap = wt.weighted_halfwidth(np.abs(e_r), w_full[idx_r], w_full[te], alpha)
            iv["wcp_rand"] = (yhat - h, yhat + h)
            timing["diag_cap_wcp_rand"] = float(cap.mean())
        if "wcp_grp" in methods:
            h, cap = wt.weighted_halfwidth(np.abs(e_g), w_full[idx_g], w_full[te], alpha)
            iv["wcp_grp"] = (yhat - h, yhat + h)
            timing["diag_cap_wcp_grp"] = float(cap.mean())
        if "wcp_rho" in methods:
            wc, wte, ess_r = wt.rho_weights(rho_r, rho_te, uq.get("wcp_C", 1.0), uq.get("wcp_clip", 0.01))
            h, cap = wt.weighted_halfwidth(np.abs(e_r), wc, wte, alpha)
            iv["wcp_rho"] = (yhat - h, yhat + h)
            timing["diag_ess_rho"], timing["diag_cap_wcp_rho"] = ess_r, float(cap.mean())
    timing["intervals"] = time.perf_counter() - t0
    if "split" in methods:
        t0 = time.perf_counter()
        perm = rng_for(*key, "split").permutation(tr)
        ncal = int(round(uq["cal_frac"] * len(tr)))
        cal, prop = np.sort(perm[:ncal]), np.sort(perm[ncal:])
        f_prop = model.fit(ctx, prop, y_all[prop], seed=seed + 7, state=None if getattr(model, "kind", "") != "kernel"
                           else state)
        e_c = y_all[cal] - f_prop.predict(cal)
        yh2 = f_prop.predict(te)
        iv["split"] = cp.symmetric_interval(yh2, e_c, alpha)
        timing["split"] = time.perf_counter() - t0
    for m, (lo, hi) in iv.items():
        out[f"lo_{m}"], out[f"hi_{m}"] = lo, hi
    return out, timing
