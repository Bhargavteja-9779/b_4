"""YAML configuration with a single source of truth for every experimental choice."""
from __future__ import annotations

from pathlib import Path

import yaml

CODE_ROOT = Path(__file__).resolve().parents[3]
SUBMISSION_ROOT = CODE_ROOT.parent


def load_config(mode: str = "full", path: str | Path | None = None) -> dict:
    base = yaml.safe_load((CODE_ROOT / "config" / "default.yaml").read_text())
    if mode != "full":
        over = yaml.safe_load((CODE_ROOT / "config" / f"{mode}.yaml").read_text())
        base = _merge(base, over)
    if path is not None:
        base = _merge(base, yaml.safe_load(Path(path).read_text()))
    base["mode"] = mode
    return base


def _merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out
