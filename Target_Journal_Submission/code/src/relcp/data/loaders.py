"""Dataset loaders for the three public genomic-prediction panels.

Every loader returns a :class:`Dataset` with

* ``X``       – (n_lines, n_markers) float32 genotype matrix, NaN = missing (imputation is done fold-wise later),
* ``traits``  – DataFrame (n_lines x n_traits) with NaN where a line has no record for a trait,
* ``groups``  – array of group labels defining the *population structure* used for leave-group-out validation,
* ``meta``    – provenance / preprocessing record that is written to the results folder.

Groups
------
* SoyNAM: the 40 recombinant-inbred-line families of the nested association mapping design (real families).
* Wheat / rice: no pedigree families are public, so groups are *genotype clusters* (Ward linkage on the top
  principal components of the standardised marker matrix; label-free).  This is a documented modelling choice;
  the sensitivity of the conclusions to the number of clusters is examined in the robustness experiments.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from relcp.utils.seed import rng_for

CODE_ROOT = Path(__file__).resolve().parents[3]
RAW = CODE_ROOT / "data" / "raw"


@dataclass
class Dataset:
    name: str
    ids: np.ndarray
    X: np.ndarray
    traits: pd.DataFrame
    groups: np.ndarray
    group_kind: str
    meta: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return self.X.shape[0]

    def trait_mask(self, trait: str) -> np.ndarray:
        return self.traits[trait].notna().values


# ----------------------------------------------------------------------------------------------------------------
def marker_qc(X: np.ndarray, maf_min: float, miss_max: float) -> tuple[np.ndarray, dict]:
    """Label-free marker filter (missingness, minor-allele frequency, monomorphic).

    MAF is computed from the coding's mean assuming allele-dosage coding scaled to its max (0/1/2 -> /2, 0/1 -> as is,
    rice -1..1 -> shifted).  Applied once to all lines before any splitting; uses no phenotype information.
    """
    miss = np.isnan(X).mean(0)
    mu = np.nanmean(X, 0)
    lo, hi = np.nanmin(X, 0), np.nanmax(X, 0)
    p = (mu - lo) / np.maximum(hi - lo, 1e-9)
    maf = np.minimum(p, 1 - p)
    keep = (miss <= miss_max) & (maf >= maf_min) & ((hi - lo) > 0)
    return keep, {"n_markers_in": int(X.shape[1]), "n_markers_kept": int(keep.sum()), "maf_min": maf_min,
                  "miss_max": miss_max}


def cluster_groups(X: np.ndarray, n_clusters: int, n_pc: int = 10, seed: int = 0) -> np.ndarray:
    """Ward clustering on the top PCs of mean-imputed, standardised markers (genotypes only)."""
    from scipy.cluster.hierarchy import fcluster, linkage

    Xi = np.where(np.isnan(X), np.nanmean(X, 0), X)
    Xs = (Xi - Xi.mean(0)) / np.maximum(Xi.std(0), 1e-6)
    # randomized low-rank PCA through the Gram matrix (n << p)
    K = (Xs @ Xs.T) / Xs.shape[1]
    w, V = np.linalg.eigh(K.astype(np.float64))
    idx = np.argsort(w)[::-1][:n_pc]
    pcs = V[:, idx] * np.sqrt(np.maximum(w[idx], 0))
    Zl = linkage(pcs, method="ward")
    lab = fcluster(Zl, t=n_clusters, criterion="maxclust")
    return np.array([f"C{c:02d}" for c in lab])


# ----------------------------------------------------------------------------------------------------------------
def load_wheat(cfg: dict) -> Dataset:
    import pyreadr

    r = pyreadr.read_r(RAW / "wheat" / "wheat.RData")
    X = r["wheat.X"].values.astype(np.float32)
    Y = r["wheat.Y"].copy()
    Y.columns = [f"GY_env{c}" for c in Y.columns]
    ids = np.array([f"W{i:03d}" for i in range(X.shape[0])])
    keep, qc = marker_qc(X, cfg["maf_min"], cfg["miss_max"])
    X = X[:, keep]
    g = cluster_groups(X, cfg["n_clusters"], seed=0)
    meta = {"source": "BGLR::wheat (CIMMYT global wheat program, 599 lines, DArT markers)", "qc": qc,
            "trait_note": "grain yield in four target environments, provided standardised (mean 0, sd 1)",
            "group_definition": f"Ward clusters (k={cfg['n_clusters']}) on top-10 marker PCs"}
    return Dataset("wheat", ids, X, Y.reset_index(drop=True), g, "genotype_cluster", meta)


def _two_way_effects(df: pd.DataFrame, trait: str, n_iter: int = 30) -> pd.Series:
    """Line effects from an additive line + environment model fitted by backfitting (handles unbalanced data)."""
    d = df[["strain", "environ", trait]].dropna().copy()
    d["strain"], d["environ"] = d["strain"].astype(str), d["environ"].astype(str)
    if d.empty:
        return pd.Series(dtype=float)
    env = d.groupby("environ")[trait].mean()
    e = d["environ"].map(env).astype(float).values
    y = d[trait].values.astype(float)
    line = pd.Series(0.0, index=d["strain"].unique())
    for _ in range(n_iter):
        line = pd.Series(y - e, index=d["strain"].values).groupby(level=0).mean()
        l_obs = d["strain"].map(line).astype(float).values
        env = pd.Series(y - l_obs, index=d["environ"].values).groupby(level=0).mean()
        e = d["environ"].map(env).astype(float).values
    return line


def load_soynam(cfg: dict) -> Dataset:
    import pyreadr

    r = pyreadr.read_r(RAW / "soynam" / "soynam.RData")
    d, G = r["data.line"], r["gen.raw"]
    d = d.reset_index(drop=True)
    d["strain"], d["environ"] = d["strain"].astype(str), d["environ"].astype(str)
    for t in cfg["traits"]:
        d[t] = pd.to_numeric(d[t], errors="coerce")
    fam = d.groupby("strain")["family"].agg(lambda s: s.mode().iloc[0])
    G.index = G.index.astype(str)
    common = [i for i in G.index if i in fam.index]
    G = G.loc[common]
    X = G.values.astype(np.float32)
    traits = pd.DataFrame({t: _two_way_effects(d, t).reindex(common) for t in cfg["traits"]}, index=common)
    keep, qc = marker_qc(X, cfg["maf_min"], cfg["miss_max"])
    X = X[:, keep]
    ids = np.array(common)
    groups = np.array([f"F{int(float(fam[i])):02d}" for i in common])
    meta = {"source": "SoyNAM::soynam (Song et al. 2017; 40 NAM families, 18 environments 2011-2013)", "qc": qc,
            "trait_note": "line effects from additive line+environment backfitting model over all environments",
            "group_definition": "40 NAM families (real biparental families sharing the common parent IA3023)",
            "n_lines_without_genotype_or_phenotype_dropped": int(d["strain"].nunique() - len(common))}
    return Dataset("soynam", ids, X, traits.reset_index(drop=True), groups, "family", meta)


def load_rice(cfg: dict) -> Dataset:
    g = pd.read_csv(RAW / "rice" / "MET_crfilt_.90_outliers_removed_for_RRBlup_line_corrected.csv",
                    low_memory=False)
    ids_all = g["Entry"].astype(str).values
    X = g.drop(columns="Entry").values.astype(np.float32)
    ds = pd.read_csv(RAW / "rice" / "2012DSRYT_Predicted_means_FINAL_PUBLIC.csv").set_index("GHID")
    ws = pd.read_csv(RAW / "rice" / "2012WSRYT_Predicted_means_FINAL_PUBLIC.csv").set_index("GHID")
    cols = {}
    for season, tab in (("DS", ds), ("WS", ws)):
        for t in cfg["traits"]:
            cols[f"{t}_{season}"] = tab[t].reindex(ids_all)
    traits = pd.DataFrame(cols)
    has_any = traits.notna().any(axis=1).values
    X, ids, traits = X[has_any], ids_all[has_any], traits.loc[has_any].reset_index(drop=True)
    keep, qc = marker_qc(X, cfg["maf_min"], cfg["miss_max"])
    X = X[:, keep]
    if cfg.get("n_markers") and X.shape[1] > cfg["n_markers"]:
        sel = np.sort(rng_for("rice-markers", cfg["marker_seed"]).choice(X.shape[1], cfg["n_markers"], replace=False))
        X = X[:, sel]
        qc["n_markers_subsampled"] = int(cfg["n_markers"])
    groups = cluster_groups(X, cfg["n_clusters"], seed=0)
    meta = {"source": "Spindel et al. 2015 PLoS Genet, IRRI irrigated breeding lines, genotypes + 2012 DS/WS yield "
                      "trials (ricediversity.org)", "qc": qc,
            "trait_note": "'predicted means' from the original mixed-model analysis; DS = dry season, WS = wet season",
            "group_definition": f"Ward clusters (k={cfg['n_clusters']}) on top-10 marker PCs"}
    return Dataset("rice", ids, X, traits, groups, "genotype_cluster", meta)


def load_mice_dev(cfg: dict) -> Dataset:
    """DEVELOPMENT-ONLY set (laboratory mice, BGLR::mice).  Not a plant dataset and never part of the reported
    evaluation: used solely to choose the difficulty-function family before the plant experiments were run."""
    import pyreadr

    r = pyreadr.read_r(RAW / "mice" / "mice.RData")
    X = r["mice.X"].values.astype(np.float32)
    P = r["mice.pheno"]
    traits = P[["Obesity.BMI", "Obesity.BodyLength"]].copy()
    traits.columns = ["BMI", "BodyLength"]
    keep, qc = marker_qc(X, cfg["maf_min"], cfg["miss_max"])
    X = X[:, keep]
    g = cluster_groups(X, cfg["n_clusters"], seed=0)
    meta = {"source": "BGLR::mice (Valdar et al. 2006 heterogeneous stock), DEVELOPMENT ONLY", "qc": qc,
            "group_definition": f"Ward clusters (k={cfg['n_clusters']}) on top-10 marker PCs"}
    return Dataset("mice_dev", P["SUBJECT.NAME"].astype(str).values, X, traits.reset_index(drop=True), g,
                   "genotype_cluster", meta)


LOADERS = {"wheat": load_wheat, "soynam": load_soynam, "rice": load_rice, "mice_dev": load_mice_dev}


def apply_hygiene(ds: Dataset, cfg: dict) -> Dataset:
    """Label-free data hygiene decided from the leakage audit (before any model was trained)."""
    hy = cfg["study"].get("data_hygiene", {})
    if not hy.get("exclude_cross_group_near_duplicates", False):
        return ds
    from relcp.preprocessing.genotype import cross_group_near_duplicates

    drop = cross_group_near_duplicates(ds.X, ds.groups, hy.get("near_dup_r", 0.98))
    keep = ~drop
    meta = dict(ds.meta)
    meta["hygiene"] = {"rule": f"exclude lines with a near-identical genotype (r>={hy.get('near_dup_r', 0.98)}) in a "
                               "different group", "n_excluded": int(drop.sum()), "n_before": int(ds.n)}
    return Dataset(ds.name, ds.ids[keep], ds.X[keep], ds.traits.loc[keep].reset_index(drop=True), ds.groups[keep],
                   ds.group_kind, meta)


def load_dataset(name: str, cfg: dict) -> Dataset:
    """Load a dataset using its section of the experiment configuration (+ label-free hygiene)."""
    ds = apply_hygiene(LOADERS[name](cfg["datasets"][name]), cfg)
    mg = cfg["datasets"][name].get("max_groups")  # quick-mode only: keep the first N groups (sorted labels)
    if mg:
        keep_g = sorted(set(ds.groups))[:mg]
        k = np.isin(ds.groups, keep_g)
        ds = Dataset(ds.name, ds.ids[k], ds.X[k], ds.traits.loc[k].reset_index(drop=True), ds.groups[k], ds.group_kind,
                     {**ds.meta, "quick_subsample_groups": keep_g})
    cache = CODE_ROOT / "data" / "processed" / f"{name}.npz"
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, ids=ds.ids, groups=ds.groups, traits=ds.traits.values, X_shape=np.array(ds.X.shape))
    return ds


from relcp.data.loaders_ext import EXT_LOADERS  # noqa: E402  (extension panels; imported last because it needs Dataset)

LOADERS.update(EXT_LOADERS)
