"""Hardware detection: CUDA > Apple-silicon MPS > CPU (nothing assumes an NVIDIA GPU)."""
from __future__ import annotations


def get_device(prefer: str = "auto") -> str:
    try:
        import torch
    except ImportError:
        return "cpu"
    if prefer not in ("auto", "cpu", "cuda", "mps"):
        raise ValueError(prefer)
    if prefer == "cpu":
        return "cpu"
    if prefer in ("auto", "cuda") and torch.cuda.is_available():
        return "cuda"
    if prefer in ("auto", "mps") and getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def describe_hardware() -> dict:
    import os
    import platform

    info = {"device": get_device(), "cpu_count": os.cpu_count(), "platform": platform.platform(),
            "python": platform.python_version()}
    try:
        import torch

        info["torch"] = torch.__version__
    except ImportError:
        info["torch"] = None
    return info
