#!/usr/bin/env python
"""Run the leakage audit for all evaluation datasets and write results/audit/leakage_audit.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.data.audit import audit_dataset  # noqa: E402
from relcp.data.loaders import load_dataset  # noqa: E402
from relcp.utils.config import load_config  # noqa: E402
from relcp.utils.paths import get_paths  # noqa: E402


def main(mode="full"):
    cfg = load_config(mode)
    P = get_paths(mode)
    res = {}
    for name in cfg["run"]["datasets"]:
        ds = load_dataset(name, cfg)
        res[name] = audit_dataset(ds)
        r = res[name]
        print(name, {k: r[k] for k in ("n_lines", "n_markers_after_qc", "n_groups", "exact_duplicate_genotype_sets",
                                       "exact_duplicate_sets_spanning_groups", "near_duplicate_pairs_spanning_groups")})
    (P["audit"] / "leakage_audit.json").write_text(json.dumps(res, indent=2, default=str))
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "full")
