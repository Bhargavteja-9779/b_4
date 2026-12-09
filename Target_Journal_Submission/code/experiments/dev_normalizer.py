"""DEVELOPMENT experiment: choose the difficulty-function family of the proposed procedure.

PRE-REGISTERED SELECTION RULE (written before this script was run):
  Data   : BGLR mouse panel (not a plant dataset; excluded from every reported evaluation), development seeds 100, 101
           (disjoint from the evaluation seeds 0-4), traits BMI and BodyLength, models gblup and rkhs, protocols
           {group, random}.
  Score  : validity(kind) = mean over cells of 0.5*|coverage - 0.90| + 0.5*bin_gap_mean  for method grp_norm,
           where bin_gap_mean is the mean absolute deviation of the coverage within the five relatedness quintiles.
           (Group-protocol cells and random-protocol cells are weighted equally.)
  Rule   : the normalizer kind with the smallest validity score is frozen into config/default.yaml (uq.normalizer)
           and is not changed afterwards.  Results are written to results/development/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.data.loaders import load_dataset  # noqa: E402
from relcp.evaluation.metrics import summarize  # noqa: E402
from relcp.training.runner import run_unit  # noqa: E402
from relcp.utils.config import SUBMISSION_ROOT, load_config  # noqa: E402

DEV_SEEDS = [100, 101]
KINDS = ["isotonic", "linear", "binned"]


def main(mode: str = "full") -> dict:
    cfg = load_config(mode)
    ds = load_dataset("mice_dev", cfg)
    out = SUBMISSION_ROOT / "results" / ("development" if mode == "full" else "quick/development")
    rows = []
    for kind in KINDS:
        c = json.loads(json.dumps(cfg))
        c["uq"]["normalizer"] = kind
        for proto in ("group", "random"):
            for s in DEV_SEEDS:
                for p in run_unit(ds, proto, s, ["gblup", "rkhs"], c, out, tag=f"dev_{kind}", methods=["grp", "grp_norm"]):
                    df = pd.read_parquet(p)
                    sm = summarize(df)
                    sm["kind"] = kind
                    rows.append(sm)
    allr = pd.concat(rows, ignore_index=True)
    allr.to_csv(out / "dev_normalizer_metrics.csv", index=False)
    g = allr[allr.method == "grp_norm"].copy()
    g["validity"] = 0.5 * (g.coverage - 0.9).abs() + 0.5 * g.bin_gap_mean
    score = g.groupby("kind")["validity"].mean().sort_values()
    detail = g.groupby(["kind", "protocol"])[["coverage", "bin_gap_mean", "width_rel", "validity"]].mean().round(4)
    ref = allr[allr.method == "grp"].groupby("protocol")[["coverage", "bin_gap_mean", "width_rel"]].mean().round(4)
    res = {"validity_by_kind": score.round(4).to_dict(), "selected": score.index[0],
           "detail": detail.reset_index().to_dict("records"), "reference_unnormalised_grp": ref.reset_index().to_dict("records")}
    (out / "dev_normalizer_selection.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "full")
