"""Wall-clock and peak-memory instrumentation."""
from __future__ import annotations

import resource
import time
from contextlib import contextmanager


def peak_rss_mb() -> float:
    """Peak resident set size of this process in MB (Linux: ru_maxrss is KB; macOS: bytes)."""
    import sys

    v = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return v / (1024 * 1024) if sys.platform == "darwin" else v / 1024


@contextmanager
def timer(store: dict, key: str):
    t0 = time.perf_counter()
    try:
        yield
    finally:
        store[key] = store.get(key, 0.0) + time.perf_counter() - t0
