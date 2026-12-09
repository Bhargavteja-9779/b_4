from __future__ import annotations

from relcp.models.kernel_mixed import KernelMixedModel
from relcp.models.mlp import MLPModel
from relcp.models.trees import LGBMModel


def build_model(name: str, cfg: dict):
    spec = cfg["models"][name]
    if spec["kind"] == "kernel":
        return KernelMixedModel(spec["kernel"])
    if spec["kind"] == "lgbm":
        return LGBMModel(spec, n_jobs=cfg["run"].get("n_jobs_lgbm", 4))
    if spec["kind"] == "mlp":
        return MLPModel(spec, device=cfg["study"].get("device", "auto"))
    raise ValueError(name)
