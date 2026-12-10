"""Experiment runner: (dataset, protocol, seed, model) units with per-unit checkpoints (resumable)."""
from __future__ import annotations

import hashlib
import json
import logging
import time
from pathlib import Path

import numpy as np
import pandas as pd

from relcp.data.loaders import Dataset, cluster_groups
from relcp.models.registry import build_model
from relcp.preprocessing.genotype import build_fold_context
from relcp.training.crossfit import group_folds, random_folds
from relcp.training.uq_fold import run_fold
from relcp.utils.seed import rng_for, set_all_seeds
from relcp.utils.timing import peak_rss_mb

log = logging.getLogger("relcp")


def _hash(a: np.ndarray) -> str:
    return hashlib.sha1(np.ascontiguousarray(a).tobytes()).hexdigest()[:10]


def run_unit(ds: Dataset, protocol: str, seed: int, model_names: list[str], cfg: dict, out_dir: Path,
             tag: str = "main", scenario: dict | None = None, methods: list[str] | None = None,
             traits: list[str] | None = None) -> list[Path]:
    """Run all (trait, outer fold) cells for one dataset/protocol/seed and every requested model.

    ``scenario`` keys (all optional, used by the robustness experiments): train_fraction, marker_fraction,
    label_noise_sd, n_outer_folds, n_clusters, relatedness_k, inner_folds, alpha, reestimate.
    """
    sc = dict(scenario or {})
    cfg = json.loads(json.dumps(cfg))  # private copy
    if "relatedness_k" in sc:
        cfg["uq"]["relatedness_k"] = sc["relatedness_k"]
    if "inner_folds" in sc:
        cfg["uq"]["inner_folds"] = sc["inner_folds"]
    for k in ("wcp_n_pc", "wcp_C", "wcp_clip"):
        if k in sc:
            cfg["uq"][k] = sc[k]
    alpha = sc.get("alpha", cfg["study"]["alpha"])
    methods = methods or cfg["run"]["methods"]
    traits = traits or list(cfg["datasets"][ds.name]["traits"])
    traits = [t for t in ds.traits.columns if t.split("_")[0] in traits or t in traits]
    n_outer = sc.get("n_outer_folds", cfg["protocols"][protocol]["n_outer_folds"])
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{tag}__{ds.name}__{protocol}__s{seed}"
    todo = [m for m in model_names if not (out_dir / f"{stem}__{m}.parquet").exists()]
    paths = [out_dir / f"{stem}__{m}.parquet" for m in model_names]
    if not todo:
        return paths

    groups = ds.groups
    if "n_clusters" in sc and (ds.group_kind == "genotype_cluster" or sc.get("force_cluster_groups")):
        groups = cluster_groups(ds.X, sc["n_clusters"])
    X = ds.X
    if "marker_fraction" in sc:
        p = X.shape[1]
        sel = np.sort(rng_for(ds.name, "markers", seed, sc["marker_fraction"]).choice(
            p, max(int(round(sc["marker_fraction"] * p)), 20), replace=False))
        X = X[:, sel]

    models = {m: build_model(m, cfg) for m in todo}
    recs = {m: [] for m in todo}
    tims = {m: [] for m in todo}
    ctx_cache: dict = {}
    for trait in traits:
        y_all = ds.traits[trait].values.astype(np.float64)
        idx = np.where(~np.isnan(y_all))[0]
        sd_y = float(np.std(y_all[idx]))
        key_set = _hash(idx)
        rng_o = rng_for(ds.name, "outer", protocol, seed, key_set, n_outer, sc.get("n_clusters", 0))
        folds = group_folds(idx, groups, n_outer, rng_o) if protocol == "group" else random_folds(idx, n_outer, rng_o)
        for f, te in enumerate(folds):
            tr = np.setdiff1d(idx, te)
            if "train_fraction" in sc:
                tr = np.sort(rng_for(ds.name, "trainfrac", protocol, seed, f, sc["train_fraction"]).choice(
                    tr, int(round(sc["train_fraction"] * len(tr))), replace=False))
            y_used = y_all.copy()
            if sc.get("label_noise_sd", 0) > 0:
                nz = rng_for(ds.name, "noise", trait, protocol, seed, f, sc["label_noise_sd"]).normal(
                    0, sc["label_noise_sd"] * sd_y, len(tr))
                y_used[tr] = y_all[tr] + nz
            ck = (_hash(tr), tag)
            if ck not in ctx_cache:
                ctx_cache.clear() if len(ctx_cache) > 8 else None
                ctx_cache[ck] = build_fold_context(X, tr)
            ctx = ctx_cache[ck]
            for m in todo:
                set_all_seeds(seed * 1000 + f)
                out, tm = run_fold(models[m], ctx, tr, te, y_used, groups, cfg, seed,
                                   (ds.name, trait, protocol, seed, f, tag), methods, alpha,
                                   reestimate=bool(sc.get("reestimate", False)))
                df = pd.DataFrame({k: np.asarray(v) for k, v in out.items()})
                df.insert(0, "line_id", ds.ids[te])
                df.insert(1, "group", groups[te])
                df.insert(2, "y", y_all[te])
                df["sd_y"] = sd_y
                df["n_train"] = len(tr)
                for c, v in (("fold", f), ("trait", trait), ("model", m), ("protocol", protocol), ("seed", seed),
                             ("dataset", ds.name), ("tag", tag), ("alpha", alpha)):
                    df[c] = v
                recs[m].append(df)
                tims[m].append({"dataset": ds.name, "trait": trait, "model": m, "protocol": protocol, "seed": seed,
                                "fold": f, "n_train": len(tr), "tag": tag, **tm, "peak_rss_mb": peak_rss_mb()})
        log.info("%s %s %s s%d trait=%s done", tag, ds.name, protocol, seed, trait)
    for m in todo:
        full = pd.concat(recs[m], ignore_index=True)
        for c in full.columns:
            if full[c].dtype == np.float64 and c not in ("y", "sd_y", "alpha"):
                full[c] = full[c].astype(np.float32)
        full.to_parquet(out_dir / f"{stem}__{m}.parquet", index=False)
        pd.DataFrame(tims[m]).to_parquet(out_dir / f"{stem}__{m}__timing.parquet", index=False)
    return paths
