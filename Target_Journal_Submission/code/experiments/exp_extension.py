"""Extension study: weighted-conformal baselines + four additional panels, on the two kernel predictors (design frozen in
supplementary/extension_preregistration.md).  Results go to results/extension/raw (tag 'ext'); the original results are untouched.
Also: the WCP sensitivity runs (tag 'wcps...') on the original panels."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.data.loaders import load_dataset  # noqa: E402
from relcp.training.runner import run_unit  # noqa: E402
from relcp.utils.config import SUBMISSION_ROOT, load_config  # noqa: E402

log = logging.getLogger("relcp")
EXT = Path(__file__).resolve().parents[1] / "config" / "extension.yaml"
OUT = SUBMISSION_ROOT / "results" / "extension" / "raw"


def run(which: str = "main") -> None:
    cfg = load_config("full", EXT)
    e = cfg["extension"]
    if which in ("main", "extra"):
        for name in (e["datasets"] if which == "main" else e["extra_datasets"]):
            ds = load_dataset(name, cfg)
            log.info("dataset %s: %d lines x %d markers, %d groups", name, ds.n, ds.X.shape[1], len(set(ds.groups)))
            for protocol in ("group", "random"):
                for seed in e["seeds"]:
                    run_unit(ds, protocol, seed, e["models"], cfg, OUT, tag="ext", methods=e["methods"])
    elif which == "cvp":
        c = cfg["cvp"]
        for name in c["datasets"]:
            ds = load_dataset(name, cfg)
            for seed in c["seeds"]:
                run_unit(ds, "group", seed, c["models"], cfg, OUT, tag="cvp", methods=c["methods"])
    elif which == "sens":
        s = e["sensitivity"]
        for name in s["datasets"]:
            ds = load_dataset(name, cfg)
            traits = s["soynam_traits"] if name == "soynam" else None
            for i, st in enumerate(s["settings"]):
                for seed in s["seeds"]:
                    run_unit(ds, "group", seed, s["models"], cfg, OUT, tag=f"wcps{i}", scenario=st, methods=s["methods"],
                             traits=traits)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    run(sys.argv[1] if len(sys.argv) > 1 else "main")
