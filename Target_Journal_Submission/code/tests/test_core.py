"""Unit tests: correctness of the statistical building blocks and absence of leakage."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.models import conformal as cp  # noqa: E402
from relcp.models.kernel_mixed import KernelMixedModel, reml_delta  # noqa: E402
from relcp.preprocessing.genotype import build_fold_context, relatedness, standardise_fold  # noqa: E402
from relcp.training.crossfit import group_folds, random_folds  # noqa: E402
from relcp.utils.config import load_config  # noqa: E402
from relcp.utils.seed import rng_for  # noqa: E402


def simulate(n=200, p=400, h2=0.5, seed=0):
    r = np.random.default_rng(seed)
    X = r.integers(0, 3, (n, p)).astype(np.float32)
    b = r.normal(0, 1, p)
    g = (X - X.mean(0)) @ b
    g = g / g.std() * np.sqrt(h2)
    y = g + r.normal(0, np.sqrt(1 - h2), n)
    return X, y


def test_conformal_quantile_is_order_statistic():
    s = np.arange(1, 101, dtype=float)
    assert cp.conformal_quantile(s, 0.1) == 91.0  # ceil(101*0.9)=91


def test_split_conformal_marginal_coverage_exchangeable():
    r = np.random.default_rng(1)
    covs = []
    for _ in range(200):
        e_cal = r.normal(size=99)
        e_te = r.normal(size=400)
        lo, hi = cp.symmetric_interval(np.zeros(400), e_cal, 0.1)
        covs.append(np.mean((e_te >= lo) & (e_te <= hi)))
    assert 0.89 <= np.mean(covs) <= 0.93  # >= 1-alpha with slight conservatism


@pytest.mark.parametrize("kind", ["isotonic", "linear", "binned"])
def test_relatedness_scale_positive_finite(kind):
    r = np.random.default_rng(2)
    rho = r.uniform(0, 1, 300)
    e = np.abs(r.normal(size=300)) * (2 - rho)
    s = cp.RelatednessScale(rho, e, 0.05, kind)
    v = s(np.array([-5.0, 0.2, 0.9, 7.0]))
    assert np.all(np.isfinite(v)) and np.all(v > 0)


def test_normalized_interval_restores_conditional_coverage_when_noise_depends_on_rho():
    r = np.random.default_rng(3)
    n, m = 4000, 4000
    rho_c, rho_t = r.uniform(0, 1, n), r.uniform(0, 1, m)
    sc = lambda rho: 3.0 - 2.5 * rho  # noise scale depends on relatedness
    e_c, e_t = r.normal(size=n) * sc(rho_c), r.normal(size=m) * sc(rho_t)
    fold = r.integers(0, 5, n)
    lo, hi = cp.normalized_interval(np.zeros(m), rho_t, rho_c, e_c, 0.1, 0.05, fold, "binned")
    cov = (e_t >= lo) & (e_t <= hi)
    low, high = cov[rho_t < 0.25].mean(), cov[rho_t > 0.75].mean()
    lo2, hi2 = cp.symmetric_interval(np.zeros(m), e_c, 0.1)
    cov2 = (e_t >= lo2) & (e_t <= hi2)
    assert abs(low - 0.9) < 0.04 and abs(high - 0.9) < 0.04
    assert abs(cov2[rho_t < 0.25].mean() - 0.9) > 0.05  # the unnormalised interval is conditionally invalid


def test_mondrian_small_bin_fallback():
    rho_c = np.r_[np.zeros(5), np.ones(500)]
    e_c = np.r_[np.full(5, 100.0), np.random.default_rng(0).normal(size=500)]
    lo, hi = cp.mondrian_interval(np.zeros(2), np.array([0.0, 1.0]), rho_c, e_c, 0.1, n_bins=5, min_bin=20)
    assert np.all(np.isfinite(hi))


def test_reml_recovers_variance_ratio():
    X, y = simulate(n=500, p=800, h2=0.6, seed=4)
    ctx = build_fold_context(X, np.arange(500))
    d, U = np.linalg.eigh(ctx.K.astype(np.float64))
    d = np.maximum(d, 0)
    delta, s2g = reml_delta(d, U.T @ y, U.T @ np.ones(500))
    h2_hat = 1 / (1 + delta)
    assert 0.3 < h2_hat < 0.9


def test_kernel_ridge_matches_closed_form_and_pev_grows_with_distance():
    X, y = simulate(n=150, p=300, h2=0.5, seed=5)
    tr, te = np.arange(100), np.arange(100, 150)
    ctx = build_fold_context(X, tr)
    m = KernelMixedModel("linear")
    f = m.fit(ctx, tr, y[tr])
    H = ctx.K[np.ix_(tr, tr)].astype(np.float64) + f.state.delta * np.eye(100)
    one = np.ones(100)
    mu = (one @ np.linalg.solve(H, y[tr])) / (one @ np.linalg.solve(H, one))
    pred = mu + ctx.K[np.ix_(te, tr)].astype(np.float64) @ np.linalg.solve(H, y[tr] - mu)
    assert np.allclose(pred, f.predict(te), atol=1e-4)
    var = f.pev_variance(te)
    rho = relatedness(ctx.K, te, tr, 10)
    assert np.all(var > 0) and np.corrcoef(var, rho)[0, 1] < 0  # less related -> larger predictive variance


def test_group_folds_partition_and_never_split_groups():
    groups = np.array(list("AAAABBBCCDDDDEEF") * 5)
    idx = np.arange(len(groups))
    folds = group_folds(idx, groups, 3, rng_for("t"))
    allv = np.concatenate(folds)
    assert sorted(allv) == list(idx)
    sets = [set(groups[f]) for f in folds]
    for i in range(3):
        for j in range(i + 1, 3):
            assert sets[i].isdisjoint(sets[j])


def test_random_folds_partition():
    folds = random_folds(np.arange(103), 5, rng_for("x"))
    assert sorted(np.concatenate(folds)) == list(range(103))


def test_standardisation_uses_only_training_statistics():
    X, _ = simulate(n=120, p=200, seed=6)
    tr = np.arange(80)
    Z1 = standardise_fold(X, tr)
    X2 = X.copy()
    X2[100:] = 0  # alter the held-out lines
    Z2 = standardise_fold(X2, tr)
    assert np.allclose(Z1[tr], Z2[tr])


def test_relatedness_excludes_self():
    X, _ = simulate(n=60, p=100, seed=7)
    ctx = build_fold_context(X, np.arange(60))
    r = relatedness(ctx.K, np.arange(60), np.arange(60), 5)
    assert np.all(r < np.diag(ctx.K).min() + 1e-6) or np.all(np.isfinite(r))
    off = ctx.K.copy()
    np.fill_diagonal(off, -np.inf)
    assert np.allclose(r, np.sort(off, axis=1)[:, -5:].mean(1), atol=1e-5)


def test_run_fold_is_deterministic_and_leak_free():
    from relcp.training.uq_fold import run_fold

    cfg = load_config("quick")
    X, y = simulate(n=160, p=300, seed=8)
    groups = np.array([f"G{i % 8}" for i in range(160)])
    tr = np.where(~np.isin(groups, ["G0", "G1"]))[0]
    te = np.where(np.isin(groups, ["G0", "G1"]))[0]
    assert set(groups[tr]).isdisjoint(groups[te])
    ctx = build_fold_context(X, tr)
    m = KernelMixedModel("linear")
    meths = ["gauss", "pev", "split", "cv_rand", "grp", "grp_norm", "grp_mond", "rand_norm"]
    a, _ = run_fold(m, ctx, tr, te, y, groups, cfg, 0, ("t",), meths, 0.1)
    b, _ = run_fold(m, ctx, tr, te, y, groups, cfg, 0, ("t",), meths, 0.1)
    for k in a:
        assert np.array_equal(a[k], b[k]), k
    assert all(f"lo_{k}" in a for k in meths)
    assert np.all(a["hi_grp"] >= a["lo_grp"])


def test_test_phenotypes_cannot_influence_intervals():
    """Changing the held-out phenotypes must not change any interval (only the scoring may use them)."""
    from relcp.training.uq_fold import run_fold

    cfg = load_config("quick")
    X, y = simulate(n=160, p=300, seed=9)
    groups = np.array([f"G{i % 8}" for i in range(160)])
    tr = np.where(~np.isin(groups, ["G0", "G1"]))[0]
    te = np.where(np.isin(groups, ["G0", "G1"]))[0]
    ctx = build_fold_context(X, tr)
    m = KernelMixedModel("rbf")
    meths = ["gauss", "pev", "split", "cv_rand", "grp", "grp_norm", "grp_mond", "rand_norm"]
    y2 = y.copy()
    y2[te] = np.random.default_rng(1).normal(size=len(te)) * 50
    a, _ = run_fold(m, ctx, tr, te, y, groups, cfg, 0, ("t",), meths, 0.1)
    b, _ = run_fold(m, ctx, tr, te, y2, groups, cfg, 0, ("t",), meths, 0.1)
    for k in a:
        assert np.array_equal(a[k], b[k]), k


def test_group_crossfit_calibration_models_never_saw_the_calibration_group():
    from relcp.training.crossfit import crossfit

    X, y = simulate(n=120, p=200, seed=10)
    groups = np.array([f"G{i % 6}" for i in range(120)])
    tr = np.arange(120)
    ctx = build_fold_context(X, tr)
    folds = group_folds(tr, groups, 3, rng_for("t", 1))
    seen = []

    class Spy:
        kind = "kernel"

        def __init__(self):
            self.inner = KernelMixedModel("linear")

        def fit(self, ctx_, sub, yy, **kw):
            seen.append(set(groups[sub]))
            return self.inner.fit(ctx_, sub, yy, **kw)

    idx, pred, rho, fid = crossfit(Spy(), ctx, tr, y, folds, 0, None, ctx.K, 5)
    assert len(seen) == 3
    for j, hold in enumerate(folds):
        assert set(groups[hold]).isdisjoint(seen[j])         # model j never saw the groups it predicted
    assert sorted(idx.tolist()) == tr.tolist() and np.all(np.isfinite(pred)) and np.all(np.isfinite(rho))


def test_near_duplicate_hygiene_flags_only_cross_group_twins():
    from relcp.preprocessing.genotype import cross_group_near_duplicates

    r = np.random.default_rng(3)
    X = r.integers(0, 3, (60, 500)).astype(np.float32)
    groups = np.array([f"G{i % 3}" for i in range(60)])
    X[1] = X[0]            # twin in a different group (G1 vs G0) -> flagged
    X[6] = X[3]            # twin inside the same group (G0 vs G0) -> NOT flagged
    flag = cross_group_near_duplicates(X, groups, 0.98)
    assert flag[0] and flag[1]
    assert not flag[3] and not flag[6]


def test_quick_and_full_outputs_are_separated():
    from relcp.utils.paths import get_paths

    q, f = get_paths("quick"), get_paths("full")
    assert "quick" in str(q["results"]) and "quick" not in str(f["results"])
    assert q["raw"] != f["raw"] and q["figures"] != f["figures"]


def test_weighted_quantile_reduces_to_conformal_quantile_with_equal_weights():
    from relcp.models.weights import weighted_halfwidth

    s = np.random.default_rng(3).exponential(size=99)
    h, cap = weighted_halfwidth(s, np.ones(99), np.ones(4), 0.1)
    assert np.allclose(h, cp.conformal_quantile(s, 0.1)) and not cap.any()
    h2, cap2 = weighted_halfwidth(np.arange(5.0), np.ones(5), np.ones(2), 0.1)  # too few scores -> capped at the max
    assert cap2.all() and np.allclose(h2, 4.0)
    h3, cap3 = weighted_halfwidth(s, np.ones(99), np.array([1.0, 80.0]), 0.1)  # huge test weight -> mass at +inf
    assert (not cap3[0]) and cap3[1]


def test_weights_are_label_free_and_near_one_without_shift():
    from relcp.models.weights import pc_weights

    X, _ = simulate(n=240, p=300, seed=12)
    ctx = build_fold_context(X, np.arange(240))
    idx = np.random.default_rng(0).permutation(240)
    tr, te = np.sort(idx[:180]), np.sort(idx[180:])
    w, ess = pc_weights(ctx.K, tr, te)
    assert np.all(np.isfinite(w[tr])) and np.all(np.isfinite(w[te])) and np.isnan(w).sum() == 0
    assert 0.5 < np.mean(w[tr]) < 2.0 and ess > 0.5 * len(tr)  # exchangeable split: weights close to one


def test_weighted_procedures_are_deterministic_and_do_not_see_test_phenotypes():
    from relcp.training.uq_fold import run_fold

    cfg = load_config("quick")
    X, y = simulate(n=160, p=300, seed=10)
    groups = np.array([f"G{i % 8}" for i in range(160)])
    tr = np.where(~np.isin(groups, ["G0", "G1"]))[0]
    te = np.where(np.isin(groups, ["G0", "G1"]))[0]
    ctx = build_fold_context(X, tr)
    m = KernelMixedModel("linear")
    meths = ["cv_rand", "grp", "wcp_rand", "wcp_grp", "wcp_rho"]
    y2 = y.copy()
    y2[te] = np.random.default_rng(2).normal(size=len(te)) * 40
    a, ta = run_fold(m, ctx, tr, te, y, groups, cfg, 0, ("t",), meths, 0.1)
    b, _ = run_fold(m, ctx, tr, te, y2, groups, cfg, 0, ("t",), meths, 0.1)
    for k in a:
        assert np.array_equal(a[k], b[k]), k
    for k in ("wcp_rand", "wcp_grp", "wcp_rho"):
        assert np.all(a[f"hi_{k}"] >= a[f"lo_{k}"])
    assert "diag_q_rand" in ta and ta["diag_ess_pc"] > 1


def test_cv_plus_interval_matches_definition_and_group_folds_are_used():
    from relcp.training.uq_fold import run_fold

    rng = np.random.default_rng(5)
    m, n, J = 6, 50, 5
    pred = rng.normal(size=(m, J))
    fid = rng.integers(0, J, n)
    e = rng.normal(size=n)
    lo, hi = cp.cv_plus_interval(pred, fid, e, 0.1)
    for j in range(m):
        v_lo = np.sort(pred[j, fid] - np.abs(e))
        v_hi = np.sort(pred[j, fid] + np.abs(e))
        assert lo[j] == v_lo[int(np.floor(0.1 * (n + 1))) - 1] and hi[j] == v_hi[int(np.ceil(0.9 * (n + 1))) - 1]
    cfg = load_config("quick")
    X, y = simulate(n=160, p=300, seed=11)
    groups = np.array([f"G{i % 8}" for i in range(160)])
    tr = np.where(~np.isin(groups, ["G0", "G1"]))[0]
    te = np.where(np.isin(groups, ["G0", "G1"]))[0]
    ctx = build_fold_context(X, tr)
    a, _ = run_fold(KernelMixedModel("linear"), ctx, tr, te, y, groups, cfg, 0, ("t",), ["grp", "grp_cvp", "rand_cvp"], 0.1)
    assert np.all(a["hi_grp_cvp"] >= a["lo_grp_cvp"]) and np.all(np.isfinite(a["lo_rand_cvp"]))


def test_known_truth_simulation_is_deterministic_and_holds_out_whole_groups():
    from relcp.data.simulate import SCENARIOS, simulate as sim_struct

    scfg = {"n_snp": 400, "n_qtl": 20, "n_groups": 10, "group_size": 12, "n_test_groups": 3, "h2": 0.5}
    for sc in SCENARIOS:
        X1, y1, g1, te1 = sim_struct(sc, scfg, np.random.default_rng(3))
        X2, y2, g2, te2 = sim_struct(sc, scfg, np.random.default_rng(3))
        assert np.array_equal(X1, X2) and np.array_equal(y1, y2) and np.array_equal(te1, te2), sc.name
        assert X1.shape[0] == len(y1) == len(g1) and np.isfinite(y1).all()
        if sc.name == "control_random":
            continue        # random lines are held out, not whole groups
        held = set(g1[te1])
        assert held and all(set(np.where(g1 == k)[0]) <= set(te1) for k in held), sc.name   # every held-out group is held out completely
