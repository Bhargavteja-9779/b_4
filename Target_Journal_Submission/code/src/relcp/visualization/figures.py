"""Publication figures, generated exclusively from the machine-readable result tables.

Design: one fixed colour per method (colour follows the entity, not its rank; palette = validated reference
categorical slots), markers as secondary encoding, thin marks, recessive grid, one y-axis per panel (no dual axes),
direct labels where space allows.  PNG (300 dpi) and PDF are written for every figure.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
COL = {"gauss": "#257de0", "pev": "#f47230", "split": "#00b894", "cv_rand": "#f2a600", "rand_norm": "#ee7fac",
       "grp": "#008a17", "grp_norm": "#6a4ce2", "grp_mond": "#ec4647", "grp_norm_naive": "#8c8c8c"}
MRK = {"gauss": "o", "pev": "s", "split": "^", "cv_rand": "D", "rand_norm": "v", "grp": "P", "grp_norm": "*", "grp_mond": "X",
       "grp_norm_naive": "h"}
DS_COL = {"wheat": "#257de0", "rice": "#f47230", "soynam": "#00b894"}
MODEL_MRK = {"gblup": "o", "rkhs": "s", "lgbm": "^", "mlp": "D"}
MODEL_LABEL = {"gblup": "GBLUP", "rkhs": "RKHS", "lgbm": "LightGBM", "mlp": "MLP"}
DS_LABEL = {"wheat": "Wheat", "rice": "Rice", "soynam": "SoyNAM"}


def _style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8, "axes.labelsize": 8, "axes.edgecolor": MUTED, "axes.linewidth": 0.6, "axes.labelcolor": INK,
        "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True, "legend.frameon": False,
        "figure.dpi": 120, "savefig.dpi": 300, "savefig.bbox": "tight", "axes.titlesize": 9, "axes.titleweight": "bold",
        "axes.titlelocation": "left",
    })


def _letters(fig):
    """Label multi-panel figures (A), (B), ... as required by the target journal (panel titles are left-aligned)."""
    ax = [a for a in fig.axes if a.get_title(loc="left").strip()]
    if len(ax) >= 2:
        for i, a in enumerate(ax):
            a.set_title(f"({chr(65 + i)}) " + a.get_title(loc="left"), loc="left")


def _save(fig, P, name):
    _letters(fig)
    for ext in ("png", "pdf"):
        fig.savefig(P["figures"] / f"{name}.{ext}")
    plt.close(fig)


def _ci(x, B=4000, seed=0):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 2:
        return np.nan, np.nan
    r = np.random.default_rng(seed)
    v = x[r.integers(0, len(x), (B, len(x)))].mean(1)
    return np.quantile(v, 0.025), np.quantile(v, 0.975)


# ---------------------------------------------------------------------------------------------------------------
def fig_workflow(P):
    fig, ax = plt.subplots(figsize=(7.0, 3.9))
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    def box(x, y, w, h, txt, fc="#f4f4f4", ec="#9c9c9c", bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=1.0))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=8, weight="bold" if bold else "normal",
                linespacing=1.25)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9, lw=1.2, color=MUTED))

    W, H, X, YT, YB = 2.7, 1.9, (0.05, 3.15, 6.25, 9.35), 3.9, 0.3
    box(X[0], YT, W, H, "Training lines:\ngenotypes,\nphenotypes,\ngroup labels")
    box(X[1], YT, W, H, "Group cross-fitting:\nleave whole groups\nout, predict the\nheld-out groups")
    box(X[2], YT, W, H, "Held-out residuals $e_i$\nand relatedness $\\rho_i$\nto the fitted lines")
    box(X[3], YT, W, H, "Quantile $\\hat q$ of $|e_i|$\n(group CC); RM-CP:\nof $|e_i|/\\hat\\sigma(\\rho_i)$")
    box(X[0], YB, W, H, "Unlabelled\ncandidates\n(genotypes only)")
    box(X[1], YB, W, H, "Final predictor\nfitted on all\ntraining lines:\n$\\hat y(x)$")
    box(X[2], YB, W, H, "Relatedness of each\ncandidate to the\ntraining set, $\\rho(x)$\n(RM-CP only)", fc="#ece8fb", ec="#6a4ce2")
    box(X[3], YB, W, H, "Interval\ngroup CC: $\\hat y\\pm\\hat q$\nRM-CP: $\\hat y\\pm\\hat q\\,\\hat\\sigma(\\rho(x))$",
        bold=True)
    for k in range(3):
        arrow(X[k] + W, YT + H / 2, X[k + 1], YT + H / 2)
        arrow(X[k] + W, YB + H / 2, X[k + 1], YB + H / 2)
    arrow(X[0] + W / 2, YT, X[1] + W / 2, YB + H)
    arrow(X[3] + W / 2, YT, X[3] + W / 2, YB + H)
    ax.set_title("Group cross-conformal calibration and its relatedness-scaled refinement (RM-CP)", loc="left", fontsize=9)
    _save(fig, P, "fig1_workflow")


def fig_structure(cfg, P):
    from relcp.data.loaders import load_dataset
    from relcp.preprocessing.genotype import build_fold_context
    from relcp.training.crossfit import group_folds
    from relcp.utils.seed import rng_for
    import hashlib

    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.5))
    for ax, name in zip(axes, cfg["run"]["datasets"]):
        ds = load_dataset(name, cfg)
        t0 = ds.traits.columns[0]
        idx = np.where(~ds.traits[t0].isna().values)[0]
        ctx = build_fold_context(ds.X, np.arange(ds.n))
        w, V = np.linalg.eigh(ctx.K.astype(np.float64))
        pcs = V[:, ::-1][:, :2] * np.sqrt(np.maximum(w[::-1][:2], 0))
        key = hashlib.sha1(np.ascontiguousarray(idx).tobytes()).hexdigest()[:10]
        n_outer = cfg["protocols"]["group"]["n_outer_folds"]
        te = group_folds(idx, ds.groups, n_outer, rng_for(ds.name, "outer", "group", 0, key, n_outer, 0))[0]
        m = np.zeros(ds.n, bool)
        m[te] = True
        ax.scatter(pcs[~m, 0], pcs[~m, 1], s=3, c="#b8b8b8", lw=0, label="training groups")
        ax.scatter(pcs[m, 0], pcs[m, 1], s=3, c="#6a4ce2", lw=0, label="held-out groups")
        ax.set_title(f"{DS_LABEL[name]} (n={ds.n}, {len(set(ds.groups))} groups)", fontsize=8)
        ax.set_xlabel("PC1")
        ax.set_ylabel("PC2" if name == cfg["run"]["datasets"][0] else "")
        ax.set_xticks([])
        ax.set_yticks([])
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, markerscale=3, bbox_to_anchor=(0.5, -0.06))
    _save(fig, P, "fig2_population_structure")


def fig_accuracy(PMc, P):
    pm = PMc[PMc.tag == "main"]
    a = pm[pm.protocol == "random"].set_index(["dataset", "trait", "model"])["pearson_r"]
    b = pm[pm.protocol == "group"].set_index(["dataset", "trait", "model"])["pearson_r"]
    j = a.index.intersection(b.index)
    fig, ax = plt.subplots(figsize=(3.2, 3.2))
    lim = [min(0, float(b.min()) - 0.05), float(a.max()) + 0.05]
    ax.plot(lim, lim, color=MUTED, lw=0.7, ls="--")
    for (ds, tr, mo) in j:
        ax.scatter(a[(ds, tr, mo)], b[(ds, tr, mo)], s=16, marker=MODEL_MRK[mo], c=DS_COL[ds], edgecolors="white", linewidths=0.4)
    ax.set_xlabel("Pearson r, random 5-fold CV")
    ax.set_ylabel("Pearson r, leave-groups-out")
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    for ds, c in DS_COL.items():
        ax.scatter([], [], c=c, s=16, label=DS_LABEL[ds])
    for mo, mk in MODEL_MRK.items():
        ax.scatter([], [], c="#9c9c9c", marker=mk, s=16, label=MODEL_LABEL[mo])
    ax.legend(fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.17), columnspacing=0.8, handletextpad=0.3)
    ax.set_title("Predictive ability falls under group shift")
    _save(fig, P, "fig3_accuracy_shift")


FAMILY = {"gauss": "random", "split": "random", "cv_rand": "random", "pev": "model", "rand_norm": "random",
          "grp": "group", "grp_norm": "group", "grp_mond": "group", "grp_norm_naive": "group"}


def fig_coverage(SC, proposed, P, LABEL):
    order = ["gauss", "pev", "split", "cv_rand", "rand_norm", "grp", "grp_norm_naive", "grp_mond", proposed]
    order = list(dict.fromkeys(order))
    fig, axes = plt.subplots(1, 2, figsize=(6.7, 3.2), sharey=True)
    for ax, proto, ttl in zip(axes, ("group", "random"), ("Leave-groups-out (shifted)", "Random CV (exchangeable control)")):
        d = SC[(SC.tag == "main") & (SC.protocol == proto)]
        for i, m in enumerate(order):
            s = d[d.method == m]
            if s.empty:
                continue
            pt = s.groupby(["dataset", "trait"]).coverage.mean()
            jit = (np.random.default_rng(i).random(len(pt)) - 0.5) * 0.5
            ax.scatter(pt.values, np.full(len(pt), i) + jit, s=7, c=COL[m], alpha=0.35, lw=0)
            lo, hi = _ci(pt.values)
            ax.plot([lo, hi], [i, i], c=COL[m], lw=2.0)
            ax.scatter([pt.mean()], [i], s=46 if m == proposed else 28, marker=MRK[m], c=COL[m], edgecolors=INK, linewidths=0.6, zorder=5)
        ax.axvline(0.90, color=INK, lw=0.8, ls="--")
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels([LABEL[m] for m in order], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlabel("Marginal coverage (nominal 0.90)")
        ax.set_title(ttl, fontsize=8)
        ax.grid(axis="y", visible=False)
    _save(fig, P, "fig4_marginal_coverage")


def fig_conditional(df, proposed, P, LABEL):
    from relcp.evaluation.metrics import summarize

    S = summarize(df[df.tag == "main"])
    meths = ["gauss", "split", "cv_rand", "pev", "grp", proposed, "grp_mond"]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.1), sharey=True)
    for ax, proto, ttl in zip(axes, ("group", "random"), ("Leave-groups-out (shifted)", "Random CV (control)")):
        d = S[S.protocol == proto]
        for m in meths:
            s = d[d.method == m]
            if s.empty:
                continue
            cols = [c for c in s.columns if c.startswith("cov_bin")]
            per_trait = s.groupby(["dataset", "trait"])[cols].mean()
            mu = per_trait.mean().values
            lo = np.array([_ci(per_trait[c].values)[0] for c in cols])
            hi = np.array([_ci(per_trait[c].values)[1] for c in cols])
            x = np.arange(1, len(cols) + 1) + (list(meths).index(m) - 3) * 0.05
            ax.plot(x, mu, c=COL[m], lw=2.2 if m == proposed else 2.0, marker=MRK[m], ms=7 if m == proposed else 5,
                    label=LABEL[m], zorder=5 if m == proposed else 3)
            if m in (proposed, "cv_rand"):  # bands only for the proposed method and the standard baseline (legibility)
                ax.fill_between(x, lo, hi, color=COL[m], alpha=0.14, lw=0)
        ax.axhline(0.9, color=INK, lw=0.8, ls="--")
        ax.set_xlabel("Relatedness quintile (1 = least related)")
        ax.set_title(ttl, fontsize=8)
        ax.set_xticks(range(1, 6))
    axes[0].set_ylabel("Coverage within quintile")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.24))
    _save(fig, P, "fig5_conditional_coverage")


def fig_ablation(SC, proposed, P, LABEL):
    keys = [proposed, "grp_norm_naive", "grp_mond", "grp", "rand_norm", "cv_rand"]
    d = SC[(SC.tag == "main") & (SC.protocol == "group") & SC.method.isin(keys)].copy()
    d["gap"] = (d.coverage - 0.9).abs()
    pt = d.groupby(["method", "dataset", "trait"], as_index=False).mean(numeric_only=True)
    fig, axes = plt.subplots(1, 3, figsize=(6.7, 2.6), sharey=True)
    for ax, (col, ttl) in zip(axes, (("gap", "|coverage - 0.90|"), ("bin_gap_mean", "Conditional gap (quintiles)"),
                                     ("width_rel", "Relative width"))):
        for i, m in enumerate(keys):
            s = pt[pt.method == m][col]
            mu, (lo, hi) = s.mean(), _ci(s.values)
            ax.barh(i, mu, color=COL[m], height=0.55)
            ax.plot([lo, hi], [i, i], c=INK, lw=2.0)
        ax.set_yticks(range(len(keys)))
        ax.set_yticklabels([LABEL[m] for m in keys], fontsize=8)
        ax.invert_yaxis()
        ax.set_title(ttl, fontsize=8)
        ax.grid(axis="y", visible=False)
    _save(fig, P, "fig6_ablation")


def _tag_label(t):
    import re
    if t == "gen_cluster":
        return "Shift: genotype-cluster split"
    if t == "gen_half":
        return "Shift: half-sample split"
    t = t.replace("rob_", "")
    m = re.match(r"([a-z]+)([\d.]+)$", t)
    if t == "reestimate":
        return "Variance ratio re-estimated"
    if not m:
        return t
    name, v = m.group(1), float(m.group(2))
    return {"train": f"Training set x {v:g}", "markers": f"Markers x {v:g}", "noise": f"Label noise SD {v:g}",
            "outer": f"{v:g} outer folds", "clusters": f"{v:g} genotype clusters", "k": f"Relatedness k = {v:g}",
            "inner": f"{v:g} inner folds", "alpha": f"Nominal level {100 * (1 - v):g}%"}.get(name, t)


def _tag_nominal(t):
    return 1 - float(t.replace("rob_alpha", "")) if t.startswith("rob_alpha") else 0.9


def fig_robustness(SC, proposed, P, LABEL):
    rob = SC[SC.tag.str.startswith(("rob_", "gen_"))]
    if rob.empty:
        return
    keys = ["cv_rand", "grp", proposed, "grp_mond"]
    r = rob[rob.method.isin(keys)].groupby(["tag", "method"], as_index=False).mean(numeric_only=True)
    r["cov_dev"] = r.coverage - r.tag.map(_tag_nominal)
    tags = sorted(r.tag.unique(), key=lambda t: (t.split("_")[0], t.replace("rob_", "").rstrip("0123456789."), t))
    fig, axes = plt.subplots(1, 3, figsize=(6.7, 0.24 * len(tags) + 1.6), sharey=True)
    for ax, (col, ttl) in zip(axes, (("cov_dev", "Coverage - nominal"), ("bin_gap_mean", "Conditional gap"), ("width_rel", "Relative width"))):
        for m in keys:
            s = r[r.method == m].set_index("tag").reindex(tags)
            ax.scatter(s[col].values, range(len(tags)), c=COL[m], marker=MRK[m], s=40 if m == "grp" else 26, label=LABEL[m],
                       edgecolors="white", linewidths=0.3, zorder=5 if m == "grp" else 3)
        if col == "cov_dev":
            ax.axvline(0.0, color=INK, lw=1.0, ls="--")
        ax.set_yticks(range(len(tags)))
        ax.set_yticklabels([_tag_label(t) for t in tags], fontsize=8)
        ax.invert_yaxis()
        ax.set_title(ttl, fontsize=8)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, fontsize=8, bbox_to_anchor=(0.5, -0.015), markerscale=1.2)
    _save(fig, P, "fig7_robustness")


def fig_efficiency(eff, P):
    e = eff[eff.protocol == "group"].copy()
    if e.empty:
        return
    e["label"] = e.dataset.map(DS_LABEL) + " / " + e.model.map(MODEL_LABEL)
    e = e.sort_values(["dataset", "model"])
    y = np.arange(len(e))
    fig, ax = plt.subplots(figsize=(7.0, 0.32 * len(e) + 1.2))
    ax.barh(y - 0.2, e.cost_cvrand, height=0.38, color=COL["cv_rand"], label="Cross-conformal (random folds)")
    ax.barh(y + 0.2, e.cost_rmcp, height=0.38, color=COL["grp_norm"], label="Group cross-conformal / RM-CP (one group cross-fit)")
    ax.set_yticks(y)
    ax.set_yticklabels(e.label, fontsize=8)
    ax.set_xscale("log")
    ax.invert_yaxis()
    ax.set_xlabel("Wall-clock seconds per outer fold and trait (log scale)")
    ax.grid(axis="y", visible=False)
    ax.legend(fontsize=8, loc="lower right")
    ax.set_title("Computational cost (CPU, 4 cores)")
    _save(fig, P, "fig8_efficiency")


def fig_error(pg, proposed, P, LABEL):
    meths = [m for m in ("cv_rand", "grp") if m in set(pg.method)]
    fig, axes = plt.subplots(1, len(meths), figsize=(7.0, 3.0), sharey=True, sharex=True)
    axes = np.atleast_1d(axes)
    for ax, m in zip(axes, meths):
        s = pg[pg.method == m]
        for ds, c in DS_COL.items():
            t = s[s.dataset == ds]
            ax.scatter(t.rho, t.coverage, s=6, c=c, alpha=0.5, lw=0, label=DS_LABEL[ds])
        ax.axhline(0.9, color=INK, lw=0.8, ls="--")
        ax.set_xlabel("Mean relatedness of held-out group to training set")
        ax.set_title(LABEL[m], fontsize=8)
    axes[0].set_ylabel("Coverage within held-out group")
    axes[0].legend(fontsize=8, markerscale=2)
    _save(fig, P, "fig9_error_analysis")


def fig_selection(sel, P):
    if sel is None or sel.empty:
        return
    c = sel.groupby(["dataset", "trait", "model", "scorer"], as_index=False)[["mean_z", "bad_rate"]].mean()
    t = c.groupby(["model", "scorer"], as_index=False)[["mean_z", "bad_rate"]].mean()
    names = {"point": "Point prediction", "rmcp_lower": "RM-CP lower bound", "mondrian_lower": "Mondrian lower bound",
             "pev_lower": "PEV lower bound"}
    col = {"point": "#8c8c8c", "rmcp_lower": COL["grp_norm"], "mondrian_lower": COL["grp_mond"], "pev_lower": COL["pev"]}
    models = [m for m in ("gblup", "rkhs", "lgbm", "mlp") if m in set(t.model)]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7))
    for ax, (v, ttl) in zip(axes, (("mean_z", "Mean standardised phenotype"), ("bad_rate", "Share below the trait median"))):
        for k, sc in enumerate([s for s in names if s in set(t.scorer)]):
            vals = [t[(t.model == m) & (t.scorer == sc)][v].mean() for m in models]
            ax.bar(np.arange(len(models)) + (k - 1.5) * 0.2, vals, width=0.18, color=col[sc], label=names[sc])
        ax.set_xticks(range(len(models)))
        ax.set_xticklabels([MODEL_LABEL[m] for m in models])
        ax.set_title(ttl, fontsize=8)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.06), columnspacing=1.0, handletextpad=0.4)
    _save(fig, P, "fig10_selection")


def fig_rho_matching(tm_like, P):
    """Calibration vs test relatedness quantiles: shows which cross-fitting scheme reproduces the deployment shift."""
    if tm_like is None:
        return
    d = tm_like
    need = {"rho_test_q50", "rho_cal_grp_q50", "rho_cal_rand_q50"}
    if not need <= set(d.columns):
        return
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.0), sharey=True)
    for ax, proto in zip(axes, ("group", "random")):
        t = d[(d.protocol == proto) & (d.tag == "main")].groupby(["dataset"], as_index=False).mean(numeric_only=True)
        y = np.arange(len(t))
        for off, (key, lab, c) in zip((-0.25, 0, 0.25), (("rho_test", "Test lines", "#191919"), ("rho_cal_rand", "Calibration: random folds", COL["cv_rand"]),
                                                          ("rho_cal_grp", "Calibration: group folds", COL["grp_norm"]))):
            ax.errorbar(t[f"{key}_q50"], y + off, xerr=[t[f"{key}_q50"] - t[f"{key}_q10"], t[f"{key}_q90"] - t[f"{key}_q50"]],
                        fmt="o", ms=5, c=c, lw=2.0, capsize=3, label=lab)
        ax.set_yticks(y)
        ax.set_yticklabels([DS_LABEL[x] for x in t.dataset])
        ax.invert_yaxis()
        ax.set_xlabel("Relatedness $\\rho$ (median, 10-90% range)")
        ax.set_title("Leave-groups-out" if proto == "group" else "Random CV", fontsize=8)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.17), columnspacing=1.0, handletextpad=0.4)
    _save(fig, P, "fig11_relatedness_matching")


def fig_distributions(df, P):
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.7))
    for ax, ds in zip(axes, ("wheat", "rice", "soynam")):
        d = df[(df.dataset == ds) & (df.tag == "main") & (df.protocol == "group") & (df.model == df.model.iloc[0]) & (df.seed == df.seed.iloc[0])]
        for tr, g in d.groupby("trait"):
            z = (g.y - g.y.mean()) / g.sd_y
            ax.hist(z, bins=30, histtype="step", lw=1.1, alpha=0.9, label=tr)
        ax.set_title(DS_LABEL[ds], fontsize=8)
        ax.set_xlabel("standardised phenotype")
        ax.legend(fontsize=6.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.36), frameon=False, columnspacing=0.8, handlelength=1.2)
    _save(fig, P, "figS1_trait_distributions")


def fig_relatedness_error(cells, P):
    """Exploratory: absolute prediction error by relatedness quintile and per-cell rank correlation (group protocol)."""
    pt = cells.groupby(["dataset", "trait"], as_index=False).mean(numeric_only=True)
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.9, 2.9), gridspec_kw={"width_ratios": [1.15, 1]})
    qcols = [f"abs_err_q{j}" for j in range(1, 6)]
    x = np.arange(1, 6)
    for k, ds in enumerate(("wheat", "rice", "soynam")):
        g = pt[pt.dataset == ds]
        rel = g[qcols].div(g[qcols].mean(axis=1), axis=0).values
        mu = rel.mean(0)
        lo, hi = zip(*[_ci(rel[:, j], seed=j) for j in range(5)])
        off = (k - 1) * 0.12
        a.errorbar(x + off, mu, yerr=[mu - np.array(lo), np.array(hi) - mu], color=DS_COL[ds], marker="o", ms=4, lw=2, capsize=2,
                   label=f"{DS_LABEL[ds]} (n={len(g)})")
    a.axhline(1.0, color=MUTED, lw=0.8, ls="--")
    a.set_xticks(x)
    a.set_xticklabels(["1\nleast", "2", "3", "4", "5\nmost"])
    a.set_xlabel("Relatedness quintile of the candidate")
    a.set_ylabel("Mean absolute error / cell mean")
    a.set_title("Error size is flat in relatedness")
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.30), ncol=3, columnspacing=1.0, handletextpad=0.4)
    rng = np.random.default_rng(0)
    for k, ds in enumerate(("wheat", "rice", "soynam")):
        v = pt[pt.dataset == ds]["spearman_rho_abs_err"].values
        b.scatter(k + rng.uniform(-0.12, 0.12, len(v)), v, s=18, color=DS_COL[ds], edgecolors="white", linewidths=0.4, zorder=3)
        b.hlines(np.median(v), k - 0.25, k + 0.25, color=INK, lw=2, zorder=4)
    b.axhline(0, color=MUTED, lw=0.8, ls="--")
    b.set_xticks(range(3))
    b.set_xticklabels([DS_LABEL[d] for d in ("wheat", "rice", "soynam")])
    b.set_ylabel("Spearman r (relatedness, |error|)")
    b.set_ylim(-0.3, 0.3)
    b.set_title("Rank correlation per trait cell")
    fig.tight_layout()
    _save(fig, P, "fig12_error_vs_relatedness")


def fig_severity(sev, P):
    """Exploratory: coverage deficit of random-fold vs group-fold cross-conformal against the accuracy lost under shift."""
    fig, ax = plt.subplots(figsize=(3.4, 3.2))
    for m, lab in (("cv_rand", "Cross-conformal (random)"), ("grp", "Group cross-conformal")):
        if m not in sev:
            continue
        for ds in ("wheat", "rice", "soynam"):
            s = sev[sev.dataset == ds]
            ax.scatter(s.delta_r, s[m], s=26, marker=MRK[m], color=COL[m], edgecolors=DS_COL[ds], linewidths=1.0, zorder=3)
    ax.axhline(0.0, color=INK, lw=0.8, ls="--")
    ax.set_xlabel("Accuracy lost under shift (Pearson r, random - group)")
    ax.set_ylabel("Coverage - 0.90")
    for m, lab in (("cv_rand", "Cross-conformal (random)"), ("grp", "Group cross-conformal")):
        ax.scatter([], [], s=26, marker=MRK[m], color=COL[m], label=lab)
    for ds in ("wheat", "rice", "soynam"):
        ax.scatter([], [], s=26, marker="o", facecolor="white", edgecolors=DS_COL[ds], linewidths=1.2, label=DS_LABEL[ds] + " (outline)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, columnspacing=0.8, handletextpad=0.3)
    ax.set_title("Under-coverage tracks the accuracy loss")
    _save(fig, P, "fig13_severity_vs_undercoverage")


def make_all(df, SC, PMc, sel, eff, pg, cfg, P, LABEL, expl=None, sev=None):
    _style()
    proposed = cfg["uq"]["proposed"]
    fig_workflow(P)
    try:
        fig_structure(cfg, P)
    except Exception as e:
        print("structure figure skipped:", e)
    fig_accuracy(PMc, P)
    fig_coverage(SC, proposed, P, LABEL)
    fig_conditional(df, proposed, P, LABEL)
    fig_ablation(SC, proposed, P, LABEL)
    fig_robustness(SC, proposed, P, LABEL)
    fig_efficiency(eff, P)
    fig_error(pg, proposed, P, LABEL)
    fig_selection(sel, P)
    fig_distributions(df, P)
    if expl is not None:
        fig_relatedness_error(expl, P)
    if sev is not None:
        fig_severity(sev, P)
    from relcp.utils.paths import get_paths  # noqa: F401
    import glob
    tfiles = sorted(glob.glob(str(P["raw"] / "*__timing.parquet")))
    if tfiles:
        fig_rho_matching(pd.concat([pd.read_parquet(f) for f in tfiles], ignore_index=True), P)
