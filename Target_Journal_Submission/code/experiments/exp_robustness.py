"""Experiment 4 (robustness) and 7 (sensitivity): stress the group-shift setting with the kernel models.

Scenarios (all pre-specified in config.robustness): reduced training data, reduced marker density, label noise,
number of outer folds, number of clusters (wheat/rice), relatedness neighbourhood k, inner cross-fitting folds,
miscoverage level alpha, and per-fit re-estimation of the variance ratio (small-n datasets).
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.data.loaders import load_dataset  # noqa: E402
from relcp.training.runner import run_unit  # noqa: E402

log = logging.getLogger("relcp")


def scenarios(cfg: dict, dataset: str) -> list[tuple[str, dict]]:
    r = cfg["robustness"]
    out = [(f"rob_train{f}", {"train_fraction": f}) for f in r["train_fractions"]]
    out += [(f"rob_markers{f}", {"marker_fraction": f}) for f in r["marker_fractions"]]
    out += [(f"rob_noise{s}", {"label_noise_sd": s}) for s in r["label_noise_sd"]]
    out += [(f"rob_outer{k}", {"n_outer_folds": k}) for k in r["outer_folds"]]
    if dataset != "soynam":
        out += [(f"rob_clusters{k}", {"n_clusters": k}) for k in r["cluster_counts"]]
        out += [("rob_reestimate", {"reestimate": True})]
    out += [(f"rob_k{k}", {"relatedness_k": k}) for k in r["relatedness_k"]]
    out += [(f"rob_inner{j}", {"inner_folds": j}) for j in r["inner_folds"]]
    out += [(f"rob_alpha{a}", {"alpha": a}) for a in cfg["study"]["extra_alphas"]]
    return out


def run(cfg: dict, raw_dir: Path) -> None:
    r = cfg["robustness"]
    for name in cfg["run"]["datasets"]:
        ds = load_dataset(name, cfg)
        traits = r["soynam_traits"] if name == "soynam" else None
        for tag, sc in scenarios(cfg, name):
            for seed in r["seeds"]:
                run_unit(ds, r["protocol"], seed, r["models"], cfg, raw_dir, tag=tag, scenario=sc, traits=traits)
            log.info("robustness %s %s done", name, tag)


if __name__ == "__main__":
    from relcp.utils.config import load_config
    from relcp.utils.paths import get_paths

    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    run(load_config(mode), get_paths(mode)["raw"])
