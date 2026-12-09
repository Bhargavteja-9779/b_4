"""Output locations.  Quick-mode artefacts live in results/quick/ and never mix with full-mode results."""
from __future__ import annotations

from pathlib import Path

from relcp.utils.config import SUBMISSION_ROOT


def get_paths(mode: str) -> dict[str, Path]:
    base = SUBMISSION_ROOT if mode == "full" else SUBMISSION_ROOT / "results" / "quick"
    d = {
        "raw": (SUBMISSION_ROOT / "results" / "raw") if mode == "full" else base / "raw",
        "results": SUBMISSION_ROOT / "results" if mode == "full" else base,
        "figures": SUBMISSION_ROOT / "figures" if mode == "full" else base / "figures",
        "tables": SUBMISSION_ROOT / "tables" if mode == "full" else base / "tables",
        "logs": (SUBMISSION_ROOT / "results" / "experiment_logs") if mode == "full" else base / "logs",
        "audit": SUBMISSION_ROOT / "results" / "audit" if mode == "full" else base / "audit",
    }
    for p in d.values():
        p.mkdir(parents=True, exist_ok=True)
    return d
