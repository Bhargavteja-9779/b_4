"""Known-truth simulation of the validity condition (design frozen in supplementary/extension_preregistration.md, E4)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.data.simulate import SCENARIOS, simulate  # noqa: E402
from relcp.models.kernel_mixed import KernelMixedModel  # noqa: E402
from relcp.preprocessing.genotype import build_fold_context  # noqa: E402
from relcp.training.uq_fold import run_fold  # noqa: E402
from relcp.utils.config import SUBMISSION_ROOT, load_config  # noqa: E402
from relcp.utils.seed import set_all_seeds  # noqa: E402

EXT = Path(__file__).resolve().parents[1] / "config" / "extension.yaml"
OUT = SUBMISSION_ROOT / "results" / "extension" / "simulation_results.csv"


def one(si: int, rep: int, cfgpath=EXT, variant: dict | None = None, methods: list[str] | None = None) -> list[dict]:
    cfg = load_config("full", cfgpath)
    v_name = (variant or {}).get("name", "frozen")
    cfg["uq"].update({k: v for k, v in (variant or {}).items() if k != "name"})
    sim = cfg["simulation"]
    sc = SCENARIOS[si]
    seed = sim["seed0"] + rep
    rng = np.random.default_rng([seed, si])
    set_all_seeds(seed)
    X, y, groups, te = simulate(sc, sim, rng)
    tr = np.setdiff1d(np.arange(len(y)), te)
    ctx = build_fold_context(X, tr)
    out, tm = run_fold(KernelMixedModel("linear"), ctx, tr, te, y, groups, cfg, seed, ("sim", sc.name, rep),
                       (methods or (sim["methods"] if variant is None else ["cv_rand", "grp", "wcp_rand", "wcp_grp", "wcp_rho"])),
                       cfg["study"]["alpha"])
    sd = float(np.std(y))
    rows = []
    r_pt = float(np.corrcoef(y[te], out["yhat"])[0, 1])
    R = tm.get("diag_q_group", np.nan) / tm.get("diag_q_rand", np.nan)
    for m in (methods or (sim["methods"] if variant is None else ["cv_rand", "grp", "wcp_rand", "wcp_grp", "wcp_rho"])):
        lo, hi = out[f"lo_{m}"], out[f"hi_{m}"]
        cov = (y[te] >= lo) & (y[te] <= hi)
        gcov = pd.Series(cov).groupby(groups[te]).mean()
        rows.append({"scenario": sc.name, "variant": v_name, "rep": rep, "method": m, "coverage": float(cov.mean()),
                     "width_rel": float(np.mean(hi - lo) / sd), "group_cov_min": float(gcov.min()),
                     "group_cov_sd": float(gcov.std(ddof=0)), "pearson_r": r_pt, "shift_index": float(R),
                     "n_test": len(te)})
    return rows


def run_variants(n_rep: int | None = None, n_jobs: int = 4) -> pd.DataFrame:
    """Weighted procedures under the alternative weight settings of Amendment A3."""
    from joblib import Parallel, delayed

    cfg = load_config("full", EXT)
    n_rep = n_rep or cfg["simulation"]["n_rep"]
    jobs = [(si, r, v) for si in range(len(SCENARIOS)) for r in range(n_rep) for v in cfg["simulation"]["wcp_variants"]]
    res = Parallel(n_jobs=n_jobs, verbose=5)(delayed(one)(si, r, EXT, v) for si, r, v in jobs)
    df = pd.DataFrame([row for rows in res for row in rows])
    df.to_csv(OUT.with_name("simulation_wcp_variants.csv"), index=False)
    return df


def run_cvp(n_rep: int | None = None, n_jobs: int = 4) -> pd.DataFrame:
    """Group CV+ and random CV+ on the same replicates (Amendment A4)."""
    from joblib import Parallel, delayed

    cfg = load_config("full", EXT)
    n_rep = n_rep or cfg["simulation"]["n_rep"]
    ms = ["cv_rand", "grp", "grp_cvp", "rand_cvp"]
    res = Parallel(n_jobs=n_jobs, verbose=5)(delayed(one)(si, r, EXT, None, ms) for si in range(len(SCENARIOS)) for r in range(n_rep))
    df = pd.DataFrame([row for rows in res for row in rows])
    df.to_csv(OUT.with_name("simulation_cvp.csv"), index=False)
    return df


def run(n_rep: int | None = None, n_jobs: int = 4) -> pd.DataFrame:
    from joblib import Parallel, delayed

    cfg = load_config("full", EXT)
    n_rep = n_rep or cfg["simulation"]["n_rep"]
    jobs = [(si, r) for si in range(len(SCENARIOS)) for r in range(n_rep)]
    res = Parallel(n_jobs=n_jobs, verbose=5)(delayed(one)(si, r) for si, r in jobs)
    df = pd.DataFrame([row for rows in res for row in rows])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    return df


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    nj = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    if len(sys.argv) > 3 and sys.argv[3] == "cvp":
        d = run_cvp(n, nj)
        print(d.groupby(["scenario", "method"])[["coverage", "width_rel"]].mean().round(3).to_string())
        sys.exit(0)
    if len(sys.argv) > 3 and sys.argv[3] == "variants":
        d = run_variants(n, nj)
        print(d.groupby(["variant", "scenario", "method"])[["coverage", "width_rel"]].mean().round(3).to_string())
        sys.exit(0)
    d = run(n, nj)
    print(d.groupby(["scenario", "method"])[["coverage", "width_rel"]].mean().round(3).to_string())
