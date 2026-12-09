"""Experiments 1-3, 6, 8, 9 (main performance, strong baselines, ablation, efficiency, error analysis, decision)
all derive from one set of runs: every dataset x protocol x seed x model, all interval procedures computed from the
same fitted predictors."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.data.loaders import load_dataset  # noqa: E402
from relcp.training.runner import run_unit  # noqa: E402

log = logging.getLogger("relcp")


def run(cfg: dict, raw_dir: Path) -> None:
    sbm = cfg["run"]["seeds_by_model"]
    for name in cfg["run"]["datasets"]:
        ds = load_dataset(name, cfg)
        log.info("dataset %s: %s lines x %s markers, %d groups", name, ds.n, ds.X.shape[1], len(set(ds.groups)))
        for protocol in ("group", "random"):
            seeds = sorted({s for m in cfg["run"]["models"] for s in sbm[m]})
            for seed in seeds:
                models = [m for m in cfg["run"]["models"] if seed in sbm[m]]
                run_unit(ds, protocol, seed, models, cfg, raw_dir, tag="main")


if __name__ == "__main__":
    from relcp.utils.config import load_config
    from relcp.utils.paths import get_paths

    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    run(load_config(mode), get_paths(mode)["raw"])
