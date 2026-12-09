"""Experiment 5 (generalisation across shift definitions) on SoyNAM:
  * family      : leave-groups-out with the 40 real families (the main experiment, reused)
  * cluster     : leave-groups-out with genotype clusters (k = generalization.cluster_k) instead of families
  * half        : two-fold split of families (train on ~half the population, test on the other half)
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.data.loaders import load_dataset  # noqa: E402
from relcp.training.runner import run_unit  # noqa: E402

log = logging.getLogger("relcp")


def run(cfg: dict, raw_dir: Path) -> None:
    g = cfg["generalization"]
    name = "soynam"
    ds = load_dataset(name, cfg)
    traits = cfg["robustness"]["soynam_traits"]
    for seed in g["seeds"]:
        run_unit(ds, "group", seed, g["models"], cfg, raw_dir, tag="gen_cluster",
                 scenario={"n_clusters": g["cluster_k"], "force_cluster_groups": True}, traits=traits)
        run_unit(ds, "group", seed, g["models"], cfg, raw_dir, tag="gen_half",
                 scenario={"n_outer_folds": g["half_split_folds"]}, traits=traits)
        log.info("generalization seed %d done", seed)


if __name__ == "__main__":
    from relcp.utils.config import load_config
    from relcp.utils.paths import get_paths

    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    run(load_config(mode), get_paths(mode)["raw"])
