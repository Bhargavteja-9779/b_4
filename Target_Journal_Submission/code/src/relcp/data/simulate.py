"""Known-truth simulation of structured breeding populations (extension study, design in
supplementary/extension_preregistration.md, section E4).

Genotypes are unlinked biallelic SNPs.  Groups are either subpopulations (Balding-Nichols F-model) or F2 families of
founder pairs.  Phenotype = additive polygenic value + environmental noise with known heritability.  The generating process
is the same for every group (groups are *exchangeable*) except in the scenario that deliberately violates it.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Scenario:
    name: str
    kind: str = "pop"              # pop | fam
    fst: float = 0.10
    effect_corr: float = 1.0       # correlation of QTL effects between two groups
    test_fst: float | None = None  # if set, the test groups come from a more diverged process (exchangeability violated)
    protocol: str = "group"        # group | random
    n_groups: int | None = None
    group_size: int | None = None
    n_test_groups: int | None = None


SCENARIOS = [
    Scenario("pop_F002", fst=0.02), Scenario("pop_F010", fst=0.10), Scenario("pop_F025", fst=0.25),
    Scenario("fam_F010", kind="fam", fst=0.10),
    Scenario("het_corr07", fst=0.10, effect_corr=0.7), Scenario("het_corr04", fst=0.10, effect_corr=0.4),
    Scenario("few_groups", fst=0.10, n_groups=8, group_size=75, n_test_groups=2),
    Scenario("novel_F025", fst=0.05, test_fst=0.25),
    Scenario("control_random", fst=0.10, protocol="random"),
]


def _bn_freqs(rng, p0: np.ndarray, fst: float, k: int) -> np.ndarray:
    a, b = p0 * (1 - fst) / fst, (1 - p0) * (1 - fst) / fst
    return np.clip(rng.beta(a[None, :], b[None, :], size=(k, len(p0))), 1e-4, 1 - 1e-4)


def simulate(sc: Scenario, cfg: dict, rng: np.random.Generator):
    """Return (X, y, groups, test_groups) for one replicate; X is float32 allele dosage (0/1/2)."""
    G = sc.n_groups or cfg["n_groups"]
    m = sc.group_size or cfg["group_size"]
    n_test_g = sc.n_test_groups or cfg["n_test_groups"]
    p0 = rng.uniform(0.1, 0.9, cfg["n_snp"])
    g_id = np.repeat(np.arange(G), m)
    if sc.kind == "pop":
        n_train_g = G - n_test_g
        f_tr = _bn_freqs(rng, p0, sc.fst, n_train_g)
        f_te = _bn_freqs(rng, p0, sc.test_fst, n_test_g) if sc.test_fst else _bn_freqs(rng, p0, sc.fst, n_test_g)
        # which groups are held out is decided below; draw the group-specific frequency vectors in a random order
        freqs = np.vstack([f_tr, f_te])
        order = rng.permutation(G)
        freqs = freqs[order]
        novel = np.isin(order, np.arange(n_train_g, G))   # True for groups drawn from the (possibly diverged) test process
        X = rng.binomial(2, freqs[g_id]).astype(np.float32)
    else:
        n_f = 30
        ff = _bn_freqs(rng, p0, sc.fst, 4)[rng.integers(0, 4, n_f)]      # founders from 4 subpopulations
        F = 2 * rng.binomial(1, ff)                                       # inbred founders: dosage 0 or 2
        X = np.empty((G * m, cfg["n_snp"]), np.float32)
        for g in range(G):
            a, b = rng.choice(n_f, 2, replace=False)
            X[g * m:(g + 1) * m] = rng.binomial(2, (F[a] + F[b]) / 4.0)
        novel = np.zeros(G, bool)
    n = X.shape[0]
    # architecture: n_qtl causal SNPs, N(0,1) effects (group-specific effects when effect_corr < 1)
    qtl = rng.choice(cfg["n_snp"], cfg["n_qtl"], replace=False)
    Z = X[:, qtl]
    Z = (Z - Z.mean(0)) / np.maximum(Z.std(0), 1e-6)
    beta = rng.normal(size=cfg["n_qtl"])
    if sc.effect_corr < 1.0:
        r = np.sqrt(sc.effect_corr)
        B = r * beta[None, :] + np.sqrt(1 - r**2) * rng.normal(size=(G, cfg["n_qtl"]))
        g_val = np.einsum("ij,ij->i", Z, B[g_id])
    else:
        g_val = Z @ beta
    g_val = (g_val - g_val.mean()) / g_val.std() * np.sqrt(cfg["h2"])
    y = g_val + rng.normal(0, np.sqrt(1 - cfg["h2"]), n)
    if sc.protocol == "random":
        te = np.sort(rng.choice(n, int(round(0.2 * n)), replace=False))
        test_groups = []
    else:
        if sc.test_fst:
            tg = np.where(novel)[0]
        else:
            tg = rng.choice(G, n_test_g, replace=False)
        te = np.where(np.isin(g_id, tg))[0]
        test_groups = list(tg)
    groups = np.array([f"G{g:02d}" for g in g_id])
    return X, y, groups, te
