"""Statistical procedures.  Unit of analysis everywhere: one (dataset, trait) cell per model with seeds averaged,
because seeds are repeated measurements of the same cell, not independent replicates.  Between-method comparisons
are paired by cell.  Within-cell uncertainty uses a bootstrap over held-out *groups* (the sampling unit of a
leave-group-out design), never over lines."""
from __future__ import annotations

import numpy as np
from scipy import stats


def bootstrap_ci(x, stat=np.mean, B: int = 10000, level: float = 0.95, seed: int = 0) -> tuple[float, float]:
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    if len(x) < 2:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), (B, len(x)))
    v = np.array([stat(x[i]) for i in idx]) if stat is not np.mean else x[idx].mean(1)
    a = (1 - level) / 2
    return float(np.quantile(v, a)), float(np.quantile(v, 1 - a))


def wilcoxon_paired(a, b, alternative: str = "two-sided", B: int = 10000, seed: int = 0) -> dict:
    """Paired Wilcoxon signed-rank test on a - b.  Reports the matched-pairs rank-biserial correlation
    r = (W+ - W-)/(W+ + W-) as effect size and a bootstrap CI of the median paired difference."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = ~(np.isnan(a) | np.isnan(b))
    d = a[m] - b[m]
    n = len(d)
    out = {"n_pairs": int(n), "median_diff": float(np.median(d)) if n else np.nan, "mean_diff": float(d.mean()) if n else np.nan}
    if n < 6 or np.all(d == 0):
        out.update(p=np.nan, rank_biserial=np.nan, ci=(np.nan, np.nan), note="too few non-tied pairs")
        return out
    res = stats.wilcoxon(d, alternative=alternative, zero_method="wilcox", method="auto")
    nz = d[d != 0]
    ranks = stats.rankdata(np.abs(nz))
    wp, wm = ranks[nz > 0].sum(), ranks[nz < 0].sum()
    out.update(p=float(res.pvalue), rank_biserial=float((wp - wm) / (wp + wm)),
               ci=bootstrap_ci(d, np.median, B=B, seed=seed))
    return out


def wilcoxon_one_sample(x, mu0: float = 0.0, alternative: str = "two-sided") -> dict:
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    d = x - mu0
    if len(d) < 6 or np.all(d == 0):
        return {"n": int(len(d)), "p": np.nan, "median": float(np.median(x)) if len(x) else np.nan}
    r = stats.wilcoxon(d, alternative=alternative)
    return {"n": int(len(d)), "p": float(r.pvalue), "median": float(np.median(x)), "mean": float(x.mean())}


def holm(pvals: list[float]) -> list[float]:
    """Holm-Bonferroni step-down adjusted p-values (NaN kept as NaN)."""
    p = np.array(pvals, dtype=float)
    ok = ~np.isnan(p)
    adj = np.full_like(p, np.nan)
    order = np.argsort(p[ok])
    m = ok.sum()
    run = 0.0
    idx = np.where(ok)[0][order]
    for rank, i in enumerate(idx):
        run = max(run, min(1.0, (m - rank) * p[i]))
        adj[i] = run
    return adj.tolist()


def cluster_bootstrap_coverage(covered: np.ndarray, groups: np.ndarray, B: int = 2000, level: float = 0.95,
                               seed: int = 0) -> tuple[float, float, float]:
    """Coverage with a percentile CI from resampling whole groups (the sampling unit under group shift)."""
    covered = np.asarray(covered, float)
    ug = np.unique(groups)
    sums = np.array([covered[groups == g].sum() for g in ug])
    cnts = np.array([(groups == g).sum() for g in ug])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(ug), (B, len(ug)))
    v = sums[idx].sum(1) / cnts[idx].sum(1)
    a = (1 - level) / 2
    return float(covered.mean()), float(np.quantile(v, a)), float(np.quantile(v, 1 - a))
