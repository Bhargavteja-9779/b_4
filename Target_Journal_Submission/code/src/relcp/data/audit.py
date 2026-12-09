"""Data-leakage audit (run before any model is trained).

Checks: duplicate / near-duplicate genotypes (within and ACROSS validation groups), identifier overlap, group sizes,
per-trait sample sizes, phenotype missingness and outliers, and that the group-wise splits used by the protocol never
place one group on both sides.  Output is written to results/audit/leakage_audit.json.
"""
from __future__ import annotations

import numpy as np

from relcp.data.loaders import Dataset
from relcp.preprocessing.genotype import build_fold_context
from relcp.training.crossfit import group_folds
from relcp.utils.seed import rng_for


def audit_dataset(ds: Dataset, near_dup_r: float = 0.98) -> dict:
    n = ds.n
    X = np.where(np.isnan(ds.X), np.nanmean(ds.X, 0), ds.X)
    # exact duplicate genotype rows
    _, inv, cnt = np.unique(np.round(X, 4), axis=0, return_inverse=True, return_counts=True)
    inv = np.asarray(inv).ravel()
    dup_sets = [np.where(inv == k)[0] for k in np.where(cnt > 1)[0]]
    cross_group_exact = sum(len(set(ds.groups[s])) > 1 for s in dup_sets)
    # near duplicates via Pearson correlation of standardised genotypes (all lines; label-free)
    ctx = build_fold_context(ds.X, np.arange(n))
    K = ctx.K.astype(np.float64)
    dg = np.sqrt(np.diag(K))
    R = K / dg[:, None] / dg[None, :]
    np.fill_diagonal(R, -1)
    iu = np.triu_indices(n, 1)
    mask = R[iu] >= near_dup_r
    pairs = np.stack([iu[0][mask], iu[1][mask]], 1)
    cross_group_near = int(np.sum(ds.groups[pairs[:, 0]] != ds.groups[pairs[:, 1]])) if len(pairs) else 0
    gsz = {g: int(c) for g, c in zip(*np.unique(ds.groups, return_counts=True))}
    # group-wise split sanity (protocol, seed 0)
    fo = group_folds(np.arange(n), ds.groups, 5, rng_for(ds.name, "audit"))
    disjoint = all(set(ds.groups[fo[i]]).isdisjoint(set(ds.groups[fo[j]]))
                   for i in range(len(fo)) for j in range(i + 1, len(fo)))
    tr = {}
    for t in ds.traits.columns:
        v = ds.traits[t].dropna().values
        z = (v - v.mean()) / (v.std() + 1e-12)
        tr[t] = {"n": int(len(v)), "missing_frac": float(1 - len(v) / n), "n_abs_z_gt_4": int(np.sum(np.abs(z) > 4)),
                 "mean": float(v.mean()), "sd": float(v.std())}
    # relatedness between groups vs within groups (population-structure strength)
    same = ds.groups[:, None] == ds.groups[None, :]
    np.fill_diagonal(same, False)
    off = ~same
    np.fill_diagonal(off, False)
    return {
        "n_lines": int(n), "n_markers_after_qc": int(ds.X.shape[1]), "n_groups": int(len(gsz)), "group_kind": ds.group_kind,
        "group_sizes_min_median_max": [min(gsz.values()), float(np.median(list(gsz.values()))), max(gsz.values())],
        "duplicate_id_count": int(n - len(set(ds.ids))), "hygiene": ds.meta.get("hygiene"),
        "exact_duplicate_genotype_sets": len(dup_sets), "exact_duplicate_sets_spanning_groups": int(cross_group_exact),
        "near_duplicate_pairs_r_ge_%.2f" % near_dup_r: int(len(pairs)),
        "near_duplicate_pairs_spanning_groups": cross_group_near,
        "mean_relationship_within_groups": float(K[same].mean()), "mean_relationship_between_groups": float(K[off].mean()),
        "group_folds_disjoint_by_construction": bool(disjoint), "traits": tr, "meta": ds.meta,
    }
