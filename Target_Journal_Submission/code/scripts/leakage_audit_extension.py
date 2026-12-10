#!/usr/bin/env python
"""Leakage audit of the four extension panels -> results/extension/audit/leakage_audit_extension.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from relcp.data.audit import audit_dataset  # noqa: E402
from relcp.data.loaders import load_dataset  # noqa: E402
from relcp.utils.config import SUBMISSION_ROOT, load_config  # noqa: E402

EXT = Path(__file__).resolve().parents[1] / "config" / "extension.yaml"


def main():
    cfg = load_config("full", EXT)
    out = SUBMISSION_ROOT / "results" / "extension" / "audit"
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for name in ("apple", "pine", "rdp1", "maize"):
        res[name] = audit_dataset(load_dataset(name, cfg))
        r = res[name]
        print(name, {k: r[k] for k in ("n_lines", "n_markers_after_qc", "n_groups", "exact_duplicate_sets_spanning_groups",
                                       "near_duplicate_pairs_spanning_groups")})
    (out / "leakage_audit_extension.json").write_text(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    main()
