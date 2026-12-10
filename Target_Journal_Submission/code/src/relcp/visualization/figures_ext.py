"""Figures of the extension study (same style and palette logic as figures.py; generated only from result tables)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from relcp.visualization import figures as F

plt = F.plt
COL = {**F.COL, "wcp_rand": "#8c564b", "wcp_grp": "#17a2b8", "wcp_rho": "#9a9a1f"}
MRK = {**F.MRK, "wcp_rand": "p", "wcp_grp": "H", "wcp_rho": "<"}
LAB = {"cv_rand": "Cross-conformal (random)", "grp": "Group cross-conformal", "grp_norm": "RM-CP (relatedness-scaled)",
       "wcp_rand": "Weighted CP (random scores)", "wcp_grp": "Weighted CP (group scores)", "wcp_rho": "Weighted CP (relatedness)",
       "gauss": "Gaussian plug-in"}
NEW = ["apple", "pine", "rdp1", "maize"]
DS_C = {**F.DS_COL, "apple": "#6a4ce2", "pine": "#ec4647", "rdp1": "#8c8c8c", "maize": "#f2a600"}
DS_M = {"wheat": "o", "rice": "s", "soynam": "^", "apple": "D", "pine": "v", "rdp1": "P", "maize": "X"}
DS_L = {"wheat": "Wheat", "rice": "Rice", "soynam": "SoyNAM", "apple": "Apple", "pine": "Pine", "rdp1": "Rice diversity panel",
        "maize": "Maize"}
ORDER = ["cv_rand", "wcp_rand", "wcp_rho", "grp", "wcp_grp", "grp_norm"]
SCEN = [("pop_F002", "Subpopulations, F=0.02"), ("pop_F010", "Subpopulations, F=0.10"), ("pop_F025", "Subpopulations, F=0.25"),
        ("fam_F010", "F2 families"), ("het_corr07", "Effects correlated 0.7"), ("het_corr04", "Effects correlated 0.4"),
        ("few_groups", "Only 8 groups"), ("novel_F025", "Test groups more diverged"), ("control_random", "Random lines (control)")]


def fig_cells(CELL, P):
    g = CELL[CELL.protocol == "group"]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.2), sharey=True)
    rng = np.random.default_rng(0)
    for ax, (col, ttl, off) in zip(axes, (("coverage", "Coverage minus nominal", 0.9), ("width_rel", "Relative width", 0.0))):
        for i, m in enumerate(ORDER):
            x = g[g.method == m]
            for ds, d in x.groupby("dataset"):
                yy = i + rng.uniform(-0.22, 0.22, len(d))
                filled = ds in NEW
                ax.scatter(d[col] - off, yy, s=16, marker=DS_M[ds], facecolor=COL[m] if filled else "white",
                           edgecolor=COL[m], lw=0.9, zorder=3)
            ax.plot([x[col].mean() - off] * 2, [i - 0.38, i + 0.38], color=F.INK, lw=1.6, zorder=4)
        ax.set_yticks(range(len(ORDER)))
        ax.set_yticklabels([LAB[m] for m in ORDER], fontsize=7.5)
        ax.invert_yaxis()
        ax.set_title(ttl, fontsize=8)
        ax.grid(axis="y", visible=False)
        if col == "coverage":
            ax.axvline(0, color=F.INK, lw=0.8, ls="--")
    h = [plt.Line2D([], [], marker=DS_M[d], ls="", mfc="white", mec=F.MUTED, ms=5, label=DS_L[d]) for d in DS_M]
    h += [plt.Line2D([], [], color=F.INK, lw=1.6, label="mean")]
    fig.legend(handles=h, loc="lower center", ncol=4, fontsize=7, bbox_to_anchor=(0.5, -0.17), columnspacing=1.0, handletextpad=0.3)
    F._save(fig, P, "figE1_cells_weighted")


def fig_shift(SI, P):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9), sharex=True)
    old = SI[SI.panel_set == "original"]
    b1, b0 = np.polyfit(old["log_R"], old["deficit_cv_rand"], 1)
    xs = np.linspace(SI["log_R"].min(), SI["log_R"].max(), 50)
    for ax, (col, ttl, col_m) in zip(axes, (("deficit_cv_rand", "Cross-conformal (random)", "cv_rand"),
                                            ("gap_grp", "Group cross-conformal", "grp"))):
        for ds, d in SI.groupby("dataset"):
            ax.scatter(d["log_R"], d[col], s=22, marker=DS_M[ds], facecolor=DS_C[ds] if ds in NEW else "white",
                       edgecolor=DS_C[ds], lw=1.0, zorder=3, label=DS_L[ds])
        ax.axhline(0, color=F.INK, lw=0.8, ls="--")
        ax.set_xlabel("log shift index, ln(q group-fold / q random-fold)")
        ax.set_title(ttl, fontsize=8)
    axes[0].plot(xs, b0 + b1 * xs, color=F.MUTED, lw=1.0)
    axes[0].set_ylabel("Coverage minus nominal (group shift)")
    axes[0].legend(fontsize=6.5, ncol=1, loc="lower left", handletextpad=0.3, borderaxespad=0.2)
    F._save(fig, P, "figE2_shift_index")


def fig_sim(sim, P):
    d = sim.copy()
    ms = ["cv_rand", "grp", "grp_norm", "wcp_rand", "wcp_grp"]
    fig, ax = plt.subplots(figsize=(7.0, 3.3))
    for j, m in enumerate(ms):
        for i, (s, _) in enumerate(SCEN):
            x = d[(d.scenario == s) & (d.method == m)]
            if x.empty:
                continue
            xx = i + (j - 2) * 0.13
            c = x.coverage.iloc[0]
            ax.errorbar(xx, c, yerr=1.96 * x.se.iloc[0], fmt=MRK[m], color=COL[m], ms=4.5, lw=0.9, capsize=0, zorder=3,
                        label=LAB[m] if i == 0 else None)
    ax.axhline(0.9, color=F.INK, lw=0.8, ls="--")
    ax.set_xticks(range(len(SCEN)))
    ax.set_xticklabels([t for _, t in SCEN], rotation=28, ha="right", fontsize=7)
    ax.set_ylabel("Coverage of held-out lines")
    ax.legend(ncol=3, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.46), columnspacing=1.0, handletextpad=0.3)
    ax.set_title("Simulation with known truth (40 replicates per scenario; bars: 95% Monte-Carlo interval)", fontsize=8)
    F._save(fig, P, "figE3_simulation")


def make_all(CELL, SI, sim, DG):
    F._style()
    P = {"figures": F.Path(__file__).resolve().parents[4] / "figures"} if hasattr(F, "Path") else None
    from relcp.utils.config import SUBMISSION_ROOT
    P = {"figures": SUBMISSION_ROOT / "figures"}
    fig_cells(CELL, P)
    fig_shift(SI, P)
    if sim is not None:
        from relcp.statistics import tests  # noqa: F401  (keeps import order explicit)
        s = sim.groupby(["scenario", "method"]).agg(coverage=("coverage", "mean"),
                                                    se=("coverage", lambda v: v.std(ddof=1) / np.sqrt(len(v)))).reset_index()
        fig_sim(s, P)
