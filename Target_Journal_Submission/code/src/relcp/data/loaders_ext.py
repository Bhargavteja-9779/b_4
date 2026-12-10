"""Loaders for the four additional panels of the extension study (apple, pine, rdp1, maize).

Same contract as :mod:`relcp.data.loaders`: a :class:`Dataset` with a genotype matrix (NaN = missing), a trait table and
group labels defining the population structure used for leave-groups-out validation.  Groups:

* apple : 17 real full-sib families (pedigree column ``Family``)
* pine  : 71 real full-sib families (Mother x Father crosses of loblolly pine)
* rdp1  : 5 real rice subpopulations of the Rice Diversity Panel 1 (IND, AUS, TEJ, TRJ, ADMIX; AROMATIC, 14 accessions,
          is merged into ADMIX because it has fewer than ``min_group`` accessions)
* maize : Ward clusters on marker principal components (no public pedigree), as for wheat and rice
"""
from __future__ import annotations

import gzip
from pathlib import Path

import numpy as np
import pandas as pd

from relcp.data.loaders import RAW, Dataset, _two_way_effects, cluster_groups, marker_qc
from relcp.utils.seed import rng_for


def _subsample_markers(X: np.ndarray, qc: dict, cfg: dict, tag: str) -> np.ndarray:
    if cfg.get("n_markers") and X.shape[1] > cfg["n_markers"]:
        sel = np.sort(rng_for(tag, cfg["marker_seed"]).choice(X.shape[1], cfg["n_markers"], replace=False))
        qc["n_markers_subsampled"] = int(cfg["n_markers"])
        return X[:, sel]
    return X


def load_apple(cfg: dict) -> Dataset:
    import pyreadr

    ph = pyreadr.read_r(RAW / "apple" / "pheno.apple.rda")["pheno.apple"]
    ge = pyreadr.read_r(RAW / "apple" / "geno.apple.rda")["geno.apple"]
    ph = ph.set_index("INDIV")
    ids = [i for i in ge.index if i in ph.index]
    traits = ph.loc[ids, cfg["traits"]].astype(float)
    has = traits.notna().any(axis=1).values
    ids = np.array(ids)[has]
    X = ge.loc[ids].values.astype(np.float32)
    keep, qc = marker_qc(X, cfg["maf_min"], cfg["miss_max"])
    meta = {"source": "ASRgenomics::apple, from Kumar et al. 2015 (247 apple clones from full-sib families, 2,828 SNP)", "qc": qc,
            "trait_note": "fruit-quality phenotypes as provided, Hawkes Bay site (suffix HB); trait names as in the source file",
            "group_definition": "17 real full-sib families (column Family)"}
    return Dataset("apple", ids, X[:, keep], traits.loc[ids].reset_index(drop=True), np.array([str(f) for f in ph.loc[ids, "Family"]]),
                   "family", meta)


def load_pine(cfg: dict) -> Dataset:
    import pyreadr

    ph = pyreadr.read_r(RAW / "pine" / "pheno.pine.rda")["pheno.pine"]
    ge = pyreadr.read_r(RAW / "pine" / "geno.pine926.rda")["geno.pine926"]
    ph["Genotype"] = ph["Genotype"].astype(str)
    ge.index = ge.index.astype(str)
    ph = ph.drop_duplicates("Genotype").set_index("Genotype")
    ids = np.array([i for i in ge.index if i in ph.index])
    X = ge.loc[ids].values.astype(np.float32)
    X[X < 0] = np.nan                                   # -9 codes a missing genotype
    keep, qc = marker_qc(X, cfg["maf_min"], cfg["miss_max"])
    traits = ph.loc[ids, cfg["traits"]].astype(float).reset_index(drop=True)
    groups = np.array([f"{m}x{f}" for m, f in zip(ph.loc[ids, "Mother"].astype(str), ph.loc[ids, "Father"].astype(str))])
    meta = {"source": "ASRgenomics::pine, from Resende et al. 2012 (loblolly pine, 4,853 SNP)", "qc": qc,
            "trait_note": "DBH_Adj: deregressed estimated breeding value for diameter at breast height at age 6 (site Nassau), as provided",
            "group_definition": "71 full-sib families (Mother x Father)"}
    return Dataset("pine", ids, X[:, keep], traits, groups, "family", meta)


def _rdp_dosage(path: Path) -> tuple[list[str], np.ndarray]:
    """Allele-dosage matrix (lines x SNPs) from the letter-coded RDP1 genotype file (dosage of the minor allele)."""
    with gzip.open(path, "rt") as fh:
        df = pd.read_csv(fh)
    lines = list(df.columns[3:])
    G = df.iloc[:, 3:].astype(str).values
    out = np.full(G.shape, np.nan, np.float32)
    for r in range(G.shape[0]):
        row = G[r]
        a1 = np.array([s.split("/")[0] for s in row])
        a2 = np.array([s.split("/")[-1] for s in row])
        ok = np.isin(a1, list("ACGT")) & np.isin(a2, list("ACGT"))
        alle, cnt = np.unique(np.concatenate([a1[ok], a2[ok]]), return_counts=True)
        if len(alle) < 2:
            out[r, ok] = 0.0
            continue
        minor = alle[np.argmin(cnt)]
        out[r, ok] = (a1[ok] == minor).astype(np.float32) + (a2[ok] == minor).astype(np.float32)
    return lines, out.T


RDP_TRAITS = {"FT_AR": "Flowering time at Arkansas", "PH": "Plant height", "SL": "Seed length",
              "SNP_PAN": "Seed number per panicle"}


def load_rdp1(cfg: dict) -> Dataset:
    d = RAW / "rdp1"
    lines, X = _rdp_dosage(d / "RiceDiversity.44K.MSU6.Genotypes.csv.gz")
    nsftv = np.array([int(s.split("_")[1]) for s in lines])
    gp = pd.read_csv(d / "RiceDiversity.44K.germplasm.csv", skiprows=1, usecols=range(12), nrows=413).set_index("NSFTV.ID")
    ph = pd.read_csv(d / "RiceDiversity_44K_Phenotypes_34traits_PLINK.txt", sep="\t").set_index("NSFTVID")
    ph = ph.replace(-9, np.nan)
    keep_l = np.array([i in gp.index and i in ph.index for i in nsftv])
    nsftv, X = nsftv[keep_l], X[keep_l]
    traits = pd.DataFrame({k: ph.loc[nsftv, v].astype(float).values for k, v in RDP_TRAITS.items() if k in cfg["traits"]})
    sub = gp.loc[nsftv, "Sub-population"].astype(str)
    small = sub.value_counts()[lambda s: s < cfg.get("min_group", 20)].index
    groups = np.array(["ADMIX" if s in small else s for s in sub])
    keep, qc = marker_qc(X, cfg["maf_min"], cfg["miss_max"])
    X = _subsample_markers(X[:, keep], qc, cfg, "rdp1-markers")
    meta = {"source": "Rice Diversity Panel 1, 44K SNP set (Zhao et al. 2011 Nat Commun; ricediversity.org)", "qc": qc,
            "trait_note": "phenotypes as provided; missing codes (-9) set to NaN",
            "group_definition": f"5 real subpopulations (labels merged below {cfg.get('min_group', 20)} accessions: "
                                f"{sorted(small)} -> ADMIX)"}
    return Dataset("rdp1", nsftv.astype(str), X, traits, groups, "subpopulation", meta)


def load_maize(cfg: dict, real_groups: bool = False) -> Dataset:
    import pyreadr

    mk = pyreadr.read_r(RAW / "maize" / "dropsMarkers.rda")["dropsMarkers"]
    ph = pyreadr.read_r(RAW / "maize" / "dropsPheno.rda")["dropsPheno"]
    mk["Ind"] = mk["Ind"].astype(str)
    ph["Variety_ID"] = ph["Variety_ID"].astype(str)
    ids = [i for i in mk["Ind"] if i in set(ph["Variety_ID"])]
    mk = mk.set_index("Ind").loc[ids]
    X = mk.values.astype(np.float32)
    d = ph.rename(columns={"Variety_ID": "strain", "Experiment": "environ"})
    traits = pd.DataFrame({t: _two_way_effects(d, t).reindex(ids) for t in cfg["traits"]})
    keep, qc = marker_qc(X, cfg["maf_min"], cfg["miss_max"])
    X = _subsample_markers(X[:, keep], qc, cfg, "maize-markers")
    if real_groups:   # sensitivity analysis (Amendment A2): the four published genetic groups of the panel
        gg = ph.drop_duplicates("Variety_ID").set_index("Variety_ID").loc[ids, "geneticGroup"]
        groups = np.array([str(g) for g in gg])
    else:
        groups = cluster_groups(X, cfg["n_clusters"], seed=0)
    meta = {"source": "statgenGWAS::drops (DROPS maize panel; 246 lines, 10 field experiments, 41,722 SNP)",
            "qc": qc, "trait_note": "line effects from an additive line + experiment backfitting model",
            "group_definition": ("4 published genetic groups (column geneticGroup)" if real_groups
                                 else f"Ward clusters (k={cfg['n_clusters']}) on top-10 marker PCs")}
    return Dataset("maize_gg" if real_groups else "maize", np.array(ids), X, traits.reset_index(drop=True), groups,
                   "genetic_group" if real_groups else "genotype_cluster", meta)


def load_maize_gg(cfg: dict) -> Dataset:
    return load_maize(cfg, real_groups=True)


EXT_LOADERS = {"apple": load_apple, "pine": load_pine, "rdp1": load_rdp1, "maize": load_maize, "maize_gg": load_maize_gg}
